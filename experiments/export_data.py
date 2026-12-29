"""
Raccoglie i dati grezzi delle prove: un file CSV per prova, una riga per progetto e per
sistema. Rifà le prove con lo stesso codice che stampa le tabelle; le risposte del
modello già salvate non vengono richieste di nuovo.

I nomi delle colonne e dei sistemi sono in inglese, perché i dati sono pensati per
essere condivisi. Sono spiegati in data/README.md.

Dalla radice del progetto:
    python -m experiments.export_data                     tutte, tranne experience
    python -m experiments.export_data trouble parallel    solo quelle indicate
    python -m experiments.export_data experience          con Ollama acceso, circa un'ora
I controlli di side_checks.py sono compresi; gli allenamenti (trainings) durano circa mezz'ora.
"""

import csv  # il formato dei dati
import sys  # per leggere quali prove raccogliere
from concurrent.futures import ProcessPoolExecutor  # più progetti insieme
from functools import partial  # fissa alcune opzioni di un sistema
from itertools import islice  # i primi progetti adatti
from multiprocessing import Lock  # un solo processo alla volta scrive le risposte
from pathlib import Path  # dove salvare
from random import Random  # scelte ripetibili

from . import (
    changing_projects, closeness, compare, language_agent, lost_communications, parallel_work, real_agents, side_checks,
    trouble, true_dependencies, wave_settings,
)
from .chained_jobs import TITLES  # i lavori con dipendenze vere
from .experience import ADVICE, RESULTS  # cosa si può leggere prima di un lavoro
from .field_system import field_coordination  # il campo
from .growth_rules import load_learned_rule  # la rete già allenata
from .hidden_links import ask_each, ask_planner, best_threshold, by_similarity, everyone_else, mistakes, mixed_jobs, nearest
from .jobs import JOBS  # i lavori veri
from .language_agent import do_job  # l'agente vero
from .projects import random_project  # i progetti finti
from .rivals import handwritten_graph, random_assignment  # i sistemi a confronto
from .simulated_agents import WorkSession, default_team  # il registro del lavoro e la squadra
from .texts import load_reader  # le descrizioni ricavate dalle frasi

DATA = Path(__file__).with_name("data")
PROCESSES = 10


##-- Un progetto, una riga --
# Ogni funzione affronta un progetto e restituisce ciò che va nella riga.
def counts(session: WorkSession) -> dict:
    return {
        "finished": int(session.finished), "calls": session.calls, "failed": session.failed,
        "too_early": session.too_early, "repeated": session.repeated,
    }


def play_simulated(system, number: int) -> dict:
    return counts(compare.run_project(system, 200, number))


def play_trouble(options: dict, reach: float, number: int) -> dict:
    return counts(trouble.run_project(options, reach, number))


def play_placement(options: dict, side: int, number: int) -> dict:
    session = WorkSession(random_project(side, side, seed=number), number)
    field_coordination(session, default_team(), Random(f"choices/{number}"), 400, reader=load_reader(), **options)
    return counts(session)


def play_closeness(options: dict, number: int) -> dict:
    calls, read, useful = closeness.play(options, number)
    return {"calls": calls, "experiences_read": read, "experiences_useful": useful}


# Qui il progetto non si ricava dal numero: arriva già pronto, insieme al suo numero.
def play_real(system, numbered_project) -> dict:
    return counts(real_agents.run(system, *numbered_project))


def play_dependencies(system, number: int) -> dict:
    session = true_dependencies.run(system, number)
    return counts(session) | {"guessed": session.guessed}


def play_changing(system, number: int) -> dict:
    session = changing_projects.run(system, number)
    return counts(session) | {"wrong_at_the_end": session.wrong_at_the_end()}


def play_parallel(system, job_steps: int, workers: int, number: int) -> dict:
    session = parallel_work.run(system, job_steps, workers, 60, number)
    return counts(session) | {"finished_at_step": session.finished_at}


def play_losses(system, job_steps: int, workers: int, number: int) -> dict:
    session = parallel_work.run(system, job_steps, workers, 60, number)
    return counts(session) | {"finished_at_step": session.finished_at, "communications": session.sent}


##-- Le prove --
# Ogni prova elenca i suoi casi: (cosa scrivere all'inizio della riga, funzione, progetti).
# Il primo sistema è quello con cui si confrontano gli altri.
def coordination() -> list:
    reader, learned = load_reader(), load_learned_rule()
    systems = {
        "handwritten graph, 4 tries": handwritten_graph,
        "random": random_assignment,
        "random, knows the order": partial(random_assignment, knows_order=True),
        "field, order given": partial(field_coordination, order_from_outside=True),
        "field, no error signal": partial(field_coordination, error_signal=0.0),
        "field": field_coordination,
        "field, learned rule": partial(field_coordination, rule=learned),
        "text: field, fixed specialist": partial(field_coordination, reader=reader, change_specialist=False),
        "text: field": partial(field_coordination, reader=reader),
        "text: handwritten graph, 4 tries": partial(handwritten_graph, reader=reader),
    }
    return [({"system": name}, partial(play_simulated, system), range(400)) for name, system in systems.items()]


def trouble_zone() -> list:
    names = {"resta fermo": "stays", "advezione": "advection", "salta a caso": "random jump"}
    numbers = range(trouble.FIRST_PROJECT, trouble.FIRST_PROJECT + 500)
    return [
        ({"zone_radius": reach, "system": names[name]}, partial(play_trouble, options, reach), numbers)
        for reach in (0.0, 0.1, 0.2, 0.3) for name, options in trouble.REACTIONS.items()
    ]


def placement() -> list:
    options = {
        "random": {}, "random, spaced": {"spaced": True}, "meaning": {"place_by_meaning": True},
        "meaning, spaced": {"place_by_meaning": True, "spaced": True},
    }
    return [
        ({"jobs": side * side, "system": name}, partial(play_placement, chosen, side), range(700000, 700000 + projects))
        for side, projects in ((3, 200), (4, 100)) for name, chosen in options.items()
    ]


def simulated_experience() -> list:
    names = {"a caso": "random", "significato": "meaning", "signif. largo": "meaning, spaced", "legge tutto": "reads everything"}
    useful = {"same kind": closeness.same_kind, "same topic": closeness.same_area}
    return [
        (
            {"useful_if": label, "failures_avoided": size, "system": names[name]},
            partial(play_closeness, {"useful_to": useful_to, "help_size": size, **options}), closeness.PROJECTS,
        )
        for label, useful_to in useful.items() for size in (0.5, 1.0) for name, options in closeness.PLACEMENTS.items()
    ]


def real_jobs() -> list:
    usable = [job for job in JOBS if real_agents.success_share(job) >= 0.25]
    projects = list(islice(real_agents.job_projects(usable), 100))
    reader = load_reader(texts={"jobs": tuple(job.request for job in JOBS)}, file=real_agents.VECTORS)
    systems = {
        "ideal graph": partial(handwritten_graph, retries=200), "handwritten graph, 4 tries": handwritten_graph,
        "field": partial(field_coordination, reader=reader),
        "field, learned rule": partial(field_coordination, reader=reader, rule=load_learned_rule()),
        "random": random_assignment,
    }
    return [({"system": name}, partial(play_real, system), projects) for name, system in systems.items()]


def dependencies() -> list:
    reader = load_reader(texts=TITLES, file=true_dependencies.VECTORS)
    systems = {
        "ideal graph": partial(handwritten_graph, retries=200), "handwritten graph, 4 tries": handwritten_graph,
        "field": partial(field_coordination, reader=reader),
        "field, learned rule": partial(field_coordination, reader=reader, rule=load_learned_rule()),
        "random": random_assignment,
    }
    return [({"system": name}, partial(play_dependencies, system), range(100)) for name, system in systems.items()]


def changing() -> list:
    reader = load_reader(texts=TITLES, file=true_dependencies.VECTORS)
    field = partial(field_coordination, reader=reader, revisable=True, max_steps=3000)
    systems = {
        "updated list": changing_projects.updated_list, "fixed graph": partial(handwritten_graph, retries=200),
        "restarted graph": changing_projects.restarted_graph, "field, no warning": partial(field, warn_others=False),
        "field": field, "field, learned rule": partial(field, rule=load_learned_rule()), "random": random_assignment,
    }
    return [({"system": name}, partial(play_changing, system), range(100)) for name, system in systems.items()]


def parallel() -> list:
    field = partial(parallel_work.parallel_field, reader=load_reader(texts=TITLES, file=true_dependencies.VECTORS))
    systems = {
        "updated list": parallel_work.parallel_list, "restarted graph": parallel_work.parallel_graph,
        # Il ritardo delle lettere, in passi. Con 30 viaggiano piano, un po' come l'onda del campo.
        "direct messages": parallel_work.parallel_messages,
        "direct messages, 30 steps late": partial(parallel_work.parallel_messages, delay=30),
        "field, no warning": partial(field, warn_others=False), "field": field,
    }
    return [
        ({"job_steps": steps, "workers": 3, "system": name}, partial(play_parallel, system, steps, 3), range(100))
        for steps in (1, 15, 55, 200, 500) for name, system in systems.items()
    ]


# Durate: quella misurata su questo computer, e quella più favorevole al campo.
def losses() -> list:
    reader = load_reader(texts=TITLES, file=true_dependencies.VECTORS)
    messages = lost_communications.messages_with_losses
    systems = {
        "repeated messages": partial(messages, repeat=True), "direct messages": messages,
        "repeated messages, 30 steps late": partial(messages, repeat=True, delay=30),
        "relayed messages": lost_communications.relayed_messages,
        "gossip": partial(lost_communications.relayed_messages, gossip=True),
        "field": partial(lost_communications.field_with_losses, reader=reader),
    }
    return [
        (
            {"loss": loss, "job_steps": steps, "workers": 3, "system": name},
            partial(play_losses, partial(system, loss=loss), steps, 3), range(100),
        )
        for steps in (55, 500) for loss in (0.0, 0.1, 0.3, 0.5) for name, system in systems.items()
    ]


# Le prove 8 (perdita zero) e 10 con altre onde. A perdita zero i messaggi ripetuti fanno
# le stesse scelte dei messaggi diretti della prova 8.
def waves() -> list:
    reader = load_reader(texts=TITLES, file=true_dependencies.VECTORS)
    rivals = {
        "repeated messages": partial(lost_communications.messages_with_losses, repeat=True),
        "gossip": partial(lost_communications.relayed_messages, gossip=True),
    }
    cases = []
    for steps, chances, names in (
        (55, (0.0, 0.3, 0.5), wave_settings.WAVES), (500, (0.0, 0.5), wave_settings.LONG_JOB_WAVES),
    ):
        fields = {
            name: partial(
                lost_communications.field_with_losses, reader=reader, max_steps=wave_settings.PATIENCE * steps,
                **wave_settings.wave_options(name),
            )
            for name in names
        }
        cases += [
            (
                {"loss": loss, "job_steps": steps, "workers": 3, "system": name},
                partial(play_losses, partial(system, loss=loss), steps, 3), range(100),
            )
            for loss in chances for name, system in (rivals | fields).items()
        ]
    return cases


# Il campo della prova 1 quando le notizie restano nel quadrato in cui sono state scritte.
def no_spreading() -> list:
    systems = {"field": field_coordination, "field, news does not spread": partial(field_coordination, news_spread=0.0)}
    return [({"system": name}, partial(play_simulated, system), range(400)) for name, system in systems.items()]


# I lavori scritti a parole della prova 3, con un grafo che insiste di più.
def more_tries() -> list:
    reader = load_reader()
    systems = {
        "text: field": partial(field_coordination, reader=reader),
        "text: handwritten graph, 4 tries": partial(handwritten_graph, reader=reader),
        "text: handwritten graph, 9 tries": partial(handwritten_graph, reader=reader, retries=8),
    }
    return [({"system": name}, partial(play_simulated, system), range(400)) for name, system in systems.items()]


EXPERIMENTS = {
    "coordination": coordination, "trouble": trouble_zone, "placement": placement,
    "simulated_experience": simulated_experience, "real_agents": real_jobs, "true_dependencies": dependencies,
    "changing_projects": changing, "parallel": parallel, "lost_communications": losses,
    "wave_settings": waves, "no_spreading": no_spreading, "more_tries": more_tries,
}


##-- Prove senza progetti in corso --
# Le dipendenze da capire: una riga per progetto e per modo di chiederle.
def hidden_links_rows():
    for projects in (1, 2, 4, 8):
        threshold = best_threshold(projects)
        ways = {
            "planner": ask_planner, "each reads all": lambda jobs: ask_each(jobs, everyone_else(jobs)),
            "each reads 8 nearest": lambda jobs: ask_each(jobs, nearest(jobs)),
            "similarity only": lambda jobs: by_similarity(jobs, threshold),
        }
        for mix in range(16 // projects):
            jobs = mixed_jobs(projects, mix)
            for name, way in ways.items():
                # `mistakes` elenca i progetti nell'ordine in cui compaiono tra i lavori.
                order = dict.fromkeys(job.project for job in jobs)
                for project, (missing, useless) in zip(order, mistakes(jobs, way(jobs))):
                    yield {
                        "jobs": projects * 9, "mix": mix, "project": project, "system": name,
                        "true_waits": sum(len(job.needs) for job in jobs if job.project == project),
                        "missing_waits": missing, "useless_waits": useless,
                    }


# L'esperienza degli altri: una riga per risposta del modello, con ciò che ha letto.
def experience_rows():
    names = {
        "nessuna esperienza": "nothing", "nessun consiglio": "nothing", "stesso tipo": "same kind",
        "stesso argomento": "same topic", "non c'entra": "unrelated", "lo stesso, risolto": "same job",
        "sullo stesso lavoro": "same job", "a mano": "written by a person", "a mano, altro tipo": "written by a person, wrong kind",
    }
    for model, what, cases, repeats in (
        ("qwen3.5:4b", "result", RESULTS, 20), ("qwen3.5:4b", "advice", ADVICE, 12),
        ("qwen3.5:9b", "result", RESULTS, 12), ("qwen3.5:9b", "advice", ADVICE, 12),
    ):
        language_agent.MODEL = model
        language_agent.write_advice.cache_clear()  # i consigli dell'altro modello non valgono
        for number, job in enumerate(JOBS):
            for case, prepare in cases.items():
                for repeat in range(repeats):
                    reading = prepare(job, Random(f"{case}/{job.request}/{repeat}"))
                    answer = do_job(job.request, reading, seed=repeat)
                    yield {
                        "model": model, "left_by_colleague": what, "system": names[case], "job": number, "kind": job.kind,
                        "topic": job.area, "repeat": repeat, "right": int(job.is_right(answer)), "answer": answer,
                        "request": job.request, "reading": reading,
                    }
        print(f"  {model}, {what}: fatto", flush=True)


WITHOUT_PROJECTS = {
    "hidden_links": hidden_links_rows, "circular_waits": side_checks.circular_rows,
    "specialist_choice": side_checks.specialist_rows, "sentence_pairs": side_checks.sentence_rows,
    "experience": experience_rows,
}


##-- Salvataggio --
# Scrive man mano in un file provvisorio: se la prova si interrompe, i dati vecchi restano.
def save(name: str, rows) -> None:
    DATA.mkdir(exist_ok=True)
    unfinished = DATA / f"{name}.csv.part"
    total = 0
    with unfinished.open("w", encoding="utf-8", newline="") as file:
        for total, row in enumerate(rows, start=1):
            if total == 1:
                writer = csv.DictWriter(file, row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            file.flush()
    unfinished.replace(DATA / f"{name}.csv")
    print(f"{name}: {total} righe", flush=True)


def rows_of(cases: list, pool: ProcessPoolExecutor):
    # Tutti i casi partono subito: nessun processore resta fermo ad aspettare la fine di un caso.
    runs = [(start, projects, pool.map(play, projects, chunksize=2)) for start, play, projects in cases]
    for start, projects, results in runs:
        for project, result in zip(projects, results):
            yield start | {"project": project if isinstance(project, int) else project[0]} | result


def main(*names: str) -> None:
    with ProcessPoolExecutor(PROCESSES, initializer=parallel_work.prepare, initargs=(Lock(),)) as pool:
        everything = (*EXPERIMENTS, *WITHOUT_PROJECTS, "trainings")
        for name in names or [name for name in everything if name != "experience"]:
            if name in WITHOUT_PROJECTS:
                save(name, WITHOUT_PROJECTS[name]())
            elif name == "trainings":
                save(name, side_checks.training_rows(pool))
            else:
                save(name, rows_of(EXPERIMENTS[name](), pool))


if __name__ == "__main__":
    main(*sys.argv[1:])
