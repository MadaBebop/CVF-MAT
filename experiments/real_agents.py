"""
Il campo coordina agenti veri.

Finora riuscire o fallire era un'estrazione a sorte. Qui ogni sotto-compito è uno
dei lavori di jobs.py: lo fa davvero un modello linguistico, e lo corregge il suo
controllo. Tutto il resto, campo compreso, è identico alle prove precedenti.

Tre cose da ricordare:
    - non ci sono specialisti. Dare allo stesso modello istruzioni di mestieri diversi
      non lo rende più bravo in uno (58.7% contro 52.4%, ± 12.6): chi chiamare non conta,
      e la prova misura solo se il campo rispetta l'ordine;
    - l'ordine dei lavori lo inventiamo noi: chi viene dopo deve aspettare, ma non usa
      davvero il risultato di chi viene prima;
    - si usano solo i lavori che riescono almeno una volta su quattro: gli altri
      bloccherebbero qualunque sistema.

Dalla radice del progetto, con Ollama acceso:  python -m experiments.real_agents
"""

import json  # per salvare le risposte
import sys  # per leggere quanti progetti provare
from contextlib import nullcontext  # un lucchetto che non fa nulla, per quando non serve
from functools import partial  # fissa alcune opzioni di un sistema
from itertools import count, islice  # per cercare i progetti adatti
from pathlib import Path  # dove tenere le risposte
from random import Random  # scelte ripetibili
from statistics import mean  # media

from . import language_agent  # il modello linguistico
from .compare import print_table  # la stessa tabella delle altre prove
from .field_system import field_coordination  # il campo
from .growth_rules import load_learned_rule  # la rete già allenata
from .jobs import JOBS, Job  # i lavori veri
from .projects import KINDS, Project, Subtask, random_project  # i progetti
from .rivals import handwritten_graph, random_assignment  # i sistemi a confronto
from .simulated_agents import SimulatedAgent, WorkSession, default_team  # il registro del lavoro e la squadra
from .texts import load_reader  # le descrizioni da scrivere nel campo, ricavate dalle richieste

MODEL = "qwen3.5:9b"
JOB_OF = {job.request: job for job in JOBS}
ANSWERS = Path(__file__).with_name("answers.jsonl")  # una risposta per riga
VECTORS = Path(__file__).with_name("job_vectors.pt")  # i numeri dell'encoder per le richieste


##-- L'agente vero --
# Le risposte già date: con lo stesso `seed` il modello ripeterebbe la stessa, quindi
# rileggerla invece di richiederla non cambia nulla, e le prove si rifanno in fretta.
_answers: dict[str, str] = {}
if ANSWERS.exists():
    _answers.update(json.loads(line) for line in ANSWERS.read_text(encoding="utf-8").splitlines())


# Se più processi usano le risposte insieme, uno solo alla volta scrive nel file.
_file_lock = nullcontext()


def share_answers_file(lock) -> None:
    global _file_lock
    _file_lock = lock


def saved_answer(request: str, seed: int) -> str:
    key = json.dumps([MODEL, language_agent.INSTRUCTIONS, request, seed], ensure_ascii=False)
    if key not in _answers:
        language_agent.MODEL = MODEL
        _answers[key] = language_agent.do_job(request, seed=seed)
        with _file_lock, ANSWERS.open("a", encoding="utf-8") as file:
            file.write(json.dumps([key, _answers[key]], ensure_ascii=False) + "\n")
    return _answers[key]


# Il registro del lavoro di sempre, ma l'esito lo decide il controllo del lavoro.
class RealWorkSession(WorkSession):
    def succeeds(
        self, agent: SimulatedAgent, subtask: Subtask, number: int, place_factor: float, help_size: float
    ) -> bool:
        job = JOB_OF[subtask.text]
        # Chi prova non conta: conta quante volte il lavoro è già stato provato, da chiunque.
        number = sum(tries for (_, name), tries in self.tries.items() if name == subtask.name)
        # Un `seed` diverso per ogni progetto e tentativo, ma uguale per tutti i sistemi.
        return job.is_right(saved_answer(job.request, seed=1000 * (self.seed + 1) + number))


##-- Lavori e progetti --
# Quante volte riesce ogni lavoro, tra 0 e 1.
def success_share(job: Job, tries: int = 12) -> float:
    return mean(job.is_right(saved_answer(job.request, seed)) for seed in range(tries))


# Progetti come quelli di sempre, con le richieste dei lavori al posto delle frasi.
# Si saltano quelli in cui i lavori di un tipo non bastano.
def job_projects(usable: list[Job]):
    texts = {kind: tuple(job.request for job in usable if job.kind == kind) for kind in KINDS}
    for seed in count():
        project = random_project(seed=seed, texts=texts)
        if all(subtask.text for subtask in project.subtasks):
            yield seed, project


def run(system, seed: int, project: Project, max_calls: int = 200) -> RealWorkSession:
    session = RealWorkSession(project, seed=seed)
    system(session, default_team(), Random(f"choices/{seed}"), max_calls)
    return session


##-- Prova --
def main(repetitions: str = "100", at_least: str = "0.25") -> None:
    shares = {job.request: success_share(job) for job in JOBS}
    usable = [job for job in JOBS if shares[job.request] >= float(at_least)]
    for job in JOBS:
        print(f"{job.kind:7}{job.area:21}{shares[job.request]:5.0%}{'' if job in usable else '   escluso'}")
    print(f"\n{len(usable)} lavori usati su {len(JOBS)}\n", flush=True)

    reader = load_reader(texts={"jobs": tuple(job.request for job in JOBS)}, file=VECTORS)
    systems = {
        "a caso": random_assignment,
        "campo": partial(field_coordination, reader=reader),
        "campo, rete neurale": partial(field_coordination, reader=reader, rule=load_learned_rule()),
        "grafo, 4 tentativi": handwritten_graph,
        "grafo, non si arrende": partial(handwritten_graph, retries=200),
    }
    projects = list(islice(job_projects(usable), int(repetitions)))
    print_table({name: [run(system, *project) for project in projects] for name, system in systems.items()})


if __name__ == "__main__":
    main(*sys.argv[1:])
