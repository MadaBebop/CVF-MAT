"""
Questa classe definisce il campo: il suo stato e i modi per leggerlo e modificarlo dall'esterno

trovi:
    Come evolve nel tempo -> in dynamics.py
    Quando si attivano gli agenti -> in gate.py
"""

import torch  # per creare lo stato e fare i calcoli sulle griglie
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .structure import FieldStructure  # dice quanti fogli ci sono e quanto è grande la griglia


# Campo latente: stato e orologio. Non contiene parametri apprendibili.
class LatentField:

    #-- Stato --
    def __init__(
        self,
        structure: FieldStructure,
        parallel: int = 1,  # copie indipendenti da simulare insieme
        device: torch.device | str | None = None,
        dtype: torch.dtype = torch.float32,
    ) -> None:
        self.structure = structure
        # Il campo parte vuoto: [parallel, channels, rows, cols].
        self.state = torch.zeros(parallel, structure.channels, *structure.size, device=device, dtype=dtype)  # math: Φ
        self.time = 0.0  # il tempo math: t

    # Grado di parallellismo. Numero di copie del campo.
    @property
    def parallel(self) -> int:
        return self.state.shape[0]

    # I canali di un foglio. È una "vista": scriverci modifica il campo.
    def layer(self, name: str) -> Tensor:
        return self.state[:, self.structure.slice(name)]  # math: Φ_name

    #-- Iniezione delle richieste --
    # Aggiunge a un foglio 'N' macchie "morbide", una per posizione
    # `strength` può essere un numero solo, uno per macchia 'N' o uno per
    # macchia e canale [N, canali del foglio].
    # math: Φ(x) -> Φ(x) + Σ_n a_n exp(-|x - x_n|² / 2σ²)
    ## Inject: è un punto molto ostico e non molto semplice da capire. Per questo ho messo molti commenti e anche un esempio di come funziona.
    @torch.no_grad() # Esplicito che non serve il gradiente perché non è un passo di apprendimento
    def inject(
        self,
        layer: str,
        positions: Tensor,  # [N, 2], coordinate (x, y) tra 0 e 1  math: x_n
        strength: Tensor | float = 1.0,  # altezza al centro  math: a_n
        width: float = 0.05,  # larghezza, come frazione della griglia  math: σ
        instance: int = 0,  # quale copia del campo
    ) -> None:
        
        # Esempio seguito nei commenti: 2 richieste (N = 2) sul foglio "task"
        # (1 canale), griglia 64 x 64. Tra parentesi quadre la forma dei tensori.

        # 1. Dove scrivere: i canali del foglio e la dimensione della griglia
        channels = self.structure.slice(layer)  # "task" -> 0:1
        n_rows, n_cols = self.structure.size

        # I tensori nuovi devono stare sullo stesso dispositivo (CPU o GPU che sia) e
        # avere lo stesso tipo di numeri dello stato, altrimenti torch darà problemi
        tensor_options = {"device": self.state.device, "dtype": self.state.dtype}

        # 2. Un'altezza per ogni macchia e per ogni canale: [N, canali] -> [2, 1].
        positions = torch.as_tensor(positions, **tensor_options).reshape(-1, 2)  # [2, 2]  math: x_n
        strength = torch.as_tensor(strength, **tensor_options)  # math: a_n
        
        if strength.dim() == 1:
            strength = strength[:, None]  # da [N] a [N, 1]: None aggiunge un asse lungo 1
        # expand ripete i valori mancanti: con strength = 1.0 tutte le altezze sono 1.
        strength = strength.expand(positions.shape[0], channels.stop - channels.start)

        # 3. Quanto dista ogni colonna (x) e ogni riga (y) dal centro di ogni macchia.
        # (arange + 0.5) / n è il centro di ogni cella: 0.008, 0.023, ... 0.992.
        # Togliendo i centri delle macchie si ottiene una riga di distanze per macchia: [2, 64].
        distance_x = (torch.arange(n_cols, **tensor_options) + 0.5) / n_cols - positions[:, 0:1]  # math: x − x_n, asse x
        distance_y = (torch.arange(n_rows, **tensor_options) + 0.5) / n_rows - positions[:, 1:2]  # math: x − x_n, asse y

        if self.structure.wraps_around:
            # Senza bordi (wrap) la via più breve può passare dal lato opposto: tra 0.98
            # e 0.02 la distanza non è 0.96 ma 0.04 (es: 0.96 - round(0.96) = -0.04)
            distance_x = distance_x - distance_x.round()
            distance_y = distance_y - distance_y.round()

        # 4. Distanza di ogni cella dal centro, con Pitagora: y² + x².
        # I None incrociano righe e colonne: [2, 64, 1] + [2, 1, 64] -> [2, 64, 64],
        # cioè una griglia intera per ogni macchia. La radice non serve!
        # la formula della campana usa proprio la distanza al quadrato.
        squared_distance = distance_y[:, :, None] ** 2 + distance_x[:, None, :] ** 2  # math: |x − x_n|²

        # 5. La forma della macchia: vale 1 al centro e cala con la distanza.
        # A distanza `width` vale 0.61, al doppio 0.14, al triplo 0.01.
        bell = torch.exp(-squared_distance / (2 * width**2))  # [2, 64, 64]  math: exp(−|x − x_n|² / 2σ²)

        # 6. Moltiplica ogni macchia per la sua altezza, le somma e le aggiunge al foglio.
        # Lettere di einsum: n = macchia, k = canale, r = riga, c = colonna.
        # n manca dopo la freccia, quindi si somma su tutte le macchie:
        # [2, 1] e [2, 64, 64] -> [1, 64, 64], la forma del foglio "task".
        # La somma pesata di tutte le macchie è aggiunta al foglio!
        self.state[instance, channels] += torch.einsum("nk,nrc->krc", strength, bell)  # math: Σ_n a_n exp(…)


    #-- Lettura e scrittura degli agenti --
    # Copia di tutti i fogli nel quadrato intorno a (row, col): [channels, lato, lato]
    # Metodo che serve per leggere un quadrato di lato 2*radius+1 intorno a (row, col) per tutti i canali
    def read_patch(
        self,
        instance: int,
        row: int,  # math: i
        col: int,  # math: j
        radius: int,
    ) -> Tensor:
        # Restituisce un quadrato di lato 2*radius+1 intorno a (row, col) per tutti i canali.
        rows, cols, _ = self.structure.cells_around(row, col, radius, self.state.device)
        return self.state[instance][:, rows[:, None], cols[None, :]]


    # Write_patch: scrive un quadrato di lato 2*radius+1 intorno a (row, col) per tutti i canali
    # Il quadrato è dato da `change`, che deve avere la stessa forma di quello letto con read_patch
    # Le celle fuori dalla griglia sono ignorate (non scritte)
    @torch.no_grad() # Esplicito che non serve il gradiente perché non è un passo di apprendimento
    def write_patch(
        self,
        instance: int,
        row: int,  # math: i
        col: int,  # math: j
        change: Tensor,
    ) -> None:
        radius = (change.shape[-1] - 1) // 2
        # NB 'inside' è una maschera booleana che indica quali celle sono dentro la griglia
        rows, cols, inside = self.structure.cells_around(row, col, radius, self.state.device)
        channels = torch.arange(change.shape[0], device=self.state.device)[:, None, None]
        # La funzione index_put_ permette di scrivere in un tensore usando indici.
        # Qui scrive nelle posizioni (channels, rows, cols) del tensore self.state[instance] i valori di change * inside.
        # L'argomento accumulate=True permette di sommare i valori se più celle finiscono sulla stessa posizione (succede nei casi con bordi "closed").
        self.state[instance].index_put_(
            (channels, rows[None, :, None], cols[None, None, :]),
            (change * inside).to(self.state.dtype),  # azzera le celle fuori dalla griglia
            accumulate=True,  # con bordi "closed" più celle possono finire sulla stessa
        )
