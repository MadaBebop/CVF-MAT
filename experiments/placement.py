"""
Dove mettere ogni sotto-compito sulla griglia. Le posizioni sono coppie (x, y)
tra 0 e 1, e i bordi opposti si toccano: 0.99 e 0.01 sono vicini.
"""

import torch  # operazioni di base sui tensori
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme


# Una mappa del significato: da tanti numeri per frase a due soli.
# Cerca le due direzioni lungo cui le frasi di esempio differiscono di più, e usa
# quelle come assi x e y. Qualcosa si perde per forza, come disegnando il mondo su
# un foglio: alcune frasi diverse finiscono vicine.
class MeaningMap:
    def __init__(self, examples: Tensor) -> None:  # [frasi, numeri]
        self.centre = examples.mean(dim=0)
        # Analisi delle componenti principali: le righe di `directions` sono le
        # direzioni, dalla più importante. Bastano le prime due.
        directions = torch.linalg.svd(examples - self.centre, full_matrices=False).Vh
        self.axes = directions[:2].T
        flat = (examples - self.centre) @ self.axes
        self.lowest, self.highest = flat.min(dim=0).values, flat.max(dim=0).values

    # Sta tra 0.1 e 0.9: i bordi si toccano, e senza margine le frasi più opposte
    # finirebbero una accanto all'altra.
    def __call__(self, vectors: Tensor) -> Tensor:  # [frasi, numeri] -> [frasi, 2]
        flat = (vectors - self.centre) @ self.axes
        return 0.1 + 0.8 * ((flat - self.lowest) / (self.highest - self.lowest)).clamp(0, 1)


# Differenza tra ogni coppia di punti lungo x e y, per la via più breve: [n, n, 2].
def differences(places: Tensor) -> Tensor:
    gap = places[:, None] - places[None]
    return gap - gap.round()


# Allontana i punti troppo vicini, poco alla volta, finché tra tutti c'è almeno
# `distance`. Chi è già abbastanza lontano non si muove, quindi la disposizione
# generale resta simile. Se i punti sono troppi per starci, si ferma lo stesso.
def spread_out(places: Tensor, distance: float, rounds: int = 500) -> Tensor:
    places = places.clone()
    for _ in range(rounds):
        gap = differences(places)
        length = gap.norm(dim=-1).fill_diagonal_(1.0)
        missing = (distance - length).clamp(min=0)  # quanto manca a ogni coppia
        if missing.max() < 1e-4:
            break
        # Ognuno dei due punti fa metà della strada, nella direzione che li separa.
        push = (gap / length.clamp(min=1e-6)[..., None]) * missing[..., None] / 2
        places = (places + push.sum(dim=1)) % 1.0
    return places
