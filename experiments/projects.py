"""
Progetti finti su cui mettere alla prova il coordinamento.

Un progetto è un insieme di sotto-compiti, e alcuni possono partire solo
quando altri sono finiti. Le dipendenze le decidiamo noi, quindi sappiamo
sempre quale ordine è giusto e possiamo controllare chi lo rispetta.
"""

from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati
from random import Random  # numeri casuali ripetibili: stesso seed, stesso progetto

from .texts import TEXTS  # le frasi che dicono cosa fare

# Tipi di lavoro: più avanti ogni agente ne saprà fare alcuni meglio di altri.
KINDS = ("design", "code", "test")


##-- Singolo sotto-compito --
@dataclass(frozen=True)
class Subtask:
    name: str
    kind: str  # uno dei tipi in KINDS
    depends_on: tuple[str, ...] = ()  # nomi dei sotto-compiti da finire prima
    text: str = ""  # cosa c'è da fare, a parole


##-- Progetto intero --
# Ogni sotto-compito può dipendere solo da quelli scritti prima di lui:
# così due sotto-compiti non possono mai aspettarsi a vicenda.
@dataclass(frozen=True)
class Project:
    subtasks: tuple[Subtask, ...]

    def __post_init__(self) -> None:
        seen: set[str] = set()
        for subtask in self.subtasks:
            if subtask.name in seen:
                raise ValueError(f"subtask names must be unique, {subtask.name!r} is repeated")
            for needed in subtask.depends_on:
                if needed not in seen:
                    raise ValueError(f"{subtask.name!r} depends on {needed!r}, which does not come before it")
            seen.add(subtask.name)

    # Sotto-compiti che possono partire ora: non ancora fatti e con tutte le dipendenze finite.
    def ready(self, done: set[str]) -> list[Subtask]:
        return [
            subtask for subtask in self.subtasks
            if subtask.name not in done and all(needed in done for needed in subtask.depends_on)
        ]


##-- Generatore --
# Crea un progetto casuale a livelli. Il primo livello può partire subito; ogni
# sotto-compito dei successivi aspetta uno o due di quelli del livello prima.
def random_project(
    levels: int = 3,  # quanti passaggi in fila, come minimo, per finire
    per_level: int = 3,  # quanti sotto-compiti si possono fare insieme
    seed: int = 0,
    texts: dict[str, tuple[str, ...]] = TEXTS,  # le frasi tra cui pescare, per tipo di lavoro
) -> Project:
    random = Random(seed)
    # Le frasi di ogni tipo in ordine casuale: se ne prende una alla volta, senza ripetizioni.
    # Hanno un sorteggio a parte, così il resto del progetto non dipende da loro.
    shuffled = {kind: Random(f"texts/{seed}/{kind}").sample(phrases, len(phrases)) for kind, phrases in texts.items()}
    subtasks: list[Subtask] = []
    previous: list[str] = []  # nomi del livello precedente
    for level in range(levels):
        current = []
        for number in range(per_level):
            how_many = min(len(previous), random.randint(1, 2))  # 0 nel primo livello
            depends_on = tuple(sorted(random.sample(previous, how_many)))
            kind = random.choice(KINDS)
            # Finite le frasi di quel tipo resta vuota: succede solo nei progetti molto grandi.
            text = shuffled[kind].pop() if shuffled[kind] else ""
            subtask = Subtask(f"{level}-{number}", kind, depends_on, text)
            subtasks.append(subtask)
            current.append(subtask.name)
        previous = current
    return Project(tuple(subtasks))
