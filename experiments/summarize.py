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
SETTINGS = ("loss", "zone_radius", "jobs", "useful_if", "failures_avoided", "job_steps", "model", "left_by_colleague")
WHICH_PROJECT = ("mix", "project", "job", "repeat")
WORDS = ("system", "workers", "kind", "topic", "answer", "request", "reading")  # non sono misure
# In queste prove qualche progetto è impossibile per il modello, o resta a metà: si
# contano solo quelli finiti da tutti, escludendo dal conto chi non finisce mai o spesso resta a metà.
ONLY_FINISHED = {
    "changing_projects": ("fixed graph", "random"), "parallel": (),
    "lost_communications": ("direct messages",),
    # Le due onde che ogni tanto si rompono.
    "wave_settings": ("field, spread 0.14, growth 0.80", "field, spread 0.16, growth 0.60, fainter traces"),
}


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


##-- Tabelle particolari --
# Servono ai controlli di side_checks.py, che non confrontano sistemi progetto per progetto.
def by_system(rows: list[dict]) -> dict[str, list[dict]]:
    groups = defaultdict(list)
    for row in rows:
        groups[row["system"]].append(row)
    return groups


# Un allenamento "sempre bloccato" non finisce nessuno dei progetti.
def trainings(rows: list[dict]) -> None:
    for system, played in by_system(rows).items():
        shares = defaultdict(list)
        for row in played:
            shares[row["training"]].append(int(row["finished"]))
        print(
            f"    {system:34}{len(shares)} allenamenti: {sum(not any(one) for one in shares.values())} sempre bloccati, "
            f"{sum(all(one) for one in shares.values())} mai; progetti finiti {mean(int(row['finished']) for row in played):.1%}"
        )


def specialist_choice(rows: list[dict]) -> None:
    for kind in dict.fromkeys(row["kind"] for row in rows):
        right = [int(row["right"]) for row in rows if row["kind"] == kind]
        print(f"    {kind:8}{sum(right)} giuste su {len(right)}")
    print(f"    {'tutte':8}{sum(int(row['right']) for row in rows)} giuste su {len(rows)}")


# Se l'encoder riconosce il tipo di lavoro, la frase più vicina è spesso dello stesso tipo.
# Lo stesso per l'argomento. Accanto, quante volte succederebbe scegliendo una frase a caso.
def sentence_pairs(rows: list[dict]) -> None:
    kept = sum(float(row["squared_distance_on_map"]) for row in rows) / sum(float(row["squared_distance"]) for row in rows)
    print(f"    differenze che restano sulla mappa: {kept:.1%}")
    for distance, where in (("squared_distance", "con 1024 numeri"), ("squared_distance_on_map", "sulla mappa")):
        nearest = {}
        for row in rows:
            for request in (row["first_request"], row["second_request"]):
                if request not in nearest or float(row[distance]) < float(nearest[request][distance]):
                    nearest[request] = row
        for column, what in (("same_kind", "tipo"), ("same_topic", "argomento")):
            found = mean(int(row[column]) for row in nearest.values())
            by_chance = mean(int(row[column]) for row in rows)
            print(f"    {where}, la frase più vicina ha lo stesso {what}: {found:.0%} (a caso {by_chance:.0%})")


def circular_waits(rows: list[dict]) -> None:
    for system, groups in by_system(rows).items():
        print(f"    {system:24}attese circolari in {sum(int(row['circular']) for row in groups)} gruppi su {len(groups)}")
    for size in dict.fromkeys(row["jobs"] for row in rows):
        seen = [row for row in rows if row["jobs"] == size and row["system"] == "each reads 8 nearest"]
        share = sum(int(row["readable_waits"]) for row in seen) / sum(int(row["true_waits"]) for row in seen)
        print(f"    con {size} lavori, tra gli 8 più vicini c'è il {share:.0%} di ciò che serve")


OWN_TABLES = {
    "trainings": trainings, "specialist_choice": specialist_choice, "sentence_pairs": sentence_pairs,
    "circular_waits": circular_waits,
}


def table(name: str) -> None:
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if name in OWN_TABLES:
        print(f"\n===== {name}")
        OWN_TABLES[name](rows)
        return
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
            print(f"    {system:48}{averages}   | " + ", ".join(f"{measure} {difference(values[measure], first[measure])}" for measure in compared))


if __name__ == "__main__":
    for chosen in sys.argv[1:] or sorted(path.stem for path in DATA.glob("*.csv")):
        table(chosen)
