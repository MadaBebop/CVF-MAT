"""
Il campo coordina agenti veri, su lavori che dipendono davvero l'uno dall'altro.

In real_agents.py eravamo noi a dire che un lavoro partito troppo presto era sprecato.
Qui nessuno lo dice: chi parte presto lavora lo stesso, ma al posto dei risultati che
gli servono legge "(non ancora deciso)" e deve indovinare. Se indovina, vale.

Dalla radice del progetto, con Ollama acceso:  python -m experiments.true_dependencies
"""

import sys  # per leggere quanti progetti provare
from collections import Counter  # conta i tentativi
from functools import partial  # fissa alcune opzioni di un sistema
from random import Random  # scelte ripetibili
from statistics import mean, stdev  # media e variabilità

from .chained_jobs import MISSING, STEPS, TITLES, chained_project  # i lavori concatenati
from .compare import print_table  # la stessa tabella delle altre prove
from .field_system import field_coordination  # il campo
from .growth_rules import load_learned_rule  # la rete già allenata
from .projects import Subtask  # i sotto-compiti
from .real_agents import ANSWERS, saved_answer  # il modello linguistico, con le risposte già date
from .rivals import handwritten_graph, random_assignment  # i sistemi a confronto
from .simulated_agents import SimulatedAgent, WorkSession, default_team  # il registro del lavoro e la squadra
from .texts import load_reader  # le descrizioni da scrivere nel campo, ricavate dai titoli

VECTORS = ANSWERS.with_name("chained_vectors.pt")  # i numeri dell'encoder per i titoli


##-- Registro del lavoro --
# Come quello di sempre, ma tiene anche i risultati e li passa a chi ne ha bisogno.
class ChainedSession(WorkSession):
    def __init__(self, seed: int) -> None:
        self.setting, project = chained_project(seed)
        super().__init__(project, seed)
        self.results: dict[str, str] = {}  # il risultato di ogni lavoro finito
        self.request_tries: Counter = Counter()  # quante volte ogni richiesta è già stata fatta
        self.guessed = 0  # partiti troppo presto, ma andati bene lo stesso

    # Risposta numero `number` a una richiesta: uguale per tutti i sistemi.
    def answer(self, request: str, number: int) -> str:
        return saved_answer(request, seed=1000 * (self.seed + 1) + number)

    # Il risultato di un lavoro o, se non è ancora finito, quello che darà quando avrà
    # tutto ciò che gli serve. Lo usa solo il controllo, per giudicare chi è partito presto.
    def settled(self, name: str) -> str:
        if name in self.results:
            return self.results[name]
        step = STEPS[name]
        values = {needed: self.settled(needed) for needed in step.depends_on}
        request = step.request(self.setting, values)
        for number in range(1, 201):
            answer = self.answer(request, number)
            if step.is_right(self.setting, values, answer):
                return answer
        raise RuntimeError(f"no right answer for {name!r} in project {self.seed}")

    def attempt(
        self, agent: SimulatedAgent, subtask: Subtask, place_factor: float = 1.0, help_size: float = 0.0
    ) -> bool:
        self.calls += 1
        if subtask.name in self.done:
            self.repeated += 1
            return True
        step = STEPS[subtask.name]
        early = any(needed not in self.results for needed in step.depends_on)
        request = step.request(self.setting, {needed: self.results.get(needed, MISSING) for needed in step.depends_on})
        self.request_tries[request] += 1
        answer = self.answer(request, self.request_tries[request])
        if step.is_right(self.setting, {needed: self.settled(needed) for needed in step.depends_on}, answer):
            self.done.add(subtask.name)
            self.results[subtask.name] = answer
            self.guessed += early
            return True
        if early:
            self.too_early += 1
        else:
            self.failed += 1
        return False


def run(system, seed: int, max_calls: int = 200) -> ChainedSession:
    session = ChainedSession(seed)
    system(session, default_team(), Random(f"choices/{seed}"), max_calls)
    return session


##-- Prova --
def main(repetitions: str = "100") -> None:
    reader = load_reader(texts=TITLES, file=VECTORS)
    systems = {
        "grafo, non si arrende": partial(handwritten_graph, retries=200),
        "grafo, 4 tentativi": handwritten_graph,
        "campo": partial(field_coordination, reader=reader),
        "campo, rete neurale": partial(field_coordination, reader=reader, rule=load_learned_rule()),
        "a caso": random_assignment,
    }
    results = {name: [run(system, seed) for seed in range(int(repetitions))] for name, system in systems.items()}
    print_table(results)

    # Stessi progetti e stesse risposte: si confronta progetto per progetto.
    print("\nchiamate in più del grafo che non si arrende, e lavori riusciti indovinando:")
    ideal = results["grafo, non si arrende"]
    for name, sessions in results.items():
        gaps = [mine.calls - best.calls for mine, best in zip(sessions, ideal)]
        margin = 1.96 * stdev(gaps) / len(gaps) ** 0.5
        print(f"{name:21}{mean(gaps):+8.2f} ± {margin:.2f}{mean(session.guessed for session in sessions):10.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
