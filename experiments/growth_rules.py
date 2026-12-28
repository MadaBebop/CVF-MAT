"""
Quando un sotto-compito deve crescere nel campo: la regola scritta a mano e
quella imparata da una rete neurale.

Rispondono alla stessa domanda, cella per cella: guardando le notizie arrivate
qui, quanto conviene far lavorare qualcuno su questo sotto-compito? 0 = per
niente, 1 = del tutto. Ricevono le stesse tre cose:
    needed  quali altri sotto-compiti deve aspettare: 1 sì, 0 no    [..., altri]
    news    quanto è arrivata la notizia che ognuno è finito        [..., altri]
    own     quanto è arrivata la notizia che lui stesso è finito    [...]
I puntini sono dimensioni qualsiasi: tutta la griglia, o un elenco di esempi.
"""

from pathlib import Path  # dove sta la rete salvata

import torch  # operazioni di base sui tensori
import torch.nn as nn  # i pezzi con cui si costruisce la rete
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

WEIGHTS = Path(__file__).with_name("learned_rule.pt")  # i numeri imparati, scritti da train.py


##-- Regola scritta a mano --
# Cresce se sono arrivate tutte le notizie che aspetta e non è ancora fatto.
def handwritten_rule(needed: Tensor, news: Tensor, own: Tensor) -> Tensor:
    missing = (needed * (news < 0.5)).sum(dim=-1)  # quante ne mancano
    return ((missing == 0) & (own < 0.5)).float()


##-- Regola imparata --
# Due reti piccolissime. La prima guarda una notizia alla volta e scrive un
# appunto di pochi numeri. Si sommano gli appunti delle sole notizie che il
# sotto-compito aspetta, e la seconda rete decide dalla somma. Così funziona con
# qualsiasi numero di sotto-compiti, scritti in qualsiasi ordine.
# Ignorare le altre notizie è un aiuto dato da noi, non imparato: senza, nei
# progetti più grandi di quelli visti nel training la rete si confondeva.
# math: p = σ(g(Σ_j needed_j f(news_j), own))
class LearnedRule(nn.Module):
    def __init__(self, note_size: int = 8, hidden: int = 16, confidence: float = 0.0) -> None:
        super().__init__()
        self.confidence = confidence  # sotto questa sicurezza non si cresce
        self.take_note = nn.Sequential(  # math: f
            nn.Linear(1, hidden), nn.SiLU(), nn.Linear(hidden, note_size)
        )
        self.decide = nn.Sequential(  # math: g
            nn.Linear(note_size + 1, hidden), nn.SiLU(), nn.Linear(hidden, 1)
        )

    # Il risultato prima di essere portato tra 0 e 1: è la forma che serve al training.
    def score(self, needed: Tensor, news: Tensor, own: Tensor) -> Tensor:
        # Moltiplicare per needed (0 o 1) cancella gli appunti sulle notizie che non aspetta.
        notes = (needed[..., None] * self.take_note(news[..., None])).sum(dim=-2)  # [..., note_size]
        return self.decide(torch.cat([notes, own[..., None]], dim=-1))[..., 0]

    # Aspettare è gratis, sbagliare costa una chiamata: conviene muoversi solo se sicuri.
    # Nel training invece la sicurezza minima è 0, perché è provando che si impara.
    def forward(self, needed: Tensor, news: Tensor, own: Tensor) -> Tensor:  # math: p
        chance = torch.sigmoid(self.score(needed, news, own))
        return chance * (chance > self.confidence)


# La rete già allenata, pronta da usare. La sicurezza minima 0.9 è stata scelta su
# progetti a parte, diversi da quelli del training e da quelli di compare.py.
def load_learned_rule(confidence: float = 0.9) -> LearnedRule:
    if not WEIGHTS.exists():
        raise FileNotFoundError(f"{WEIGHTS.name} not found: run `python -m experiments.train` first")
    rule = LearnedRule(confidence=confidence)
    rule.load_state_dict(torch.load(WEIGHTS))
    return rule
