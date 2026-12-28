"""
Confronta i sistemi sugli stessi progetti e stampa una tabella.

Si lancia dalla radice del progetto:  python -m experiments.compare
"""

from concurrent.futures import ProcessPoolExecutor  # più progetti insieme, uno per processore
from functools import partial  # fissa un'opzione di un sistema, per provarne due versioni
from random import Random  # le scelte casuali dei sistemi
from statistics import mean, median, stdev  # media, valore tipico, e quanto i risultati variano

import torch  # solo per limitare i processori usati da ogni progetto

from .field_system import field_coordination  # il campo
from .growth_rules import load_learned_rule  # la rete già allenata
from .projects import random_project  # i progetti da completare
from .rivals import handwritten_graph, random_assignment  # i sistemi a confronto
from .simulated_agents import WorkSession, default_team  # il registro del lavoro e la squadra
from .texts import load_reader  # descrizioni e specialisti ricavati dalle frasi

SYSTEMS = {
    "a caso": random_assignment,
    "a caso, ordine noto": partial(random_assignment, knows_order=True),
    "campo, ordine dato": partial(field_coordination, order_from_outside=True),
    "campo, senza errore": partial(field_coordination, error_signal=0.0),
    "campo": field_coordination,
    "campo, rete neurale": partial(field_coordination, rule=load_learned_rule()),
    "grafo a mano": handwritten_graph,
    # Da qui in poi il tipo di lavoro non è dato: va capito dalla frase.
    "testo: campo, fisso": partial(field_coordination, reader=load_reader(), change_specialist=False),
    "testo: campo": partial(field_coordination, reader=load_reader()),
    # Posizione dal significato della frase, così com'è e poi allontanando chi è troppo vicino.
    "testo: significato": partial(field_coordination, reader=load_reader(), place_by_meaning=True),
    "testo: signif. largo": partial(field_coordination, reader=load_reader(), place_by_meaning=True, spaced=True),
    "testo: grafo": partial(handwritten_graph, reader=load_reader()),
}


# Fa affrontare a un sistema un progetto. Il numero 7 è lo stesso per tutti i
# sistemi, con la stessa fortuna per gli agenti.
def run_project(system, max_calls: int, number: int) -> WorkSession:
    session = WorkSession(random_project(seed=number), seed=number)
    # Seed diverso da quello del progetto: con lo stesso, le scelte del
    # sistema risulterebbero legate a come è fatto il progetto.
    choices = Random(f"choices/{number}")
    system(session, default_team(), choices, max_calls)
    return session


# Fa affrontare a un sistema i progetti da 0 a `repetitions`, in parallelo.
def run_system(system, repetitions: int = 400, max_calls: int = 200) -> list[WorkSession]:
    # Un solo processore per progetto: su griglie così piccole dividerne uno rallenta.
    with ProcessPoolExecutor(max_workers=8, initializer=torch.set_num_threads, initargs=(1,)) as workers:
        return list(workers.map(partial(run_project, system, max_calls), range(repetitions), chunksize=5))


# Una riga per sistema. Il ± è l'incertezza della media (intervallo al 95%):
# due sistemi sono davvero diversi solo se la distanza è ben più grande. Pochi
# progetti bloccati alzano molto la media: la mediana dice quanto costa quello tipico.
def print_table(results: dict[str, list[WorkSession]]) -> None:
    print(f"{'sistema':21}{'completati':>11}{'chiamate':>15}{'mediana':>9}{'falliti':>9}{'in anticipo':>13}{'ripetuti':>10}")
    for name, sessions in results.items():
        calls = [session.calls for session in sessions]
        uncertainty = 1.96 * stdev(calls) / len(calls) ** 0.5
        print(
            f"{name:21}"
            f"{mean(session.finished for session in sessions):>11.1%}"
            f"{mean(calls):>9.2f} ± {uncertainty:.2f}"
            f"{median(calls):>9.0f}"
            f"{mean(session.failed for session in sessions):>9.2f}"
            f"{mean(session.too_early for session in sessions):>13.2f}"
            f"{mean(session.repeated for session in sessions):>10.2f}"
        )


if __name__ == "__main__":
    print_table({name: run_system(system) for name, system in SYSTEMS.items()})
