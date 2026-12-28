"""
I sistemi con cui si confronta il campo.

Ognuno è una funzione che porta avanti un progetto finché è finito, finché si
arrende o finché esaurisce le chiamate a disposizione. Lavora solo tramite
`session.attempt`, così i costi si contano allo stesso modo per tutti.
"""

from random import Random  # numeri casuali ripetibili, per chi sceglie a caso

from .simulated_agents import SimulatedAgent, WorkSession  # chi lavora, e il registro del lavoro
from .texts import TextReader  # lo specialista ricavato dalla frase


##-- Assegnazione a caso --
# Il minimo da battere: un agente a caso prova un sotto-compito a caso tra quelli
# non finiti. Non sa chi è bravo in cosa, né quali dipendenze mancano. Con
# `knows_order` sceglie solo tra quelli che possono partire.
def random_assignment(
    session: WorkSession, team: list[SimulatedAgent], random: Random, max_calls: int, knows_order: bool = False
) -> None:
    while not session.finished and session.calls < max_calls:
        if knows_order:
            choices = session.project.ready(session.done)
        else:
            choices = [subtask for subtask in session.project.subtasks if subtask.name not in session.done]
        session.attempt(random.choice(team), random.choice(choices))


##-- Grafo scritto a mano --
# Come LangGraph quando chi lo scrive sa già tutto: segue l'ordine giusto e dà
# ogni sotto-compito al suo specialista. Se fallisce riprova; finiti i tentativi
# si arrende, e il progetto resta incompleto. Con `reader` sa ancora l'ordine, ma lo
# specialista lo ricava dalla frase, esattamente come fa il campo.
def handwritten_graph(
    session: WorkSession, team: list[SimulatedAgent], random: Random, max_calls: int,
    retries: int = 3, reader: TextReader | None = None,
) -> None:
    specialist = {agent.best_at: agent for agent in team}
    # L'ordine in cui sono scritti i sotto-compiti rispetta già le dipendenze.
    for subtask in session.project.subtasks:
        for failures in range(1 + retries):
            if session.calls >= max_calls:
                return
            kind = subtask.kind if reader is None else reader.choose_kind(subtask.text, failures)
            if session.attempt(specialist[kind], subtask):
                break
        else:  # nessun tentativo è riuscito
            return
