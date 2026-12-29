"""
Agenti che lavorano insieme, e lavori che durano un tempo vero.

Nelle prove precedenti un lavoro si faceva in un istante, uno alla volta. Qui c'è un
orologio, che conta i passi del campo: ogni lavoro dura un certo numero di passi e più
agenti lavorano nello stesso momento. Si misura quante chiamate servono e quanto ci si
mette a finire. Il cliente cambia idea a metà strada, come in changing_projects.py.

Un lavoro partito non si può annullare: se intanto cambia qualcosa che stava usando, è
sprecato. Vale per tutti i sistemi.

Dalla radice del progetto, con Ollama acceso:  python -m experiments.parallel_work
"""

import sys  # per leggere quanti progetti provare e quanto durano i lavori
from concurrent.futures import ProcessPoolExecutor  # più progetti insieme, uno per processore
from functools import partial  # fissa alcune opzioni di un sistema
from multiprocessing import Lock  # un solo processo alla volta scrive nel file delle risposte
from random import Random  # scelte ripetibili
from statistics import mean, stdev  # media e variabilità

import torch  # operazioni di base sui tensori
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from cvf_mat import ActivationGate, FieldDynamics, FieldStructure, LatentField, LayerStructure, default_structure, dispatch

from .chained_jobs import TITLES  # i titoli dei lavori
from .changing_projects import ChangingSession, StartedJob  # il registro, con il cliente che cambia idea
from .growth_rules import handwritten_rule  # quando un lavoro deve crescere
from .projects import Subtask  # i sotto-compiti
from .real_agents import share_answers_file  # le risposte salvate, usate da più processi insieme
from .texts import TextReader, load_reader  # le descrizioni da scrivere nel campo, ricavate dai titoli
from .true_dependencies import VECTORS  # i numeri dell'encoder per i titoli


##-- L'orologio --
# Come ChangingSession, ma tra l'inizio e la consegna di un lavoro passa del tempo.
class TimedSession(ChangingSession):
    def __init__(self, seed: int, job_steps: int) -> None:
        super().__init__(seed)
        self.job_steps = job_steps  # durata media di un lavoro, in passi
        self.now = 0  # che ora è, in passi
        self.running: list[tuple[int, StartedJob]] = []  # lavori in corso, con l'ora in cui finiscono
        self.finished_at: int | None = None  # a che ora il progetto è finito
        self.sent = 0  # comunicazioni spedite, arrivate o no

    # La durata va da metà a una volta e mezza la media. Come la risposta, dipende solo
    # dalla richiesta e dal numero del tentativo: è uguale per tutti i sistemi.
    def start(self, subtask: Subtask) -> None:
        job = self.begin(subtask)
        luck = Random(f"{self.seed}/{job.request}/{self.request_tries[job.request]}").random()
        duration = 0 if job.answer_known else max(1, round(self.job_steps * (0.5 + luck)))
        self.running.append((self.now + duration, job))

    # Consegna i lavori finiti entro adesso, in ordine. Per ognuno dice se è riuscito e se
    # il risultato è diverso da quello che c'era già.
    def deliver(self) -> list[tuple[StartedJob, bool, bool]]:
        ended = sorted((entry for entry in self.running if entry[0] <= self.now), key=lambda entry: entry[0])
        self.running = [entry for entry in self.running if entry[0] > self.now]
        delivered = []
        for _, job in ended:
            succeeded = self.complete(job)
            delivered.append((job, succeeded, not self.same_as_before))
            if self.finished and self.finished_at is None:
                self.finished_at = self.now
        return delivered

    def is_running(self, subtask: Subtask) -> bool:
        return any(job.name == subtask.name for _, job in self.running)

    # Salta al momento in cui finisce il prossimo lavoro: ai programmi senza campo, tra un
    # lavoro e l'altro, non succede nulla.
    def wait_for_next(self) -> list[tuple[StartedJob, bool, bool]]:
        self.now = min(end for end, _ in self.running)
        return self.deliver()


##-- I rivali --
# L'elenco sempre aggiornato: appena un agente è libero gli dà il primo lavoro pronto.
def parallel_list(session: TimedSession, workers: int, max_calls: int) -> None:
    while not session.finished and session.calls < max_calls:
        for subtask in session.project.ready(session.done):
            if len(session.running) < workers and not session.is_running(subtask):
                session.start(subtask)
        session.wait_for_next()


# Il grafo rilanciato: un giro fa partire ogni lavoro appena i precedenti sono passati. Se
# alla fine del giro qualcosa non torna, ne fa un altro. La memoria evita di ripagare i
# lavori rimasti uguali.
def parallel_graph(session: TimedSession, workers: int, max_calls: int) -> None:
    subtasks = session.project.subtasks
    while not session.finished and session.calls < max_calls:
        passed: set[str] = set()
        while len(passed) < len(subtasks) and session.calls < max_calls:
            for subtask in session.project.ready(passed):
                if len(session.running) < workers and not session.is_running(subtask):
                    session.start(subtask)
            passed |= {job.name for job, succeeded, _ in session.wait_for_next() if succeeded}


# La posta: consegna ogni lettera dopo `delay` passi, senza perderne nessuna. Quella che le
# perde è in lost_communications.py.
class Post:
    def __init__(self, delay: int = 1) -> None:
        self.delay = delay
        self.letters: list[tuple[int, str, str, int]] = []  # in viaggio: ora di arrivo, a chi, da chi, gradino
        self.sent = 0  # lettere spedite

    def send(self, now: int, user: str, sender: str, level: int) -> None:
        self.sent += 1
        self.letters.append((now + self.delay, user, sender, level))

    # Consegna le lettere arrivate entro adesso: a chi, da chi, gradino.
    def collect(self, now: int) -> list[tuple[str, str, int]]:
        arrived = [letter[1:] for letter in self.letters if letter[0] <= now]
        self.letters = [letter for letter in self.letters if letter[0] > now]
        return arrived

    # Le ore in cui la posta ha qualcosa da fare.
    def events(self) -> list[int]:
        return [letter[0] for letter in self.letters]


"""
I messaggi diretti: nessuno dirige e non c'è un campo. Chi finisce, o deve rifare il suo
lavoro, scrive a chi usa il suo risultato, e ogni lavoro decide solo da ciò che gli è
arrivato. Le notizie sono le stesse del campo: 1 "fatto", 2 "lo sto rifacendo", 3
"rifatto"; dispari è pronto, pari no. Cambia solo come viaggiano: una lettera a chi serve
invece di un'onda per tutti. `delay` è quanti passi ci mette una lettera ad arrivare;
`post`, se c'è, prende il posto della posta normale.
"""
def parallel_messages(
    session: TimedSession, workers: int, max_calls: int, delay: int = 1, post: Post | None = None
) -> None:
    post = post or Post(delay)
    subtasks = session.project.subtasks
    users = {subtask.name: [other.name for other in subtasks if subtask.name in other.depends_on] for subtask in subtasks}
    levels = dict.fromkeys(users, 0)  # a che gradino è ogni lavoro
    heard = {subtask.name: dict.fromkeys(subtask.depends_on, 0) for subtask in subtasks}  # le ultime notizie ricevute
    read_at_start: dict[str, dict[str, int]] = {}  # le notizie che aveva chi ci sta lavorando
    built_with: dict[str, dict[str, int]] = {}  # le notizie su cui è costruito il risultato

    def announce(name: str) -> None:
        levels[name] += 1
        for user in users[name]:
            post.send(session.now, user, name, levels[name])

    while True:
        for job, succeeded, _ in session.deliver():
            if succeeded:
                built_with[job.name] = read_at_start[job.name]
                announce(job.name)
        while session.asked_again:
            announce(session.asked_again.pop())  # era fatto, quindi dispari: ora è da rifare
        if session.finished:
            break

        for user, sender, level in post.collect(session.now):
            heard[user][sender] = max(heard[user][sender], level)  # una notizia vecchia non cancella una nuova

        for name in users:
            if levels[name] % 2 == 1 and heard[name] != built_with[name]:
                announce(name)  # ciò che ha usato è cambiato: avvisa subito chi dipende da lui
        if any(event <= session.now for event in post.events()):
            continue  # prima di far partire qualcuno si leggono tutte le lettere già arrivate

        for subtask in subtasks:
            name = subtask.name
            ready = levels[name] % 2 == 0 and all(level % 2 == 1 for level in heard[name].values())
            if ready and not session.is_running(subtask) and len(session.running) < workers and session.calls < max_calls:
                read_at_start[name] = dict(heard[name])
                session.start(subtask)

        # Fino al prossimo lavoro finito o alla prossima lettera non succede nulla.
        events = [end for end, _ in session.running] + post.events()
        if not events:
            break
        session.now = max(session.now, min(events))
    session.sent = post.sent


##-- Il campo --
# Quanto cresce una notizia a ogni passo: sale fino al gradino intero più vicino sopra di
# lei e lì si ferma. Le tracce minime si cancellano, altrimenti basterebbe un residuo per
# salire di un altro gradino. Lo sbiadire si compensa, altrimenti dai gradini si scende.
# Per quali valori l'onda resta stabile è misurato in wave_settings.py.
def news_climb(
    news: Tensor,  # math: Φ_finished
    growth: float,  # math: ρ
    faintest_trace: float,
    decay: float,  # math: λ
) -> Tensor:
    above = news - news.floor()  # math: Φ − ⌊Φ⌋
    climbing = torch.where(above > faintest_trace, growth * above * (1 - above), -above)  # math: ρ Φ (1 − Φ)
    return climbing + decay * news


# Lo stesso di field_system.py con `revisable`, ma il tempo scorre anche mentre gli
# agenti lavorano. Le notizie salgono come su una scala: 1 "fatto", 2 "lo sto rifacendo,
# aspettate", 3 "rifatto". Dispari è pronto, pari no.
@torch.no_grad()
def parallel_field(
    session: TimedSession,
    workers: int,
    max_calls: int,
    reader: TextReader,
    warn_others: bool = True,  # chi va rifatto lo dice subito, prima di essere pronto
    grid: int = 32,  # celle per lato
    spot_width: float = 0.08,  # larghezza di una macchia, come frazione della griglia  math: σ
    threshold: float = 0.3,  # math: ε
    radius: int = 4,  # quanto lontano dal sito l'agente legge e scrive
    feed: float = 0.2,  # quanto cresce una macchia a ogni passo  math: S
    decay: float = 0.1,  # quanto sbiadisce a ogni passo  math: λ
    news_spread: float = 0.1,  # quanto una notizia si allarga a ogni passo  math: D
    news_growth: float = 0.7,  # quanto in fretta si rafforza  math: ρ
    faintest_trace: float = 0.02,  # sotto questo valore una notizia si cancella
    max_steps: int = 100_000,
    dynamics_type=FieldDynamics,  # come avanza il campo; lost_communications.py ne usa una che perde comunicazioni
) -> None:
    subtasks = session.project.subtasks
    names = [subtask.name for subtask in subtasks]
    random = Random(f"choices/{session.seed}")
    places = torch.tensor([[random.random(), random.random()] for _ in subtasks])  # math: x_n
    descriptions = reader.describe([subtask.text for subtask in subtasks])
    news = LayerStructure("finished", len(subtasks), diffusion_rate=news_spread)  # math: Φ_finished
    layers = default_structure(execution_channels=descriptions.shape[1]).layers
    structure = FieldStructure((*layers, news), size=(grid, grid))
    task, execution, finished = (structure.slice(name) for name in ("task", "execution", "finished"))
    field, dynamics = LatentField(structure), dynamics_type(structure, decay=decay)
    gate = ActivationGate(structure, threshold, ("task",), peak_window=2 * radius + 1, cooldown=5)

    # needs[k, j] vale 1 se il lavoro k usa il risultato di j, altrimenti 0.
    needs = torch.tensor([[float(name in subtask.depends_on) for name in names] for subtask in subtasks])
    # Ognuno di questi numeri appartiene a un lavoro e riguarda solo lui.
    levels = torch.zeros(len(subtasks))  # a che gradino è la sua notizia
    redo_above = torch.zeros(len(subtasks))  # deve superare questo gradino: sale se gli chiedono di rifarlo
    built_with = torch.zeros(len(subtasks), len(subtasks))  # a che gradino erano gli altri quando li ha usati
    taken = torch.zeros(len(subtasks), dtype=torch.bool)  # un agente ci sta lavorando
    read_at_start = built_with.clone()  # i gradini letti da chi ci sta lavorando

    # La macchia di ogni lavoro, una griglia ciascuno. Si disegna su un campo a parte.
    drawing = LatentField(structure)
    drawing.inject("finished", places, torch.eye(len(subtasks)), spot_width)
    spots = drawing.layer("finished")[0]  # [lavori, grid, grid]

    # Il quadrato di celle intorno al posto di un lavoro.
    around = torch.arange(-radius, radius + 1)
    cols, rows = (places * grid).long().unbind(dim=1)  # x è la colonna, y la riga

    # Porta la notizia di un lavoro a un gradino più alto. Da lì si propaga da sola.
    def announce(number: int, level: float) -> None:
        levels[number] = level
        square = (rows[number] + around)[:, None] % grid, (cols[number] + around)[None, :] % grid
        field.state[0, finished.start + number][square] = level

    # Un lavoro finito sale su un gradino pari se gli hanno chiesto di rifarlo, o se al suo
    # posto è arrivata una notizia più nuova di quelle che ha usato.
    def warn() -> None:
        for number in range(len(subtasks)):
            here = field.state[0, finished, rows[number], cols[number]].round()
            changed = ((here > built_with[number]) & (needs[number] > 0)).any()
            if levels[number] % 2 == 1 and (changed or levels[number] <= redo_above[number]):
                announce(number, levels[number] + 1)

    # Per ogni lavoro e ogni cella, quanto può crescere adesso: [lavori, grid, grid].
    def growth_allowed() -> Tensor:
        here = field.layer("finished")[0]  # math: Φ_finished
        level = here.round()
        ready = here.clamp(max=1) * ~((level % 2 == 0) & (here > 1))
        newer = (level[None] > built_with[:, :, None, None]) & (needs[:, :, None, None] > 0)
        still_valid = (level % 2 == 1) & (level > redo_above[:, None, None]) & ~newer.any(dim=1)
        allowed = handwritten_rule(needs[:, None, None, :], ready.movedim(0, -1), still_valid.float())
        return allowed * ~taken[:, None, None]  # chi ha già un agente al lavoro non ne chiama altri

    # Quello che entra nel campo a ogni passo: le macchie che crescono e le notizie che avanzano.
    def source() -> Tensor:  # math: Φ → S
        entering = torch.zeros_like(field.state)
        growth = feed * spots * can_grow
        entering[0, task] = growth.sum(dim=0)
        entering[0, execution] = (descriptions[:, :, None, None] * growth[:, None]).sum(dim=0)
        entering[0, finished] = news_climb(field.layer("finished")[0], news_growth, faintest_trace, decay)
        return entering

    # Un agente libero prende il lavoro trovato nel sito e lo toglie dal campo. Il risultato
    # arriva più tardi: vedi `receive`.
    def begin_work(patch: Tensor, site) -> tuple[None, Tensor | None]:
        if len(session.running) >= workers or session.calls >= max_calls:
            return None, None
        similarity = torch.cosine_similarity(descriptions, patch[execution, radius, radius][None], dim=1)
        similarity[can_grow[:, site.row, site.col] == 0] = -2  # meno del minimo possibile, -1
        number = int(similarity.argmax())
        if taken[number] or similarity[number] == -2:
            return None, None
        taken[number] = True
        read_at_start[number] = patch[finished, radius, radius].round()
        session.start(subtasks[number])
        change = torch.zeros_like(patch)
        change[task], change[execution] = -patch[task], -patch[execution]
        return None, change

    # I lavori consegnati adesso. Chi non è riuscito torna libero, e la sua macchia ricresce.
    def receive() -> None:
        for job, succeeded, is_new in session.deliver():
            number = names.index(job.name)
            taken[number] = False
            if succeeded:
                built_with[number] = read_at_start[number]
                if levels[number] % 2 == 0:
                    announce(number, levels[number] + 1)
                elif is_new:
                    announce(number, levels[number] + 2)
        while session.asked_again:
            number = names.index(session.asked_again.pop())
            redo_above[number] = levels[number]

    while session.now < max_steps:
        receive()
        if session.finished or (session.calls >= max_calls and not session.running):
            break
        if warn_others:
            warn()
        can_grow = growth_allowed()
        dynamics.step(field, time_step=1.0, source=source())
        dispatch(field, gate, begin_work, radius)
        session.now += 1


##-- Prova --
def run(system, job_steps: int, workers: int, max_calls: int, seed: int) -> TimedSession:
    session = TimedSession(seed, job_steps)
    system(session, workers, max_calls)
    return session


# Prepara un processo: un solo processore ciascuno, e il file delle risposte in comune.
def prepare(lock) -> None:
    torch.set_num_threads(1)
    share_answers_file(lock)


# `durations` sono i passi che dura in media un lavoro, separati da virgole. Su questo
# computer una risposta del modello vale circa 55 passi (0.23 s contro 4 ms).
def main(repetitions: str = "100", durations: str = "1,15,55,200,500", workers: str = "3") -> None:
    field = partial(parallel_field, reader=load_reader(texts=TITLES, file=VECTORS))
    systems = {
        "elenco aggiornato": parallel_list,
        "grafo rilanciato": parallel_graph,
        "messaggi diretti": parallel_messages,
        "campo, senza avviso": partial(field, warn_others=False),
        "campo": field,
    }
    print(f"{repetitions} progetti, {workers} agenti insieme. Il tempo è in durate medie di un lavoro.")
    with ProcessPoolExecutor(max_workers=6, initializer=prepare, initargs=(Lock(),)) as processes:
        for job_steps in map(int, durations.split(",")):
            results = {
                name: list(processes.map(partial(run, system, job_steps, int(workers), 60), range(int(repetitions))))
                for name, system in systems.items()
            }
            # Si contano solo i progetti finiti da tutti: gli altri li blocca un lavoro impossibile per il modello.
            kept = [group for group in zip(*results.values()) if all(session.finished for session in group)]
            print(f"\nun lavoro dura {job_steps} passi ({len(kept)} progetti finiti da tutti)")
            print(f"{'sistema':21}{'chiamate':>9}{'sprecate':>10}{'tempo':>8}{'chiamate in più':>19}{'tempo in più':>17}")
            for column, name in enumerate(systems):
                mine, best = [group[column] for group in kept], [group[0] for group in kept]
                more_calls = [one.calls - other.calls for one, other in zip(mine, best)]
                more_time = [(one.finished_at - other.finished_at) / job_steps for one, other in zip(mine, best)]
                print(
                    f"{name:21}{mean(one.calls for one in mine):>9.2f}{mean(one.too_early for one in mine):>10.2f}"
                    f"{mean(one.finished_at / job_steps for one in mine):>8.2f}"
                    f"{mean(more_calls):>+12.2f} ± {1.96 * stdev(more_calls) / len(kept) ** 0.5:.2f}"
                    f"{mean(more_time):>+10.2f} ± {1.96 * stdev(more_time) / len(kept) ** 0.5:.2f}", flush=True
                )


if __name__ == "__main__":
    main(*sys.argv[1:])
