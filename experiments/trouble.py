"""
L'advezione serve? Una prova in cui il posto conta.

In ogni progetto c'è una zona nascosta dove riesce solo un tentativo su dieci
rispetto al normale, come un posto dove manca uno strumento. Il campo non sa
dov'è: vede solo chi fallisce. Tre modi di reagire a un fallimento:
    resta fermo       riprova nello stesso punto
    advezione         il segnale d'errore spinge via il lavoro
    salta a caso      il lavoro ricomincia in un punto qualsiasi

Risultato su 500 progetti: l'advezione batte nettamente chi resta fermo, ma perde
contro il salto a caso. E dove non ci sono zone difficili costa un po' di più.

Si lancia dalla radice del progetto (circa 6 minuti):  python -m experiments.trouble
"""

from concurrent.futures import ProcessPoolExecutor  # più progetti insieme, uno per processore
from functools import partial  # fissa gli argomenti uguali per tutti i progetti
from random import Random  # posizione della zona e scelte del campo
from statistics import mean, stdev  # la media, e quanto i risultati variano

import torch  # solo per limitare i processori usati da ogni progetto

from .field_system import field_coordination  # il campo
from .projects import random_project  # i progetti da completare
from .simulated_agents import WorkSession, default_team  # il registro del lavoro e la squadra

# Forza e larghezza del segnale sono state scelte su progetti diversi da questi.
REACTIONS = {
    "resta fermo": dict(error_signal=0.0),
    "advezione": dict(error_signal=3.0, error_width=3.0),
    "salta a caso": dict(error_signal=0.0, jump_at_random=True),
}
FIRST_PROJECT = 500_000


def run_project(options: dict, reach: float, number: int) -> WorkSession:
    zone = Random(f"trouble/{number}")
    trouble = (zone.random(), zone.random(), reach) if reach else None
    session = WorkSession(random_project(seed=number), seed=number)
    field_coordination(session, default_team(), Random(f"choices/{number}"), 200, trouble=trouble, **options)
    return session


# Il ± della differenza è calcolato progetto per progetto: è molto più preciso
# che confrontare le due medie.
def main(repetitions: int = 500) -> None:
    print(f"{'raggio zona':12}{'reazione':14}{'completati':>11}{'chiamate':>10}{'falliti':>9}{'ripetuti':>10}{'rispetto a fermo':>20}")
    with ProcessPoolExecutor(max_workers=8, initializer=torch.set_num_threads, initargs=(1,)) as workers:
        for reach in (0.0, 0.1, 0.2, 0.3):
            still: list[int] = []
            for name, options in REACTIONS.items():
                numbers = range(FIRST_PROJECT, FIRST_PROJECT + repetitions)
                sessions = list(workers.map(partial(run_project, options, reach), numbers, chunksize=5))
                calls = [session.calls for session in sessions]
                still = still or calls
                gap = [mine - other for mine, other in zip(calls, still)]
                print(
                    f"{reach:<12}{name:14}"
                    f"{mean(session.finished for session in sessions):>11.1%}{mean(calls):>10.2f}"
                    f"{mean(session.failed for session in sessions):>9.2f}"
                    f"{mean(session.repeated for session in sessions):>10.2f}"
                    f"{mean(gap):>+13.2f} ± {1.96 * stdev(gap) / len(gap) ** 0.5:.2f}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
