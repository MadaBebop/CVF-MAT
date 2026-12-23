"""
Classe che definisce cos'è un agente e il ciclo che lo esegue nei siti scelti dal gate.
Non ci sono ancora agenti reali: `LocalAgent` è la forma che devono avere.
"""

from typing import Any, Protocol  # Any: risultato di qualsiasi tipo; Protocol: descrive la forma di un agente
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .field import LatentField  # il campo che gli agenti leggono e modificano
from .gate import Activation, ActivationGate  # chi sceglie i siti, e com'è fatto un sito


# Legge una piccola zona del campo e produce un risultato.
# Restituisce sempre due valori: (risultato, modifica). La modifica può essere None; altrimenti ha la forma
# di `patch` e viene sommata al campo: se l'agente non toglie il lavoro
# svolto, viene richiamato nello stesso punto alla fine della pausa.
class LocalAgent(Protocol):  # math: A_θ
    def __call__(
        self,
        patch: Tensor,  # [channels, lato, lato]  math: Φ intorno al sito
        site: Activation, # math: il sito attivo scelto dal gate
    ) -> tuple[Any, Tensor | None]: ...


# Un giro di agenti: in ogni sito attivo legge, agisce e scrive nel campo.
# Va alternato con `FieldDynamics.step`. Perché gli agenti leggano zone
# separate serve gate.peak_window >= 2 * radius + 1.
def dispatch(
    field: LatentField,
    gate: ActivationGate,
    agent: LocalAgent,  # math: A_θ
    radius: int = 3,
) -> list[tuple[Activation, Any]]:

    # Legge e scrive nei siti attivi, uno alla volta.
    results: list[tuple[Activation, Any]] = []
    for site in gate(field):
        patch = field.read_patch(site.instance, site.row, site.col, radius)
        result, change = agent(patch, site)
        if change is not None:
            field.write_patch(site.instance, site.row, site.col, change)
        results.append((site, result))
    return results
