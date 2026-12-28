"""
Allena la regola di crescita facendola provare e sbagliare.

Nessuno le mostra la regola giusta. All'inizio decide a caso, e molti tentativi
vanno sprecati. Dopo ogni giro di progetti rilegge i propri appunti (cosa vedeva
nel campo, e se il tentativo è servito) e si corregge.

Si lancia dalla radice del progetto:  python -m experiments.train
"""

from concurrent.futures import ProcessPoolExecutor  # più progetti insieme, uno per processore
from functools import partial  # fissa gli argomenti uguali per tutti i progetti
from random import Random  # le scelte casuali del campo
from statistics import mean  # la media

import torch  # operazioni di base sui tensori
import torch.nn.functional as F  # la misura dell'errore

from .field_system import field_coordination  # il campo in cui si esercita
from .growth_rules import WEIGHTS, LearnedRule  # la rete da allenare, e dove salvarla
from .projects import random_project  # i progetti su cui si esercita
from .simulated_agents import WorkSession, default_team  # il registro del lavoro e la squadra

FIRST_PROJECT = 100_000  # lontano dai progetti usati da compare.py: quelli non li deve vedere


# Un progetto di esercizio. Restituisce com'è andato e gli appunti presi.
# La misura cambia ogni volta, da 4 a 16 sotto-compiti: allenata su una misura
# sola, la rete sbagliava spesso quando ne incontrava una più grande.
# I limiti sono bassi: finché la rete non sa niente, insistere non insegna altro.
def practise(rule: LearnedRule, number: int) -> tuple[WorkSession, list]:
    shape = Random(f"shape/{number}")
    project = random_project(levels=shape.randint(2, 4), per_level=shape.randint(2, 4), seed=number)
    session = WorkSession(project, seed=number)
    notebook: list = []
    # Griglia più grande per i progetti più grandi, con macchie sempre larghe uguali.
    grid = round(32 * (len(project.subtasks) / 9) ** 0.5)
    field_coordination(
        session, default_team(), Random(f"choices/{number}"),
        max_calls=60, max_steps=200, grid=grid, spot_width=2.56 / grid, rule=rule, notebook=notebook,
    )
    return session, notebook


# Corregge la rete sugli appunti, a piccoli passi.
def learn(rule: LearnedRule, notebook: list, corrections: int = 400) -> float:
    # Un tensore vuole righe lunghe uguali: quelle dei progetti piccoli si allungano con
    # degli zeri, cioè con sotto-compiti che nessuno aspetta e che quindi non contano.
    longest = max(len(needed) for needed, *_ in notebook)
    needed, news, own, useful = (torch.tensor(column) for column in zip(*[
        (needed + [0.0] * (longest - len(needed)), news + [0.0] * (longest - len(news)), own, useful)
        for needed, news, own, useful in notebook
    ]))
    optimizer = torch.optim.Adam(rule.parameters(), lr=0.01)
    for _ in range(corrections):
        # Quanto la previsione è lontana da com'è andata davvero: 0 = perfetta.
        mistake = F.binary_cross_entropy_with_logits(rule.score(needed, news, own), useful)
        optimizer.zero_grad()  # dimentica la correzione precedente
        mistake.backward()  # calcola in che direzione spostare ogni numero
        optimizer.step()  # li sposta di poco
    return mistake.item()


def train(rounds: int = 6, projects_per_round: int = 40, seed: int = 0) -> LearnedRule:
    torch.manual_seed(seed)
    rule = LearnedRule()
    notebook: list = []  # gli appunti di tutti i giri
    print(f"{'giro':>4}{'completati':>12}{'chiamate':>10}{'sprecate':>10}{'errore':>9}")
    with ProcessPoolExecutor(max_workers=8, initializer=torch.set_num_threads, initargs=(1,)) as workers:
        for round_number in range(rounds):
            first = FIRST_PROJECT + round_number * projects_per_round  # progetti sempre nuovi
            results = list(workers.map(partial(practise, rule), range(first, first + projects_per_round)))
            sessions = [session for session, _ in results]
            notebook += [note for _, notes in results for note in notes]
            mistake = learn(rule, notebook)
            print(
                f"{round_number:>4}"
                f"{mean(session.finished for session in sessions):>12.0%}"
                f"{mean(session.calls for session in sessions):>10.1f}"
                f"{mean(session.too_early + session.repeated for session in sessions):>10.1f}"
                f"{mistake:>9.3f}",
                flush=True,
            )
    return rule


if __name__ == "__main__":
    torch.save(train().state_dict(), WEIGHTS)
    print(f"salvata in {WEIGHTS.name}")
