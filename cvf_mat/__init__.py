"""CVF-MAT: agenti coordinati da un campo continuo."""

# Riporta qui le classi dei moduli, così basta scrivere `from cvf_mat import ...`.
from .agents import LocalAgent, dispatch
from .dynamics import FieldDynamics, LayerInteraction
from .field import LatentField
from .gate import Activation, ActivationGate
from .structure import FieldStructure, LayerStructure, default_structure

__version__ = "0.1.0"

__all__ = [
    "Activation",
    "ActivationGate",
    "FieldDynamics",
    "FieldStructure",
    "LatentField",
    "LayerInteraction",
    "LayerStructure",
    "LocalAgent",
    "default_structure",
    "dispatch",
]
