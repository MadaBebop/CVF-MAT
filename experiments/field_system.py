"""
Il campo alla prova: coordina gli agenti finti su un progetto.

Tutti i sotto-compiti stanno nel campo dall'inizio, ognuno al suo posto, e
ognuno sa solo quali altri deve aspettare. Quando un lavoro finisce, la notizia
si propaga come un'onda nel foglio "finished": un sotto-compito comincia a
crescere quando nel suo punto sono arrivate tutte le notizie che aspetta, e
smette quando arriva la notizia che è fatto. Nessuno, da fuori, tiene l'elenco
di quelli pronti.

Con `useful_to` ogni lavoro finito lascia anche una traccia, nel foglio
"experience": resta intorno al suo posto e sbiadisce allontanandosi. Chi lavora
lì vicino la legge, e se riguarda un lavoro utile al suo riesce più spesso.

Con `revisable` un lavoro finito può tornare da rifare, e chi ci aveva costruito
sopra se ne accorge da solo. La notizia allora sale come su una scala: 1 "fatto",
2 "lo sto rifacendo, aspettate", 3 "rifatto", e così via. Dispari è pronto, pari no.

Con `order_from_outside` l'elenco lo dà invece un programma esterno: serve a
misurare quanto costa farne a meno.
"""

from collections import Counter  # conta i fallimenti di ogni sotto-compito
from random import Random  # posizioni e descrizioni ripetibili

import torch  # operazioni di base sui tensori
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from cvf_mat import (  # il sistema
    ActivationGate, FieldDynamics, FieldStructure, LatentField, LayerStructure, default_structure, dispatch,
)

from .growth_rules import handwritten_rule  # quando un sotto-compito deve crescere
from .placement import spread_out  # allontana i sotto-compiti troppo vicini
from .projects import KINDS, Subtask  # i sotto-compiti da mettere nel campo
from .simulated_agents import SimulatedAgent, WorkSession  # chi lavora, e il registro del lavoro
from .texts import TextReader  # descrizioni e specialisti ricavati dalle frasi

IDENTITY_NUMBERS = 5  # numeri della descrizione che distinguono due sotto-compiti dello stesso tipo


# Descrizione di un sotto-compito, da scrivere nel foglio "execution". I primi
# numeri dicono il tipo di lavoro (1 per il suo, 0 per gli altri), i restanti
# sono casuali e lo distinguono dagli altri. Prende il posto dell'encoder, che
# più avanti la ricaverà dal testo della richiesta.
def describe(subtask: Subtask, random: Random) -> Tensor:
    kind = torch.tensor([float(kind == subtask.kind) for kind in KINDS])
    identity = torch.tensor([random.gauss(0, 1) for _ in range(IDENTITY_NUMBERS)])
    return torch.cat([kind, identity / identity.norm()])


# Porta avanti un progetto con il campo. Si ferma quando il progetto è finito o
# quando sono esauriti le chiamate o i passi.
@torch.no_grad()
def field_coordination(
    session: WorkSession,
    team: list[SimulatedAgent],
    random: Random,
    max_calls: int,
    rule=handwritten_rule,  # quando far crescere un sotto-compito: a mano o imparata, vedi growth_rules.py
    notebook: list | None = None,  # se c'è, annota cosa si vedeva a ogni tentativo e com'è andato: serve al training
    reader: TextReader | None = None,  # se c'è, descrizione e specialista vengono dalle frasi, non da noi
    place_by_meaning: bool = False,  # con `reader`: la posizione viene dalla frase, invece che dal caso
    spaced: bool = False,  # allontana i sotto-compiti troppo vicini, così le macchie non si toccano
    change_specialist: bool = True,  # con `reader`: dopo un fallimento prova un altro specialista
    useful_to=None,  # se c'è, dice se l'esperienza di un sotto-compito serve a un altro: (fatto, da fare) -> bool
    help_size: float = 0.5,  # parte dei fallimenti che un'esperienza utile evita
    trace_feed: float = 0.1,  # quanto è forte la traccia: più è forte, più lontano si legge  math: S_experience
    read_everything: bool = False,  # confronto: ognuno legge tutte le esperienze, ovunque sia
    readings: list | None = None,  # se c'è, annota a ogni tentativo quante esperienze si leggono e quante servono
    revisable: bool = False,  # un lavoro finito può tornare da rifare: vedi changing_projects.py
    warn_others: bool = True,  # con `revisable`: chi va rifatto lo dice subito, prima di essere pronto
    order_from_outside: bool = False,
    error_signal: float = 0.5,  # quanto errore scrive un agente che fallisce; 0 = non lo segnala
    error_width: float = 0.0,  # quanto è largo il segnale, in celle; 0 = solo la cella del sito
    trouble: tuple[float, float, float] | None = None,  # zona difficile nascosta: x, y e raggio, tra 0 e 1
    jump_at_random: bool = False,  # confronto: chi fallisce si sposta in un punto a caso
    grid: int = 32,  # celle per lato
    spot_width: float = 0.08,  # larghezza di una macchia, come frazione della griglia  math: σ
    threshold: float = 0.3,  # math: ε
    radius: int = 4,  # quanto lontano dal sito l'agente legge e scrive
    cooldown: int = 5,  # passi di pausa prima di riprovare nello stesso punto
    feed: float = 0.2,  # quanto cresce una macchia a ogni passo, finché il lavoro non è fatto  math: S
    decay: float = 0.1,  # quanto sbiadisce a ogni passo: senza, le macchie crescerebbero per sempre  math: λ
    news_spread: float = 0.1,  # quanto una notizia si allarga a ogni passo; 0 = resta dov'è nata  math: D
    news_growth: float = 0.7,  # quanto in fretta una notizia si rafforza dove è arrivata  math: ρ
    max_steps: int = 1000,
) -> None:
    subtasks = session.project.subtasks
    places = torch.tensor([[random.random(), random.random()] for _ in subtasks])  # math: x_n
    if reader is None:
        descriptions = torch.stack([describe(subtask, random) for subtask in subtasks])
    else:
        descriptions = reader.describe([subtask.text for subtask in subtasks])
        if place_by_meaning:
            places = reader.places([subtask.text for subtask in subtasks])
    if spaced:
        places = spread_out(places, distance=2 * radius / grid)  # due quadrati degli agenti, affiancati
    layers = default_structure(execution_channels=descriptions.shape[1]).layers
    # Un canale per sotto-compito: 0 = notizia non arrivata, vicino a 1 = arrivata.
    # Diffusione e crescita insieme non devono essere troppo veloci per il passo, o la
    # notizia oscilla e si perde: serve 8 D + ρ − λ < 2 (qui 1.4). `step` non lo controlla.
    news = LayerStructure("finished", len(subtasks), diffusion_rate=news_spread)  # math: Φ_finished
    # Un canale per sotto-compito anche qui, ma senza rafforzarsi: la traccia resta locale.
    traces = LayerStructure("experience", len(subtasks), diffusion_rate=0.2)  # math: Φ_experience
    layers = (*layers, news) if useful_to is None else (*layers, news, traces)
    structure = FieldStructure(layers, size=(grid, grid))
    task, execution, error, finished = (
        structure.slice(name) for name in ("task", "execution", "error", "finished")
    )
    experience = None if useful_to is None else structure.slice("experience")
    field = LatentField(structure)
    dynamics = FieldDynamics(structure, decay=decay)
    # FieldDynamics tiene la diffusione sempre un po' sopra lo zero, perché serve al training. Alla
    # notizia basta quel poco per ripartire da sola, quindi qui "ferma" va imposto.
    if news_spread == 0:
        dynamics.raw_diffusion_rate[finished] = -torch.inf  # math: softplus(−∞) = 0, quindi D = 0
    gate = ActivationGate(structure, threshold, ("task",), peak_window=2 * radius + 1, cooldown=cooldown)

    # needs[k, j] vale 1 se il sotto-compito k deve aspettare j, altrimenti 0.
    needs = torch.tensor([[float(other.name in subtask.depends_on) for other in subtasks] for subtask in subtasks])

    # Servono solo con `revisable`. Ognuno di questi numeri appartiene a un sotto-compito e
    # riguarda solo lui: nessuno ha il quadro completo.
    levels = torch.zeros(len(subtasks))  # a che gradino è la sua notizia
    redo_above = torch.zeros(len(subtasks))  # deve superare questo gradino: sale se gli chiedono di rifarlo
    built_with = torch.zeros(len(subtasks), len(subtasks))  # a che gradino erano gli altri quando li ha usati

    # Dove un sotto-compito risulta fatto e ancora valido: [sotto-compiti, grid, grid]. Non
    # lo è più se qui è arrivata una notizia più nuova di qualcosa che ha usato.
    def still_valid(here: Tensor) -> Tensor:
        level = here.round()
        newer = (level[None] > built_with[:, :, None, None]) & (needs[:, :, None, None] > 0)
        return ((level % 2 == 1) & (level > redo_above[:, None, None]) & ~newer.any(dim=1)).float()

    # Ogni lavoro finito guarda le notizie arrivate al suo posto. Se qualcosa che ha usato è
    # cambiato, o se gli hanno chiesto di rifarlo, sale su un gradino pari: l'onda avvisa chi
    # dipende da lui, che avvisa i suoi. Non serve nessun agente, quindi non costa chiamate.
    def warn() -> None:
        around = torch.arange(-radius, radius + 1)
        for number in range(len(subtasks)):
            col, row = (places[number] * grid).long().tolist()  # x è la colonna, y la riga
            changed = (field.state[0, finished, row, col].round() > built_with[number]) & (needs[number] > 0)
            asked = levels[number] <= redo_above[number]
            if levels[number] % 2 == 1 and (changed.any() or asked):
                levels[number] += 1
                rows, cols = torch.meshgrid((row + around) % grid, (col + around) % grid, indexing="ij")
                field.state[0, finished.start + number, rows, cols] = levels[number]

    # La macchia di ogni sotto-compito, una griglia ciascuno: [sotto-compiti, grid, grid].
    # Si disegnano con `inject` su un campo a parte, che poi non serve più.
    def draw_spots() -> Tensor:
        drawing = LatentField(structure)
        drawing.inject("finished", places, torch.eye(len(subtasks)), spot_width)
        return drawing.layer("finished")[0]

    spots = draw_spots()

    # Quanto è difficile lavorare in ogni sito. Il campo non lo sa: vede solo chi fallisce.
    def place_factor(site) -> float:
        if trouble is None:
            return 1.0
        x, y, reach = trouble
        distance_x = abs((site.col + 0.5) / grid - x)
        distance_y = abs((site.row + 0.5) / grid - y)
        # La via più breve può passare dal lato opposto della griglia.
        distance = (min(distance_x, 1 - distance_x) ** 2 + min(distance_y, 1 - distance_y) ** 2) ** 0.5
        return 0.1 if distance < reach else 1.0

    # Forma del segnale d'errore intorno al sito: una campana, 1 al centro.
    steps_away = torch.arange(-radius, radius + 1).float()
    squared_distance = steps_away[:, None] ** 2 + steps_away[None, :] ** 2
    error_shape = torch.exp(-squared_distance / (2 * max(error_width, 1e-3) ** 2))

    # Per ogni sotto-compito e ogni cella, quanto può crescere adesso: [sotto-compiti, grid, grid].
    def growth_allowed() -> Tensor:
        if order_from_outside:
            ready = [float(subtask in session.project.ready(session.done)) for subtask in subtasks]
            return torch.tensor(ready)[:, None, None].expand(-1, grid, grid)
        # Ogni sotto-compito guarda le notizie arrivate in ogni cella. `movedim` mette
        # per ultimo l'elenco dei sotto-compiti: [grid, grid, sotto-compiti].
        here = field.layer("finished")[0]  # math: Φ_finished
        if not revisable:
            return rule(needs[:, None, None, :], here.movedim(0, -1), here)
        # Alla regola basta sapere se un lavoro è pronto, non a che gradino è.
        being_redone = (here.round() % 2 == 0) & (here > 1)
        ready = here.clamp(max=1) * ~being_redone
        return rule(needs[:, None, None, :], ready.movedim(0, -1), still_valid(here))

    # Quello che entra nel campo a ogni passo, calcolato cella per cella.
    def source(can_grow: Tensor) -> Tensor:  # math: Φ → S
        here = field.layer("finished")[0]  # [sotto-compiti, grid, grid]  math: Φ_finished
        # Alimentare di continuo, e non una volta sola, evita di perdere lavoro: se chi
        # finisce una macchia ne cancella anche una vicina, quella ricresce.
        growth = feed * spots * can_grow
        entering = torch.zeros_like(field.state)
        entering[0, task] = growth.sum(dim=0)
        entering[0, execution] = (descriptions[:, :, None, None] * growth[:, None]).sum(dim=0)
        # Una notizia si rafforza dove è già arrivata, fino a un massimo. Insieme alla
        # diffusione diventa un'onda che avanza senza spegnersi, come un fuoco nell'erba.
        entering[0, finished] = news_growth * here * (1 - here)  # math: ρ Φ (1 − Φ), equazione di Fisher-KPP
        if revisable:
            # La stessa onda, su ogni gradino: dove si è già a 1, ciò che sporge cresce fino a 2.
            # Uno sporgere minimo invece si cancella, o un errore di arrotondamento
            # diventerebbe una versione nuova. Lo sbiadire si compensa, o si scenderebbe dai gradini.
            above = here - here.floor()  # math: Φ − ⌊Φ⌋
            climbing = torch.where(above > 0.02, news_growth * above * (1 - above), -above)
            entering[0, finished] = climbing + decay * here
        # Chi è finito continua ad alimentare la sua traccia, che altrimenti sbiadirebbe del tutto.
        if experience is not None:
            entering[0, experience] = trace_feed * spots * here  # math: S_experience
        return entering

    failures: Counter = Counter()  # fallimenti di ogni sotto-compito

    # Quanto aiutano le esperienze che si leggono in un sito.
    def help_from_experience(patch: Tensor, subtask: Subtask) -> float:
        if experience is None:
            return 0.0
        here = patch[experience, radius, radius].tolist()
        read = [
            other for other, strength in zip(subtasks, here)
            # Sotto un decimo la traccia è troppo debole per leggerla.
            if (other.name in session.done if read_everything else strength > 0.1) and other != subtask
        ]
        useful = [other for other in read if useful_to(other, subtask)]
        if readings is not None:
            readings.append((len(read), len(useful)))
        return help_size if useful else 0.0

    # Chi lavora in un sito lo decide la descrizione letta nella cella centrale.
    def work(patch: Tensor, site) -> tuple[None, Tensor | None]:
        if session.calls >= max_calls:
            return None, None
        found = patch[execution, radius, radius]
        # Il sotto-compito con la descrizione più simile. Conta la direzione, non la
        # grandezza: la macchia sbiadisce col tempo, ma le proporzioni restano.
        similarity = torch.cosine_similarity(descriptions, found[None], dim=1)
        # Due macchie fuse danno un miscuglio che può somigliare a un terzo lavoro: si
        # scartano quelli che qui non possono crescere, perché non possono essere loro.
        similarity[can_grow[:, site.row, site.col] == 0] = -2  # meno del minimo possibile, -1
        subtask = subtasks[similarity.argmax()]
        # Lo specialista: dal campo se la descrizione l'abbiamo scritta noi, altrimenti dalla frase.
        if reader is None:
            kind = KINDS[found[:len(KINDS)].argmax()]
        else:
            kind = reader.choose_kind(subtask.text, failures[subtask.name] if change_specialist else 0)
        specialist = next(agent for agent in team if agent.best_at == kind)

        news_channel = finished.start + subtasks.index(subtask)
        # Se qui si sa già che è fatto, la lettura è sbagliata: sono due macchie fuse.
        number = subtasks.index(subtask)
        done_here = still_valid(patch[finished, radius:radius + 1, radius:radius + 1])[number].item() if revisable else (
            patch[news_channel, radius, radius]
        )
        misread = done_here > 0.5

        wasted_before = session.too_early + session.repeated
        help_here = help_from_experience(patch, subtask)
        succeeded = session.attempt(specialist, subtask, place_factor(site), help_here)
        if notebook is not None:
            useful = session.too_early + session.repeated == wasted_before
            news_here = patch[finished, radius, radius].tolist()
            notebook.append((needs[number].tolist(), news_here, news_here[number], float(useful)))

        change = torch.zeros_like(patch)
        if succeeded and not misread:
            change[task], change[execution] = -patch[task], -patch[execution]  # lavoro fatto: lo toglie
            level = 1
            if revisable:
                if levels[number] % 2 == 0:
                    levels[number] += 1
                elif not session.same_as_before:  # se il risultato non cambia, per gli altri è tutto come prima
                    levels[number] += 2
                level = levels[number]
                built_with[number] = patch[finished, radius, radius].round()  # i gradini letti qui
            change[news_channel] = level - patch[news_channel]  # e ne accende la notizia, che poi si propaga
        else:
            failures[subtask.name] += 1
            # Lavoro da rifare: resta nel campo, e il segnale lo spinge altrove. Aiuta solo se
            # il fallimento dipende dal posto (vedi trouble.py), non se è sfortuna.
            change[error] = error_signal * error_shape
            if jump_at_random:
                nonlocal spots
                change[task], change[execution] = -patch[task], -patch[execution]
                places[subtasks.index(subtask)] = torch.tensor([random.random(), random.random()])
                spots = draw_spots()
        return None, change

    for _ in range(max_steps):
        if session.finished or session.calls >= max_calls:
            break
        can_grow = growth_allowed()
        dynamics.step(field, time_step=1.0, source=source(can_grow))
        dispatch(field, gate, work, radius)
        # Se qualcuno chiede di rifare un lavoro, lo viene a sapere solo quel lavoro.
        while revisable and session.asked_again:
            number = [subtask.name for subtask in subtasks].index(session.asked_again.pop())
            redo_above[number] = levels[number]
        if revisable and warn_others:
            warn()
