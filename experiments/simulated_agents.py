"""
Agenti finti, che a volte falliscono, e il registro di quello che combinano.

Non usano nessun modello linguistico: riuscire o fallire è un'estrazione a sorte.
Così una prova costa quasi nulla e si può ripetere migliaia di volte.
"""

from collections import Counter  # un dizionario che conta: parte da 0 per ogni voce nuova
from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati
from random import Random  # numeri casuali ripetibili

from .projects import KINDS, Project, Subtask  # i sotto-compiti su cui lavorano gli agenti


##-- Agente --
# Uno specialista: riesce quasi sempre nel suo tipo di lavoro, raramente negli altri.
@dataclass(frozen=True)
class SimulatedAgent:
    name: str
    best_at: str  # il tipo di lavoro in cui è bravo, uno di KINDS
    success_when_best: float = 0.9  # probabilità di riuscire nel suo tipo
    success_otherwise: float = 0.3  # probabilità di riuscire negli altri

    def success_rate(self, kind: str) -> float:
        return self.success_when_best if kind == self.best_at else self.success_otherwise


# La squadra predefinita: uno specialista per ogni tipo di lavoro.
def default_team() -> list[SimulatedAgent]:
    return [SimulatedAgent(f"{kind}_agent", best_at=kind) for kind in KINDS]


##-- Registro del lavoro --
# Un progetto in corso: cosa è finito e quanto è costato arrivarci.
# Ogni tentativo passa da `attempt`, quindi i conti sono uguali per tutti i sistemi.
class WorkSession:
    def __init__(self, project: Project, seed: int = 0) -> None:
        self.project = project
        self.seed = seed
        self.done: set[str] = set()  # nomi dei sotto-compiti finiti
        self.calls = 0  # tentativi in tutto: è il costo
        self.failed = 0  # andati male per sfortuna
        self.too_early = 0  # sprecati: mancava ancora una dipendenza
        self.repeated = 0  # sprecati: il sotto-compito era già finito
        self.tries: Counter = Counter()  # tentativi per ogni coppia (agente, sotto-compito)

    @property
    def finished(self) -> bool:
        return len(self.done) == len(self.project.subtasks)

    # Un agente prova un sotto-compito. Restituisce True se alla fine risulta fatto.
    # `place_factor` riduce la probabilità di riuscire nei posti difficili: 1 = posto normale.
    # `help_size` è la parte dei fallimenti che un aiuto evita: 0 = nessuna, 1 = tutti.
    def attempt(
        self, agent: SimulatedAgent, subtask: Subtask, place_factor: float = 1.0, help_size: float = 0.0
    ) -> bool:
        self.calls += 1
        if subtask.name in self.done:
            self.repeated += 1
            return True
        if any(needed not in self.done for needed in subtask.depends_on):
            self.too_early += 1
            return False

        self.tries[agent.name, subtask.name] += 1
        if self.succeeds(agent, subtask, self.tries[agent.name, subtask.name], place_factor, help_size):
            self.done.add(subtask.name)
            return True
        self.failed += 1
        return False

    # Com'è andato il tentativo numero `number`. L'esito dipende solo da chi prova, cosa
    # prova e per quante volte ci ha già provato, non dall'ordine: due sistemi diversi
    # hanno la stessa fortuna. Con gli agenti veri è diverso, vedi real_agents.py.
    def succeeds(
        self, agent: SimulatedAgent, subtask: Subtask, number: int, place_factor: float, help_size: float
    ) -> bool:
        luck = Random(f"{self.seed}/{agent.name}/{subtask.name}/{number}").random()  # tra 0 e 1
        success_rate = agent.success_rate(subtask.kind) * place_factor
        success_rate += help_size * (1 - success_rate)
        return luck < success_rate
