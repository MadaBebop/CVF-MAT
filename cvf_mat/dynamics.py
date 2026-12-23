"""
Classe che definisce come il campo cambia nel tempo.

A ogni passo agiscono insieme tre effetti:
    diffusione   ogni foglio si allarga verso le celle vicine    math: D ∇²Φ
    interazione  dentro ogni cella i fogli si influenzano        math: R(Φ)
    sorgenti     ingresso esterno, facoltativo                   math: S

    math: ∂Φ/∂t = D ∇²Φ + R(Φ) + S

Solo la diffusione sposta informazione tra le celle.
*Manca ancora l'advezione, cioè il trasporto in una direzione*
"""

import torch  # operazioni di base sui tensori
import torch.nn as nn  # mattoni con parametri apprendibili: Module, Parameter, Conv2d
import torch.nn.functional as F  # funzioni senza parametri propri: pad, conv2d, softplus
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .field import LatentField  # il campo da far avanzare
from .structure import FieldStructure  # canali, bordi e distanza tra le celle


# Inversa di softplus: serve a partire esattamente dalla velocità configurata.
def _inverse_softplus(value: Tensor) -> Tensor:
    return value + torch.log(-torch.expm1(-value))


##-- Interazione tra fogli --
# Come i fogli si influenzano dentro una cella, senza guardare le vicine.
# math: R(Φ) = K Φ + N_θ(Φ) − λ Φ
# Prima del training le due influenze valgono zero: resta solo il decadimento.
class LayerInteraction(nn.Module):
    def __init__(
        self,
        channels: int,  # math: C
        hidden_channels: int = 32,
        decay: float = 0.0,  # velocità con cui tutto svanisce da solo  math: λ
    ) -> None:
        super().__init__()
        # Tabella: la voce [i, j] dice quanto il canale j spinge il canale i.
        self.channel_influence = nn.Parameter(torch.zeros(channels, channels))  # math: K
        # Piccola rete per gli effetti che la tabella non può esprimere.
        # Le convoluzioni 1x1 lavorano su una cella alla volta.
        self.nonlinear_influence = nn.Sequential(  # math: N_θ
            nn.Conv2d(channels, hidden_channels, kernel_size=1),
            nn.SiLU(),
            nn.Conv2d(hidden_channels, channels, kernel_size=1),
        )
        nn.init.zeros_(self.nonlinear_influence[-1].weight)
        nn.init.zeros_(self.nonlinear_influence[-1].bias)
        self.decay = decay  # math: λ

    def forward(self, state: Tensor) -> Tensor:  # math: Φ → R(Φ)
        linear = torch.einsum("ij,pjrc->pirc", self.channel_influence, state)  # math: K Φ
        return linear + self.nonlinear_influence(state) - self.decay * state


##-- Evoluzione nel tempo --
# Fa avanzare il campo nel tempo, tutti i fogli insieme.
class FieldDynamics(nn.Module):
    def __init__(
        self,
        structure: FieldStructure,
        hidden_channels: int = 32,
        decay: float = 0.0,  # math: λ
    ) -> None:
        super().__init__()
        self.structure = structure
        channels = structure.channels  # math: C

        # Una velocità di diffusione per canale. Passa da softplus per restare
        # positiva durante il training: se negativa, la simulazione esplode.
        initial_rate = torch.tensor(  # math: D iniziale
            [layer.diffusion_rate for layer in structure.layers for _ in range(layer.channels)]
        )
        self.raw_diffusion_rate = nn.Parameter(  # math: D = softplus(raw_diffusion_rate)
            _inverse_softplus(initial_rate.clamp_min(1e-6))
        )

        # Confronta ogni cella con le 4 vicine. È fisso, non apprendibile.
        kernel = torch.tensor([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]]) / structure.cell_size**2
        self.register_buffer(  # math: ∇² a 5 punti
            "neighbour_kernel", kernel.expand(channels, 1, 3, 3).clone()
        )

        self.interaction = LayerInteraction(channels, hidden_channels, decay)  # math: R

    # Velocità di diffusione di ogni canale.
    @property
    def diffusion_rate(self) -> Tensor:
        return F.softplus(self.raw_diffusion_rate)  # math: D

    # Quanto le celle vicine contengono più della cella: se positivo, la cella si riempie.
    def difference_from_neighbours(self, state: Tensor) -> Tensor:  # math: Φ → ∇²Φ
        padded = F.pad(state, (1, 1, 1, 1), mode=self.structure.padding_mode)
        return F.conv2d(padded, self.neighbour_kernel, groups=state.shape[1])

    # Velocità con cui cambia ogni valore dello stato.
    def rate_of_change(
        self,
        state: Tensor,  # math: Φ
        source: Tensor | None = None,  # math: S
    ) -> Tensor:
        spreading = self.diffusion_rate.view(1, -1, 1, 1) * self.difference_from_neighbours(state)  # math: D ∇²Φ
        change = spreading + self.interaction(state)  # math: D ∇²Φ + R(Φ)
        return change if source is None else change + source  # math: ∂Φ/∂t

    # Passo più lungo che la diffusione tollera: oltre, i valori oscillano ed esplodono.
    # Un'interazione molto forte può richiedere un passo più corto: qui non è controllata.
    def max_stable_time_step(self) -> float:
        fastest = self.diffusion_rate.detach().max().item()  # math: D_max
        return self.structure.cell_size**2 / (4.0 * fastest)  # math: Δx² / (4 D_max)

    # Fa avanzare il campo di `time_step` (Eulero esplicito).
    def step(
        self,
        field: LatentField,
        time_step: float,  # math: Δt
        source: Tensor | None = None,  # math: S
    ) -> LatentField:
        limit = self.max_stable_time_step()  # math: Δx² / (4 D_max)
        if time_step > limit:
            raise ValueError(f"time_step={time_step} is longer than the safe limit {limit:.4g}")
        # Crea un tensore nuovo, non modifica il vecchio: serve a PyTorch per il training.
        field.state = field.state + time_step * self.rate_of_change(field.state, source)  # math: Φ ← Φ + Δt ∂Φ/∂t
        field.time += time_step  # math: t ← t + Δt
        return field
