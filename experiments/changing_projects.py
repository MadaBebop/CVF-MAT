"""
Cosa succede se il progetto cambia a metà strada.

Quando una parte dei lavori è finita, il cliente cambia idea su una decisione già presa:
l'etichetta ora la vuole verde, o servono più cifre. La decisione va rifatta, e con lei
tutto ciò che ci era stato costruito sopra. Il resto è ancora buono, e rifarlo sarebbe
uno spreco. Tutti i sistemi ricordano le risposte già date: rifare un lavoro con la
stessa identica richiesta è gratis.

Dalla radice del progetto, con Ollama acceso:  python -m experiments.changing_projects
"""

import sys  # per leggere quanti progetti provare
from dataclasses import dataclass, replace  # `replace` copia le condizioni cambiandone una sola
from functools import partial  # fissa alcune opzioni di un sistema
from random import Random  # scelte ripetibili
from statistics import mean, stdev  # media e variabilità

from .chained_jobs import FIRST, MISSING, STEPS, TITLES, Setting  # i lavori concatenati
from .compare import print_table  # la stessa tabella delle altre prove
from .field_system import field_coordination  # il campo
from .growth_rules import load_learned_rule  # la rete già allenata
from .projects import Subtask  # i sotto-compiti
from .rivals import handwritten_graph, random_assignment  # i sistemi a confronto
from .simulated_agents import SimulatedAgent, default_team  # chi lavora
from .texts import load_reader  # le descrizioni da scrivere nel campo, ricavate dai titoli
from .true_dependencies import VECTORS, ChainedSession  # il registro che passa i risultati


##-- Il cambio --
# Le nuove condizioni. Sono scelte in modo che la vecchia decisione non possa più andare bene.
def change_of_mind(setting: Setting, target: str, random: Random) -> Setting:
    if target == "prefisso":  # il prefisso ora viene dal nome del reparto
        return replace(setting, prefix_from=random.choice(("vendite", "logistica", "magazzino")))
    if target == "cifre":
        # Mai più di 8: con numeri più lunghi il modello non sa più contare.
        return replace(setting, fewest_digits=6 if setting.fewest_digits == 3 else setting.fewest_digits - 3)
    return replace(setting, hue="blu" if setting.hue == "verde" else "verde")


##-- Registro del lavoro --
# Un lavoro appena affidato a un agente, con quello che aveva davanti quando è partito.
@dataclass(frozen=True)
class StartedJob:
    name: str
    request: str
    values: dict[str, str]  # i risultati degli altri su cui verrà giudicato
    number: int  # quante volte questa richiesta è già stata fatta, compresa questa
    missing: bool  # mancava un risultato: può solo indovinare
    early: bool  # costruito su qualcosa che manca o che andrà rifatto
    answer_known: bool  # la risposta a questa richiesta c'è già: nessuna chiamata


# Come ChainedSession, ma a un certo punto il cliente cambia idea. Un lavoro conta come
# fatto solo se è stato costruito sui risultati attuali degli altri.
class ChangingSession(ChainedSession):
    def __init__(self, seed: int) -> None:
        super().__init__(seed)
        random = Random(f"change/{seed}")
        self.change_after = random.randint(4, 8)  # quanti lavori fatti prima che arrivi il cambio
        self.target = random.choice(FIRST)  # la decisione che non andrà più bene
        self.new_setting = change_of_mind(self.setting, self.target, random)
        self.asked_again: list[str] = []  # richieste di rifare un lavoro, non ancora consegnate
        self.used: dict[str, dict[str, str]] = {}  # i risultati degli altri usati da ogni lavoro
        self.answered: dict[str, str] = {}  # la richiesta a cui risponde il risultato di ogni lavoro
        self.same_as_before = False  # l'ultimo lavoro ha dato lo stesso risultato che aveva già

    # Un lavoro è ancora buono se rispetta le condizioni di adesso, e se i risultati che
    # ha usato sono rimasti gli stessi e sono buoni anche loro.
    def is_current(self, name: str) -> bool:
        if name not in self.results or not STEPS[name].is_right(self.setting, self.used[name], self.results[name]):
            return False
        return all(self.results.get(needed) == value and self.is_current(needed)
                   for needed, value in self.used[name].items())

    def attempt(
        self, agent: SimulatedAgent, subtask: Subtask, place_factor: float = 1.0, help_size: float = 0.0
    ) -> bool:
        return self.complete(self.begin(subtask))

    # L'inizio e la fine di un lavoro sono separati: in parallel_work.py tra i due passa del tempo.
    def begin(self, subtask: Subtask) -> StartedJob:
        name, step = subtask.name, STEPS[subtask.name]
        request = step.request(self.setting, {needed: self.results.get(needed, MISSING) for needed in step.depends_on})
        answer_known = self.answered.get(name) == request
        if not answer_known:
            self.calls += 1
            self.request_tries[request] += 1
        return StartedJob(
            name, request, values={needed: self.settled(needed) for needed in step.depends_on},
            number=self.request_tries[request],
            missing=any(needed not in self.results for needed in step.depends_on),
            early=any(needed not in self.done for needed in step.depends_on), answer_known=answer_known,
        )

    def complete(self, job: StartedJob) -> bool:
        if job.answer_known:
            self.same_as_before = True
            return True
        answer = self.answer(job.request, job.number)
        right = STEPS[job.name].is_right(self.setting, job.values, answer)
        outdated = False  # mentre lavorava è cambiato qualcosa che stava usando
        if right:
            self.same_as_before = self.results.get(job.name) == answer
            self.results[job.name], self.used[job.name], self.answered[job.name] = answer, job.values, job.request
            self.guessed += job.missing
            self.update_done()
            outdated = job.name not in self.done and not job.missing
            self.maybe_change()
        # Comunque sia andata, un lavoro costruito su risultati superati è sprecato.
        if outdated or (job.early and not (right and job.missing)):
            self.too_early += 1
        elif not right:
            self.failed += 1
        # Chi ha lavorato su un risultato superato non lo sa: per lui il lavoro è riuscito.
        return right

    def update_done(self) -> None:
        self.done = {subtask.name for subtask in self.project.subtasks if self.is_current(subtask.name)}

    # Il cambio arriva una volta sola, quando i lavori fatti sono abbastanza.
    def maybe_change(self) -> None:
        if self.setting != self.new_setting and len(self.done) >= self.change_after and self.target in self.done:
            self.setting = self.new_setting
            self.asked_again.append(self.target)
            self.update_done()

    # Quanti lavori, alla fine, sono davvero sbagliati: si riprova il controllo di ognuno
    # con i risultati finali degli altri.
    def wrong_at_the_end(self) -> int:
        return sum(
            not STEPS[name].is_right(self.setting, {n: self.results[n] for n in STEPS[name].depends_on}, answer)
            for name, answer in self.results.items()
        )


##-- I rivali --
# Finito il grafo, se qualcosa non torna lo rilancia dall'inizio. Grazie alla memoria
# paga solo i lavori la cui richiesta è cambiata.
def restarted_graph(session: ChangingSession, team: list[SimulatedAgent], random: Random, max_calls: int) -> None:
    while not session.finished and session.calls < max_calls:
        handwritten_graph(session, team, random, max_calls, retries=200)


# Il rivale più forte: un programma che, dopo ogni lavoro, ricontrolla tutto il progetto
# e fa il primo lavoro pronto. Sa sempre tutto di tutti: meno chiamate di così è difficile.
def updated_list(session: ChangingSession, team: list[SimulatedAgent], random: Random, max_calls: int) -> None:
    while not session.finished and session.calls < max_calls:
        session.attempt(team[0], session.project.ready(session.done)[0])


def run(system, seed: int, max_calls: int = 200) -> ChangingSession:
    session = ChangingSession(seed)
    system(session, default_team(), Random(f"choices/{seed}"), max_calls)
    return session


##-- Prova --
def main(repetitions: str = "100") -> None:
    field = partial(
        field_coordination, reader=load_reader(texts=TITLES, file=VECTORS), revisable=True, max_steps=3000
    )
    systems = {
        "elenco aggiornato": updated_list,
        "grafo fisso": partial(handwritten_graph, retries=200),
        "grafo rilanciato": restarted_graph,
        "campo, senza avviso": partial(field, warn_others=False),
        "campo": field,
        "campo, rete neurale": partial(field, rule=load_learned_rule()),
        "a caso": random_assignment,
    }
    results = {name: [run(system, seed) for seed in range(int(repetitions))] for name, system in systems.items()}
    print_table(results)

    # Stessi progetti e stesse risposte: si confronta progetto per progetto.
    print("\nchiamate in più dell'elenco aggiornato, e lavori sbagliati alla fine:")
    best = results["elenco aggiornato"]
    for name, sessions in results.items():
        gaps = [mine.calls - other.calls for mine, other in zip(sessions, best)]
        margin = 1.96 * stdev(gaps) / len(gaps) ** 0.5
        print(f"{name:21}{mean(gaps):+8.2f} ± {margin:.2f}{mean(s.wrong_at_the_end() for s in sessions):10.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
