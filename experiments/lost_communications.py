"""
Cosa succede quando le comunicazioni si perdono.

Finora ogni notizia arrivava. Qui ogni comunicazione si perde con una certa probabilità,
la stessa per tutti:
    messaggi semplici    ogni lettera parte una volta sola: se si perde, nessuno lo sa
    messaggi ripetuti    chi riceve conferma, e chi scrive rispedisce finché la conferma
                         non arriva. Si possono perdere anche le conferme
    campo                a ogni passo ogni cella comunica il suo contenuto alle 4 vicine. Se
                         non arriva, la vicina usa l'ultimo valore che aveva sentito

È come se ogni cella fosse un computer a sé: un campo dentro un solo computer, come il
nostro, non ha niente da perdere. Non si perdono, per nessuno, la richiesta del cliente e
i risultati dei lavori, che stanno in un archivio comune.

Criterio, deciso prima di vedere i numeri. Il campo ha un vantaggio se, per almeno due
livelli di perdita di fila, finisce almeno tanti progetti quanti i messaggi ripetuti e
costa meno di loro in chiamate o in tempo, oltre il margine. Battere solo i messaggi
semplici non basta: ripetere un messaggio è un rimedio noto e facile.

Aggiunti dopo aver visto i numeri, per capire da dove viene il vantaggio del campo sui
messaggi ripetuti lenti: i messaggi "a staffetta" e il "passaparola", che viaggiano sulla
stessa griglia del campo.

Dalla radice del progetto, con Ollama acceso:
    python -m experiments.export_data lost_communications
    python -m experiments.summarize lost_communications
"""

from functools import partial  # fissa alcune opzioni della dinamica
from random import Random  # perdite ripetibili

import torch  # operazioni di base sui tensori
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from cvf_mat import FieldDynamics, FieldStructure

from .parallel_work import Post, TimedSession, parallel_field, parallel_messages  # i sistemi, senza perdite
from .texts import TextReader  # le descrizioni da scrivere nel campo

GRID = 32  # celle per lato, come nella prova senza perdite


##-- La posta che perde le lettere --
class LossyPost(Post):
    def __init__(self, delay: int, loss: float, seed: int) -> None:
        super().__init__(delay)
        self.loss = loss
        self.random = Random(f"lost letters/{seed}")

    def send(self, now: int, user: str, sender: str, level: int) -> None:
        if self.random.random() < self.loss:
            self.sent += 1  # spedita, ma non arriverà
        else:
            super().send(now, user, sender, level)


# Rispedisce ogni lettera finché non arriva la conferma. Di ogni mittente a ogni
# destinatario conta solo la notizia più nuova: quella vecchia non serve più.
class RepeatingPost(LossyPost):
    def __init__(self, delay: int, loss: float, seed: int) -> None:
        super().__init__(delay, loss, seed)
        self.patience = 2 * delay + 1  # andata, ritorno e un passo: prima la conferma non può arrivare
        self.unconfirmed: dict[tuple[str, str], tuple[int, int]] = {}  # (a chi, da chi) -> (quando rispedire, gradino)
        self.confirmations: list[tuple[int, str, str, int]] = []  # in viaggio: ora di arrivo, a chi, da chi, gradino

    def send(self, now: int, user: str, sender: str, level: int) -> None:
        super().send(now, user, sender, level)
        self.unconfirmed[user, sender] = (now + self.patience, level)

    def confirm(self, now: int, user: str, sender: str, level: int) -> None:
        self.sent += 1
        if self.random.random() >= self.loss:
            self.confirmations.append((now + self.delay, user, sender, level))

    def collect(self, now: int) -> list[tuple[str, str, int]]:
        for _, user, sender, level in [one for one in self.confirmations if one[0] <= now]:
            # La conferma di una notizia vecchia non vale per quella nuova.
            if (user, sender) in self.unconfirmed and self.unconfirmed[user, sender][1] == level:
                del self.unconfirmed[user, sender]
        self.confirmations = [one for one in self.confirmations if one[0] > now]
        arrived = super().collect(now)
        for letter in arrived:
            self.confirm(now, *letter)
        for (user, sender), (when, level) in list(self.unconfirmed.items()):
            if when <= now:
                self.send(now, user, sender, level)
        return arrived

    def events(self) -> list[int]:
        repeats = [when for when, _ in self.unconfirmed.values()]
        return super().events() + [one[0] for one in self.confirmations] + repeats


# Le lettere passano di cella in cella sulla stessa griglia del campo, una cella per passo:
# le stesse distanze che percorre l'onda. Ogni cella rispedisce alla successiva finché non
# riceve la conferma, quindi una perdita costa pochi passi e non l'intero viaggio.
class RelayPost(LossyPost):
    def __init__(self, names: list[str], loss: float, seed: int) -> None:
        super().__init__(1, loss, seed)
        places = Random(f"choices/{seed}")  # gli stessi posti che il campo dà ai lavori  math: x_n
        self.cells = {name: (int(places.random() * GRID), int(places.random() * GRID)) for name in names}

    # Le celle da attraversare. La via più breve può passare dal lato opposto della griglia.
    def distance(self, one: str, other: str) -> int:
        gaps = [abs(a - b) for a, b in zip(self.cells[one], self.cells[other])]
        return max(1, sum(min(gap, GRID - gap) for gap in gaps))

    # Il viaggio si calcola tutto alla partenza: quando arriverà non dipende da nient'altro.
    def send(self, now: int, user: str, sender: str, level: int) -> None:
        arrival = now
        for _ in range(self.distance(user, sender)):
            arrived = confirmed = False
            while not confirmed:
                self.sent += 1
                if self.random.random() >= self.loss:
                    arrived = True
                    self.sent += 1  # la conferma
                    confirmed = self.random.random() >= self.loss
                if not arrived:
                    arrival += 3  # andata, ritorno e un passo, come in RepeatingPost
            arrival += 1
        self.letters.append((arrival, user, sender, level))


# Il passaparola: a ogni passo ogni cella ripete alle 4 vicine le notizie che conosce. Sono
# le stesse comunicazioni del campo, con le stesse perdite, ma senza equazione: una notizia
# c'è o non c'è, invece di dover crescere fino al gradino.
class GossipPost(RelayPost):
    def __init__(self, names: list[str], loss: float, seed: int) -> None:
        super().__init__(names, loss, seed)
        self.arrivals = torch.Generator().manual_seed(seed)

    def send(self, now: int, user: str, sender: str, level: int) -> None:
        knows = torch.zeros(GRID, GRID, dtype=torch.bool)
        knows[self.cells[sender]] = True
        arrival = now
        while arrival == now or not knows[self.cells[user]]:  # almeno un passo, come ogni lettera
            arrives = torch.rand(4, GRID, GRID, generator=self.arrivals) >= self.loss
            neighbours = [knows.roll(shift, side) for side in (0, 1) for shift in (1, -1)]
            knows = knows | (torch.stack(neighbours) & arrives).any(dim=0)
            arrival += 1
        self.letters.append((arrival, user, sender, level))


def relayed_messages(session: TimedSession, workers: int, max_calls: int, loss: float, gossip: bool = False) -> None:
    names = [subtask.name for subtask in session.project.subtasks]
    parallel_messages(session, workers, max_calls, post=(GossipPost if gossip else RelayPost)(names, loss, session.seed))
    if gossip:
        session.sent = 4 * GRID**2 * session.now  # come nel campo


def messages_with_losses(
    session: TimedSession, workers: int, max_calls: int, loss: float, repeat: bool = False, delay: int = 1
) -> None:
    post = (RepeatingPost if repeat else LossyPost)(delay, loss, session.seed)
    parallel_messages(session, workers, max_calls, post=post)


##-- Il campo che perde le comunicazioni --
"""
Come FieldDynamics, ma ogni cella conosce le vicine solo da ciò che le arriva. A ogni passo
la comunicazione da una cella a una vicina si perde con probabilità `loss`, tutti i canali
insieme; al suo posto resta l'ultimo valore arrivato.

La diffusione resta stabile: ogni valore nuovo è ancora una media tra il proprio e valori
che le vicine hanno avuto davvero, quindi non supera mai il massimo già visto. La massa
invece non si conserva più esattamente, perché una cella può cedere contenuto a una vicina
che non lo ha ancora saputo. Per le notizie non conta, perché crescono da sole fino al
gradino; per il lavoro in attesa è un piccolo errore, corretto dall'ingresso continuo.
"""
class LossyDynamics(FieldDynamics):
    def __init__(self, structure: FieldStructure, decay: float, loss: float, seed: int) -> None:
        super().__init__(structure, decay=decay)
        self.loss = loss
        self.random = torch.Generator().manual_seed(seed)
        # L'ultimo valore sentito da ognuna delle 4 vicine. All'inizio il campo è vuoto, e tutti lo sanno.
        self.heard = torch.zeros(4, 1, structure.channels, *structure.size)

    # Riguarda solo la diffusione: qui nessuno scrive errore, quindi l'advezione è sempre zero.
    def difference_from_neighbours(self, state: Tensor) -> Tensor:  # math: Φ -> ∇²Φ
        arrives = torch.rand(4, 1, 1, *self.structure.size, generator=self.random) >= self.loss
        self.heard = torch.where(arrives, torch.stack(self.neighbours(state)), self.heard)
        return (self.heard.sum(dim=0) - 4 * state) / self.structure.cell_size**2


# `options` sono altre scelte di parallel_field, per esempio quanto è veloce l'onda.
def field_with_losses(
    session: TimedSession, workers: int, max_calls: int, loss: float, reader: TextReader, **options
) -> None:
    dynamics_type = partial(LossyDynamics, loss=loss, seed=session.seed)
    parallel_field(session, workers, max_calls, reader, grid=GRID, dynamics_type=dynamics_type, **options)
    session.sent = 4 * GRID**2 * session.now  # ogni cella parla alle 4 vicine, a ogni passo
