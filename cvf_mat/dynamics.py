"""
Classe che definisce come il campo cambia nel tempo.

A ogni passo agiscono insieme quattro effetti:
    diffusione   ogni foglio si allarga verso le celle vicine    math: D ∇²Φ
    advezione    il lavoro si allontana dalle zone a rischio     math: −∇·(vΦ), v = −μ ∇Φ_error
    interazione  dentro ogni cella i fogli si influenzano        math: R(Φ)
    sorgenti     ingresso esterno, facoltativo                   math: S

    math: ∂Φ/∂t = D ∇²Φ − ∇·(vΦ) + R(Φ) + S

Diffusione e advezione spostano il contenuto tra le celle senza crearne né
toglierne: quello che una cella cede, la vicina lo riceve.
"""

import torch  # operazioni di base sui tensori
import torch.nn as nn  # mattoni con parametri apprendibili: Module, Parameter, Conv2d
import torch.nn.functional as F  # funzioni senza parametri propri: pad, conv2d, softplus
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .field import LatentField  # il campo da far avanzare
from .structure import FieldStructure  # canali, bordi e distanza tra le celle


# Inversa di softplus: serve a partire esattamente dalla velocità configurata.
def inverse_softplus(value: Tensor) -> Tensor:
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

    def forward(self, state: Tensor) -> Tensor:  # math: Φ -> R(Φ)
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

        # Una velocità di diffusione per canale. Passa da softplus per restare positiva durante il training:
        # se negativa, la simulazione esploderebbe
        initial_rate = torch.tensor(  # math: D iniziale
            [layer.diffusion_rate for layer in structure.layers for _ in range(layer.channels)]
        )

        # La velocità di diffusione è un parametro apprendibile, ma non direttamente
        self.raw_diffusion_rate = nn.Parameter(  # math: D = softplus(raw_diffusion_rate)
            inverse_softplus(initial_rate.clamp_min(1e-6))
        )

        # Confronta ogni cella con le 4 vicine. È fisso, non apprendibile.
        kernel = torch.tensor([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]]) / structure.cell_size**2
        self.register_buffer(  # math: ∇² a 5 punti
            "neighbour_kernel", kernel.expand(channels, 1, 3, 3).clone()
        )

        # Quanto ogni canale evita l'errore. Per ora è fisso, non apprendibile.
        self.avoids_error = any(layer.error_avoidance for layer in structure.layers)
        self.register_buffer("error_avoidance", torch.tensor(  # math: μ
            [layer.error_avoidance for layer in structure.layers for _ in range(layer.channels)]
        ))

        self.interaction = LayerInteraction(channels, hidden_channels, decay)  # math: R

    # Velocità di diffusione di ogni canale.
    @property
    def diffusion_rate(self) -> Tensor:
        return F.softplus(self.raw_diffusion_rate)  # math: D

    # Quanto le celle vicine contengono più della cella: se positivo, la cella si riempie.
    def difference_from_neighbours(self, state: Tensor) -> Tensor:  # math: Φ -> ∇²Φ
        padded = F.pad(state, (1, 1, 1, 1), mode=self.structure.padding_mode)
        return F.conv2d(padded, self.neighbour_kernel, groups=state.shape[1])

    # Per ogni cella ottiene il valore delle 4 vicine: destra, sinistra, sotto, sopra.
    def neighbours(self, values: Tensor) -> list[Tensor]:
        padded = F.pad(values, (1, 1, 1, 1), mode=self.structure.padding_mode)
        return [
            padded[..., 1:-1, 2:],
            padded[..., 1:-1, :-2],
            padded[..., 2:, 1:-1],
            padded[..., :-2, 1:-1],
        ]

    # Per ogni cella, quale quota del contenuto passa a ciascuna vicina per unità
    # di tempo. Si va solo dove il rischio è più basso: se la vicina rischia di più, 0.
    def share_leaving(self, error: Tensor) -> list[Tensor]:  # math: Φ_error -> max(v, 0) / Δx, v = −μ ∇Φ_error
        avoidance = self.error_avoidance.view(1, -1, 1, 1) / self.structure.cell_size**2  # math: μ / Δx²
        return [avoidance * (error - other).clamp(min=0) for other in self.neighbours(error)]

    # Come share_leaving, ma nel verso opposto: quale quota di ciascuna vicina arriva qui.
    def share_arriving(self, error: Tensor) -> list[Tensor]:  # math: Φ_error -> max(−v, 0) / Δx
        avoidance = self.error_avoidance.view(1, -1, 1, 1) / self.structure.cell_size**2  # math: μ / Δx²
        return [avoidance * (other - error).clamp(min=0) for other in self.neighbours(error)]

    # Spostamento via dalle zone a rischio: ciò che arriva dalle vicine meno ciò che se ne va.
    # La quota si applica sempre alla cella da cui si parte (schema upwind).
    def drift_away_from_error(self, state: Tensor) -> Tensor:  # math: Φ -> −∇·(vΦ)
        error = state[:, self.structure.slice("error")]  # math: Φ_error
        change = torch.zeros_like(state)
        for other, arriving, leaving in zip(
            self.neighbours(state), self.share_arriving(error), self.share_leaving(error)
        ):
            change = change + arriving * other - leaving * state
        return change

    # Velocità con cui cambia ogni valore dello stato.
    def rate_of_change(
        self,
        state: Tensor,  # math: Φ
        source: Tensor | None = None,  # math: S
    ) -> Tensor:
        spreading = self.diffusion_rate.view(1, -1, 1, 1) * self.difference_from_neighbours(state)  # math: D ∇²Φ
        change = spreading + self.interaction(state)  # math: D ∇²Φ + R(Φ)

        # Se il campo evita l'errore, aggiunge anche l'advezione (il contenuto si allontana dalle celle più rischiose)
        if self.avoids_error:
            change = change + self.drift_away_from_error(state)  # math: − ∇·(vΦ)
        return change if source is None else change + source  # math: ∂Φ/∂t

    # Passo più lungo possibile: oltre, una cella cederebbe più di quello che
    # contiene, e i valori oscillano ed esplodono. Più il rischio cambia da una
    # cella all'altra, più il passo deve essere corto.
    # Un'interazione molto forte può richiederne uno ancora più corto: qui non è controllata.
    @torch.no_grad()
    def max_stable_time_step(self, state: Tensor) -> float:  # math: Φ -> Δt_max
        # Quota totale che lascia ogni cella: prima la diffusione, poi l'advezione.
        total_leaving = 4 * self.diffusion_rate.view(1, -1, 1, 1) / self.structure.cell_size**2  # math: 4D / Δx²
        if self.avoids_error:
            error = state[:, self.structure.slice("error")]  # math: Φ_error
            total_leaving = total_leaving + sum(self.share_leaving(error))  # math: + Σ max(v, 0) / Δx
        return 1.0 / total_leaving.max().item()

    # Fa avanzare il campo di `time_step` (Eulero esplicito, x risolvere equazioni differenziali ordinarie). Se è più del passo
    # sicuro lo divide in tappe: così gli agenti intervengono a intervalli regolari
    # anche quando il rischio costringe ad avanzare piano.
    def step(
        self,
        field: LatentField,
        time_step: float,  # math: Δt
        source: Tensor | None = None,  # math: S
    ) -> LatentField:
        remaining = time_step
        while remaining > 0:
            limit = self.max_stable_time_step(field.state)  # math: Δt_max
            if not limit > time_step / 10_000:  # vale anche se il campo contiene valori non validi (NaN)
                raise ValueError(f"the field is unstable: safe time step is {limit:.4g}")
            short_step = min(remaining, limit)  # math: Δt della tappa
            # Crea un tensore nuovo, non modifica il vecchio: serve a PyTorch per il training
            field.state = field.state + short_step * self.rate_of_change(field.state, source)  # math: Φ <- Φ + Δt ∂Φ/∂t
            remaining -= short_step
        field.time += time_step  # math: t <- t + Δt
        return field
