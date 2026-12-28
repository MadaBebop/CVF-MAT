"""
Rifà le tabelle dai dati grezzi in data/, senza rilanciare nulla: servono solo i CSV e la
libreria standard. Per ogni sistema stampa la media di ogni misura e la differenza dal
primo sistema della prova, calcolata progetto per progetto (± = intervallo al 95%).

Dalla radice del progetto:  python -m experiments.summarize [prova ...]
"""

import csv  # per leggere i dati
import sys  # per scegliere le prove
from collections import defaultdict  # raggruppa le righe
from pathlib import Path  # dove sono i dati
from statistics import mean, stdev  # media e variabilità

DATA = Path(__file__).with_name("data")

# Le colonne che dicono quale caso è, non quanto è andato bene.
SETTINGS = ("zone_radius", "jobs", "useful_if", "failures_avoided", "job_steps", "model", "left_by_colleague")
WHICH_PROJECT = ("mix", "project", "job", "repeat")
WORDS = ("system", "workers", "kind", "topic", "answer", "request", "reading")  # non sono misure
# In queste prove qualche progetto è impossibile per il modello, o resta a metà: si
# contano solo quelli finiti da tutti, escludendo dal conto chi non finisce mai.
ONLY_FINISHED = {"changing_projects": ("fixed graph", "random"), "parallel": ()}


def difference(mine: list[float], other: list[float]) -> str:
    gaps = [one - two for one, two in zip(mine, other, strict=True)]
    return f"{mean(gaps):+.2f} ± {1.96 * stdev(gaps) / len(gaps) ** 0.5:.2f}"


# L'esperienza si confronta lavoro per lavoro: le ripetizioni dello stesso lavoro si
# somigliano, e contarle una per una farebbe sembrare il margine più piccolo.
def per_job(rows: list[dict]) -> list[dict]:
    shares = defaultdict(list)
    for row in rows:
        shares[row["model"], row["left_by_colleague"], row["system"], row["job"]].append(100 * float(row["right"]))
    return [
        {"model": model, "left_by_colleague": left, "system": system, "job": job, "right_percent": mean(values)}
        for (model, left, system, job), values in shares.items()
    ]


def table(name: str) -> None:
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if name == "experience":
        rows = per_job(rows)
    settings = [column for column in rows[0] if column in SETTINGS]
    measures = [column for column in rows[0] if column not in (*SETTINGS, *WHICH_PROJECT, *WORDS)]
    groups = defaultdict(lambda: defaultdict(dict))  # caso → sistema → progetto → riga
    for row in rows:
        project = tuple(row[column] for column in WHICH_PROJECT if column in row)
        groups[tuple(row[column] for column in settings)][row["system"]][project] = row

    print(f"\n===== {name}")
    for case, systems in groups.items():
        kept = set(next(iter(systems.values())))
        if name in ONLY_FINISHED:
            for system, projects in systems.items():
                if system not in ONLY_FINISHED[name]:
                    kept = {project for project in kept if projects[project]["finished"] == "1"}
        order = sorted(kept)
        print("  " + ", ".join(f"{column} {value}" for column, value in zip(settings, case)) + f" ({len(order)} casi)")
        first = None
        for system, projects in systems.items():
            values = {
                # Chi non ha finito non ha un'ora di fine: la colonna si salta.
                measure: [float(projects[project][measure]) for project in order]
                for measure in measures if all(projects[project][measure] != "" for project in order)
            }
            first = first or values
            averages = "  ".join(f"{measure} {mean(column):.2f}" for measure, column in values.items())
            compared = [measure for measure in ("calls", "finished_at_step", "missing_waits", "right_percent") if measure in values and measure in first]
            print(f"    {system:34}{averages}   | " + ", ".join(f"{measure} {difference(values[measure], first[measure])}" for measure in compared))


if __name__ == "__main__":
    for chosen in sys.argv[1:] or sorted(path.stem for path in DATA.glob("*.csv")):
        table(chosen)
