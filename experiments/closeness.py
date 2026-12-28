"""
Quando conviene che i lavori simili stiano vicini?

Chi finisce un lavoro lascia lì la sua esperienza, e chi lavora vicino la legge.
Serve solo se i due lavori hanno in comune il tipo (disegnare, programmare,
provare) oppure l'argomento (fatture, calendario...): si provano le due ipotesi.
Quanto l'esperienza aiuta lo decidiamo noi: la prova dice quando la posizione
dal significato converrebbe, non che convenga davvero.

Dalla radice del progetto (circa 5 minuti):  python -m experiments.closeness
"""

from concurrent.futures import ProcessPoolExecutor  # più progetti insieme, uno per processore
from functools import partial  # fissa alcune opzioni di una funzione
from random import Random  # scelte ripetibili
from statistics import mean, stdev  # media e variabilità

import torch  # solo per usare un processore a testa

from .field_system import field_coordination  # il campo
from .projects import Subtask, random_project  # i progetti di prova
from .simulated_agents import WorkSession, default_team  # il registro del lavoro e la squadra
from .texts import AREA_OF, load_reader  # le frasi e i loro argomenti

PROJECTS = range(800000, 800200)  # mai usati nelle altre prove


##-- Quando un'esperienza è utile --
def same_kind(finished: Subtask, waiting: Subtask) -> bool:
    return finished.kind == waiting.kind


def same_area(finished: Subtask, waiting: Subtask) -> bool:
    return AREA_OF[finished.text] == AREA_OF[waiting.text]


##-- Prova --
PLACEMENTS = {
    "a caso": {},
    "significato": {"place_by_meaning": True},
    "signif. largo": {"place_by_meaning": True, "spaced": True},
    "legge tutto": {"read_everything": True},  # il massimo possibile: le esperienze arrivano ovunque
}


# Un progetto dall'inizio alla fine: chiamate, ed esperienze lette e utili in tutto.
def play(options: dict, seed: int) -> tuple[int, int, int]:
    session, readings = WorkSession(random_project(seed=seed), seed), []
    field_coordination(
        session, default_team(), Random(f"choices/{seed}"), 200, reader=load_reader(16), readings=readings, **options
    )
    assert session.finished, f"project {seed} is not finished"
    return session.calls, sum(read for read, _ in readings), sum(useful for _, useful in readings)


def main() -> None:
    print(f"{'serve se':14}{'aiuto':>6}  {'posizioni':15}{'chiamate':>9}{'rispetto a caso':>18}{'lette':>7}{'utili':>7}")
    with ProcessPoolExecutor(10, initializer=torch.set_num_threads, initargs=(1,)) as pool:
        for label, useful_to, help_size in (
            ("nessuna", same_kind, 0.0),
            ("stesso tipo", same_kind, 0.5),
            ("stesso tipo", same_kind, 1.0),
            ("stesso argom.", same_area, 0.5),
            ("stesso argom.", same_area, 1.0),
        ):
            at_random = None
            for name, placement in PLACEMENTS.items():
                if help_size == 0 and name == "legge tutto":
                    continue  # senza aiuto leggere non cambia nulla
                options = {"useful_to": useful_to, "help_size": help_size, **placement}
                calls, read, useful = zip(*pool.map(partial(play, options), PROJECTS, chunksize=2))
                at_random = at_random or calls
                # Stessi progetti e stessa fortuna: si confronta progetto per progetto.
                gaps = [mine - other for mine, other in zip(calls, at_random)]
                margin = 1.96 * stdev(gaps) / len(gaps) ** 0.5
                print(
                    f"{label:14}{help_size:6.1f}  {name:15}{mean(calls):9.2f}{mean(gaps):+10.2f} ± {margin:4.2f}"
                    f"{mean(read):8.1f}{sum(useful) / max(sum(read), 1):7.0%}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
