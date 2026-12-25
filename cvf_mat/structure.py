"""Struttura del campo: fogli, griglia e bordi. Non contiene dei dati.

Il campo è una pila di fogli sulla stessa griglia. Lo stato è un unico tensore:

    [parallel, channels, rows, cols]    math: Φ(x, t)

    parallel    copie indipendenti del campo, simulate insieme (permette appunto il parallelismo)
    channels    i canali che distinguono i vari fogli
    rows, cols  la griglia: il centro della cella (row, col) ha posizione
                x = (col + 0.5) / cols, y = (row + 0.5) / rows

I commenti `# math: <simbolo>` collegano una variabile al suo simbolo nelle equazioni.
"""

from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati
import torch  # per creare gli indici di righe e colonne in `cells_around`
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme


##-- Singolo foglio --
# Un foglio del campo.
@dataclass(frozen=True) # costruttore, immutabile, confrontabile
class LayerStructure:
    name: str  # math: il pedice di Φ_name
    channels: int = 1  # numeri salvati in ogni cella  math: componenti di Φ_name
    diffusion_rate: float = 0.1  # velocità iniziale con cui si allarga; poi è apprendibile  math: D
    error_avoidance: float = 0.0  # quanto in fretta si allontana dalle zone a rischio; 0 = resta dov'è  math: μ


##-- Pila di fogli --
# Nome di ogni tipo di bordo nelle funzioni di padding di PyTorch.
# Adoperato per rispettaare le condizioni al bordo di campo Ω: wrap o closed.
PADDING_TYPE = {
    "wrap": "circular",  # chi esce da un lato rientra dall'altro
    "closed": "replicate",  # il bordo è un muro: non esce nulla
}

# Creiamo tutti i fogli, più la griglia e i bordi.
@dataclass(frozen=True) # costruttore, immutabile, confrontabile
class FieldStructure:
    layers: tuple[LayerStructure, ...]  # math: i blocchi Φ_name di Φ
    size: tuple[int, int] = (64, 64)  # (righe, colonne)  math: discretizza Ω = [0, 1)²
    cell_size: float = 1.0  # distanza tra i centri di due celle vicine  math: Δx
    edges: str = "wrap"  # "wrap" o "closed"  math: condizione al bordo di Ω (per rendere il campo un toro)

    def __post_init__(self) -> None:
        # Controlli di consistenza al momento della creazione dell'oggetto
        if self.edges not in PADDING_TYPE:
            raise ValueError(f"edges must be one of {tuple(PADDING_TYPE)}, got {self.edges!r}")
        
        names = [layer.name for layer in self.layers]
        if len(set(names)) != len(names):
            raise ValueError("layer names must be unique")
        
        if "error" not in names and any(layer.error_avoidance for layer in self.layers):
            raise ValueError("error_avoidance needs a layer named 'error'")

    # Proprietà calcolate a partire dagli attributi

    # Numero totale di canali C
    @property
    def channels(self) -> int:
        return sum(layer.channels for layer in self.layers)  # math: C

    @property
    def wraps_around(self) -> bool:
        return self.edges == "wrap"

    @property
    def padding_mode(self) -> str:
        return PADDING_TYPE[self.edges]

    # funzione che ritorna uno slice, che seleziona i canali del foglio dato il nome
    # Canali di un foglio. Con stabilita una struttura di default: task 0:1, execution 1:9, error 9:10.
    def slice(self, name: str) -> slice:
        start = 0
        
        for layer in self.layers:
            if layer.name == name:
                return slice(start, start + layer.channels)
            start += layer.channels
        raise KeyError(name) # se non trova il nome del foglio, alza un'eccezione


    # Funzione che ritorna le righe e colonne di un quadrato centrato in (row, col) con lato 2 * radius + 1
    # Se il bordo è "wrap", le celle fuori rientrano dal lato opposto
    # Se il bordo è "closed", le celle fuori sono ignorate (non scritte)
    # La funzione ritorna anche una maschera booleana "inside" che indica quali celle sono dentro la griglia
    def cells_around(
        self,
        row: int,  # math: i
        col: int,  # math: j
        radius: int,
        device=None,
    ) -> tuple[Tensor, Tensor, Tensor]:
        n_rows, n_cols = self.size
        offsets = torch.arange(-radius, radius + 1, device=device)
        rows, cols = row + offsets, col + offsets
        if self.wraps_around:
            # Con wrap inside è tutta True; con closed è False solo per le celle fuori dalla griglia, che così vengono ignorate
            inside = torch.ones(len(offsets), len(offsets), dtype=torch.bool, device=device)
            return rows % n_rows, cols % n_cols, inside
        
        inside = ((rows >= 0) & (rows < n_rows))[:, None] & ((cols >= 0) & (cols < n_cols))[None, :]
        return rows.clamp(0, n_rows - 1), cols.clamp(0, n_cols - 1), inside


##-- Struttura predefinita --
# I tre fogli del prototipo.
def default_structure(
    size: tuple[int, int] = (64, 64),
    execution_channels: int = 8,  # math: componenti di Φ_execution
) -> FieldStructure:
    return FieldStructure(
        layers=(
            # Quanto lavoro attende. Si allarga più in fretta, così richieste vicine si sovrappongono.
            LayerStructure("task", 1, diffusion_rate=0.20, error_avoidance=1.0),  # math: Φ_task
            
            # Di cosa tratta il lavoro. Si allarga poco, per restare dov'è stato scritto,
            # ma evita l'errore come "task", altrimenti la descrizione si staccherebbe dal lavoro.
            LayerStructure("execution", execution_channels, diffusion_rate=0.05, error_avoidance=1.0),  # math: Φ_execution
            
            # Quanto è rischioso lavorare in quella zona.
            LayerStructure("error", 1, diffusion_rate=0.10),  # math: Φ_error
        ),
        size=size,
    )
