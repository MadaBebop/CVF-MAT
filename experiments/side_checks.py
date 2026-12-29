"""
I controlli a parte, da cui vengono alcuni numeri citati in RISULTATI.md nelle prove 1, 3 e 9:

    no_spreading       il campo quando le notizie restano dove sono nate
    trainings          la rete allenata molte volte, con e senza l'aiuto dato da noi
    more_tries         il grafo a mano con 9 tentativi invece di 4
    specialist_choice  quale specialista sceglie l'encoder per ogni frase
    sentence_pairs     quanto si somigliano due frasi, prima e dopo averle messe sulla mappa
    circular_waits     quando le attese ricavate dalle frasi girano in tondo

Il codice dei primi controlli non era stato salvato: questo è riscritto, con più casi.

Dalla radice del progetto, con Ollama acceso per l'ultimo:
    python -m experiments.export_data trainings no_spreading ...
    python -m experiments.summarize trainings no_spreading ...
"""

from itertools import combinations  # ogni coppia di frasi
from random import Random  # scelte ripetibili

import torch  # operazioni di base sui tensori
import torch.nn as nn  # i pezzi con cui si costruisce la rete
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .field_system import field_coordination  # il campo
from .growth_rules import LearnedRule  # la rete con l'aiuto
from .hidden_links import (
    all_before, ask_each, ask_planner, everyone_else, mixed_jobs, nearest,
)
from .projects import random_project  # i progetti finti
from .simulated_agents import WorkSession, default_team  # il registro del lavoro e la squadra
from .texts import AREA_OF, SPECIALISTS, TEXTS, load_reader  # le frasi e i loro numeri
from .train import FIRST_PROJECT, learn, practise  # come si allena la rete

ABSENT = -1.0  # al posto di `needed`: qui non c'è nessun sotto-compito


##-- Le due reti --
# Per ogni sotto-compito, la somma degli appunti sulle notizie segnate in `chosen` (1 sì, 0 no).
# Nel campo `chosen` è uguale in ogni cella, e si può fare una moltiplicazione sola per tutta
# la griglia: stesso risultato di growth_rules.py, circa dieci volte più in fretta.
def add_up(chosen: Tensor, notes: Tensor) -> Tensor:  # [..., altri], [..., altri, note_size]
    if chosen.dim() == 4:  # [sotto-compiti, 1, 1, altri] e [grid, grid, altri, note_size]
        return torch.tensordot(chosen[:, 0, 0], notes, dims=([1], [2]))
    return (chosen[..., None] * notes).sum(dim=-2)


# La rete di growth_rules.py, che guarda solo le notizie che il sotto-compito aspetta.
class HelpedRule(LearnedRule):
    def score(self, needed: Tensor, news: Tensor, own: Tensor) -> Tensor:
        notes = add_up(needed, self.take_note(news[..., None]))
        return self.decide(torch.cat([notes, own[..., None]], dim=-1))[..., 0]


# Senza aiuto: prende appunti su tutte le notizie, anche quelle che non aspetta.
# Di ognuna sa se la aspetta: a cosa serva saperlo lo deve imparare.
# math: p = σ(g(Σ_j f(news_j, needed_j), own))
class UnaidedRule(LearnedRule):
    def __init__(self, note_size: int = 8, hidden: int = 16, confidence: float = 0.0) -> None:
        super().__init__(note_size, hidden, confidence)
        self.take_note = nn.Sequential(  # math: f
            nn.Linear(2, hidden), nn.SiLU(), nn.Linear(hidden, note_size)
        )

    # `needed` è solo 0 o 1: si scrivono i due appunti possibili per ogni notizia, e si sommano
    # quelli giusti. I posti vuoti, segnati con ABSENT, restano fuori da entrambi.
    def score(self, needed: Tensor, news: Tensor, own: Tensor) -> Tensor:
        notes = sum(
            add_up((needed == waited).float(), self.take_note(torch.stack([news, torch.full_like(news, waited)], dim=-1)))
            for waited in (0.0, 1.0)
        )
        return self.decide(torch.cat([notes, own[..., None]], dim=-1))[..., 0]


WITHOUT_HELP = "field, learned rule without help"
RULES = {"field, learned rule": HelpedRule, WITHOUT_HELP: UnaidedRule}


# Lo stesso allenamento di train.py, in un processo solo: così se ne fanno molti insieme.
# `seed` cambia i numeri da cui parte la rete, e di conseguenza ciò che prova.
def train_alone(system: str, seed: int, rounds: int = 6, projects_per_round: int = 40) -> LearnedRule:
    torch.manual_seed(seed)
    rule = RULES[system]()
    # `learn` allunga le righe corte con lavori che nessuno aspetta. Alla rete senza aiuto
    # sembrerebbero lavori veri: le righe si allungano già qui, segnando i posti vuoti.
    empty = ABSENT if system == WITHOUT_HELP else 0.0
    notebook: list = []
    for round_number in range(rounds):
        first = FIRST_PROJECT + round_number * projects_per_round
        for number in range(first, first + projects_per_round):
            notebook += practise(rule, number)[1]
        longest = max(len(needed) for needed, *_ in notebook)
        learn(rule, [
            (needed + [empty] * (longest - len(needed)), news + [0.0] * (longest - len(news)), own, useful)
            for needed, news, own, useful in notebook
        ])
    rule.confidence = 0.9  # come in `load_learned_rule`
    return rule


# Un progetto da 25 lavori: nell'allenamento non ce n'erano più di 16. La griglia è più
# grande nella stessa proporzione, e le macchie restano larghe uguali.
def play_big_project(rule: LearnedRule, number: int) -> WorkSession:
    session = WorkSession(random_project(levels=5, per_level=5, seed=number), number)
    grid = round(32 * (25 / 9) ** 0.5)
    field_coordination(
        session, default_team(), Random(f"choices/{number}"), 400, rule=rule, grid=grid, spot_width=2.56 / grid,
    )
    return session


# Molti allenamenti, e ognuno affronta gli stessi progetti. `pool` sono i processi che lavorano insieme.
def training_rows(pool, trainings: int = 30, projects: range = range(800000, 800010)):
    cases = [(system, seed) for system in RULES for seed in range(trainings)]
    rules = pool.map(train_alone, *zip(*cases))
    runs = [(case, [pool.submit(play_big_project, rule, number) for number in projects]) for case, rule in zip(cases, rules)]
    for (system, seed), sessions in runs:
        for number, session in zip(projects, sessions):
            session = session.result()
            yield {
                "system": system, "training": seed, "project": number, "finished": int(session.finished),
                "jobs_done": len(session.done), "calls": session.calls, "failed": session.failed,
                "too_early": session.too_early, "repeated": session.repeated,
            }


##-- Le frasi --
# Quale specialista viene scelto al primo tentativo.
def specialist_rows():
    reader = load_reader()
    for kind, texts in TEXTS.items():
        for text in texts:
            chosen = reader.choose_kind(text)
            closeness = {
                f"similarity_to_{name}": round((reader.vectors[text] @ reader.vectors[words]).item(), 4)
                for name, words in SPECIALISTS.items()
            }
            yield {
                "kind": kind, "topic": AREA_OF[text], "chosen": chosen, "right": int(chosen == kind), **closeness,
                "request": text,
            }


# Per ogni coppia di frasi, la distanza al quadrato con tutti i 1024 numeri e con i soli due
# della mappa. Sommate su tutte le coppie, il loro rapporto è la parte di differenze che resta.
def sentence_rows():
    reader = load_reader()
    kinds = {text: kind for kind, texts in TEXTS.items() for text in texts}
    for one, other in combinations(kinds, 2):
        gap = reader.vectors[one] - reader.vectors[other]
        yield {
            "same_kind": int(kinds[one] == kinds[other]), "same_topic": int(AREA_OF[one] == AREA_OF[other]),
            "squared_distance": round((gap @ gap).item(), 6),
            "squared_distance_on_map": round((gap @ reader.map.axes).square().sum().item(), 6),
            "first_request": one, "second_request": other,
        }


##-- Le attese circolari --
# Un lavoro è in un giro se, seguendo le attese, si torna a lui: non può partire mai.
# Una riga per gruppo di progetti e per modo, con le stesse risposte della prova 9.
# Manca "solo somiglianza": lì l'attesa è sempre reciproca, quindi un giro c'è appena se ne trova una.
def circular_rows():
    for projects in (1, 2, 4, 8):
        for mix in range(16 // projects):
            jobs = mixed_jobs(projects, mix)
            everyone, near = everyone_else(jobs), nearest(jobs)
            for name, readable, guesses in (
                ("planner", everyone, ask_planner(jobs)),
                ("each reads all", everyone, ask_each(jobs, everyone)),
                ("each reads 8 nearest", near, ask_each(jobs, near)),
            ):
                in_a_circle = sum(number in before for number, before in enumerate(all_before(guesses)))
                yield {
                    "jobs": len(jobs), "mix": mix, "system": name,
                    "circular": int(in_a_circle > 0), "jobs_in_a_circle": in_a_circle,
                    "true_waits": sum(len(job.needs) for job in jobs),
                    "readable_waits": sum(len(job.needs & set(seen)) for job, seen in zip(jobs, readable)),
                }
