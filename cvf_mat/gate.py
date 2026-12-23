"""Decide dove si attivano gli agenti: dal campo continuo a una lista di siti.

Un sito è una cella in cui il campo è concentrato oltre una soglia ed è un
picco: così una richiesta attiva un solo agente, non uno per cella.
"""

from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati

import torch  # operazioni di base sui tensori
import torch.nn as nn  # solo per nn.Module, la classe base del gate
import torch.nn.functional as F  # pad e max_pool2d, per confrontare una cella con le vicine
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .field import LatentField  # il campo da osservare
from .structure import FieldStructure  # per trovare i fogli osservati e le celle vicine


# Un punto in cui un agente deve agire.
@dataclass(frozen=True)
class Activation:
    instance: int  # quale copia del campo
    row: int  # math: i
    col: int  # math: j
    energy: float  # quanto il campo è concentrato lì  math: e(x)


"""
Trasforma "energia sopra la soglia" in una lista di siti.

Criteri per misurare l'energia di una cella:
    "concentration"  quanto contengono i fogli osservati; si attiva sui picchi
                     math: e(x) = ‖Φ_w(x)‖₂
    "front"          quanto cambiano intorno alla cella; si attiva sui
                     fronti, mai sui picchi
                     math: e(x) = ‖∇Φ_w(x)‖

La soglia è fissa, quindi il campo deve svuotarsi (agenti che consumano il
lavoro, o decay > 0): altrimenti le richieste si accumulano e prima o poi
tutto il campo la supera.
"""
class ActivationGate(nn.Module):
    CRITERIA = ("concentration", "front")

    def __init__(
        self,
        structure: FieldStructure,
        threshold: float,  # math: ε
        watched_layers: tuple[str, ...],  # fogli osservati; non mescolare grandezze diverse  math: w
        criterion: str = "concentration",
        peak_window: int = 5,  # lato del quadrato in cui il sito deve essere il più forte
        max_activations: int = 8,  # massimo di siti per copia del campo e per chiamata
        cooldown: int = 10,  # chiamate di pausa intorno a un sito dopo l'attivazione
    ) -> None:
        super().__init__()
        if criterion not in self.CRITERIA:
            raise ValueError(f"criterion must be one of {self.CRITERIA}")
        if peak_window % 2 == 0:
            raise ValueError("peak_window must be odd, so the square has a centre cell")
        if not watched_layers:
            raise ValueError("name the layers whose concentration drives the gate")
        self.structure, self.criterion = structure, criterion
        self.threshold = threshold  # math: ε
        self.peak_window, self.max_activations, self.cooldown = peak_window, max_activations, cooldown
        # Canali dei fogli osservati, es. ("task", "error") -> [0, 9].
        watched = [i for name in watched_layers for i in range(*structure.slice(name).indices(structure.channels))]
        self.register_buffer("watched_channels", torch.tensor(watched))  # math: i canali di Φ_w
        # Chiamate di pausa rimaste per ogni cella; creato alla prima chiamata.
        self._silent_for: Tensor | None = None

    # --- Energia -------------------------------------------------------------

    # Energia di ogni cella: [parallel, rows, cols].
    def energy(self, state: Tensor) -> Tensor:  # math: Φ → e(x)
        watched = state[:, self.watched_channels]  # math: Φ_w
        if self.criterion == "concentration":
            # 1e-12 evita una divisione per zero nel training dove il campo è vuoto.
            return watched.square().sum(dim=1).add(1e-12).sqrt()  # math: ‖Φ_w(x)‖₂
        # "front": pendenza lungo x e y, dalla differenza tra le due celle vicine.
        padded = F.pad(watched, (1, 1, 1, 1), mode=self.structure.padding_mode)
        distance = 2 * self.structure.cell_size  # math: 2Δx
        slope_x = (padded[..., 1:-1, 2:] - padded[..., 1:-1, :-2]) / distance  # math: ∂Φ_w/∂x
        slope_y = (padded[..., 2:, 1:-1] - padded[..., :-2, 1:-1]) / distance  # math: ∂Φ_w/∂y
        return (slope_x.square() + slope_y.square()).sum(dim=1).add(1e-12).sqrt()  # math: ‖∇Φ_w(x)‖

    # Versione graduale della soglia, tra 0 e 1, per il training.
    # Da una scelta sì/no il training non può imparare.
    def soft_mask(
        self,
        state: Tensor,  # math: Φ
        transition_width: float = 0.1,  # quanto è graduale il passaggio  math: τ
    ) -> Tensor:
        return torch.sigmoid((self.energy(state) - self.threshold) / transition_width)  # math: m(x) = σ((e(x) − ε) / τ)

    # --- Scelta dei siti -----------------------------------------------------

    # Azzera le pause, per ripartire con un campo nuovo.
    def reset(self) -> None:
        self._silent_for = None

    # Energia massima nel quadrato intorno a ogni cella: dove coincide con la propria, è un picco.
    def _neighbourhood_max(self, energy: Tensor) -> Tensor:  # math: e(x)
        half = self.peak_window // 2
        if self.structure.wraps_around:
            padded = F.pad(energy[:, None], (half, half, half, half), mode="circular")
            return F.max_pool2d(padded, self.peak_window, stride=1)[:, 0]
        return F.max_pool2d(energy[:, None], self.peak_window, stride=1, padding=half)[:, 0]

    # Siti attivi ora, dal più forte, per ogni copia del campo.
    @torch.no_grad()
    def forward(self, field: LatentField) -> list[Activation]:
        energy = self.energy(field.state)  # math: e(x)
        if self._silent_for is None or self._silent_for.shape != energy.shape:
            self._silent_for = torch.zeros(energy.shape, dtype=torch.long, device=energy.device)

        # Candidati: sopra la soglia, picco, non in pausa.
        above = energy > self.threshold  # math: e(x) > ε
        candidates = above & (energy == self._neighbourhood_max(energy)) & (self._silent_for == 0)
        self._silent_for.sub_(1).clamp_(min=0)

        half = self.peak_window // 2
        sites: list[Activation] = []
        for instance in range(energy.shape[0]):
            rows, cols = candidates[instance].nonzero(as_tuple=True)
            if rows.numel() == 0:
                continue
            values = energy[instance, rows, cols]  # math: e(x) dei candidati
            strongest_first = values.argsort(descending=True, stable=True)
            claimed: set[tuple[int, int]] = set()
            picked = 0
            # Ogni sito scelto occupa il suo quadrato: a parità di energia si
            # attiva solo il primo.
            for row, col, value in zip(
                rows[strongest_first].tolist(), cols[strongest_first].tolist(), values[strongest_first].tolist()
            ):
                if (row, col) in claimed:
                    continue
                square_rows, square_cols, _ = self.structure.cells_around(row, col, half, energy.device)
                self._silent_for[instance, square_rows[:, None], square_cols[None, :]] = self.cooldown
                claimed.update((r, c) for r in square_rows.tolist() for c in square_cols.tolist())
                sites.append(Activation(instance, row, col, value))
                picked += 1
                if picked == self.max_activations:
                    break
        return sites
