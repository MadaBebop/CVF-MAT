# CVF-MAT

**Continuum Vector-Field Multi-Agent Architecture.** Prototipo sperimentale che sostituisce il grafo discreto dei sistemi multi-agente (LangGraph, CrewAI) con un campo latente continuo Φ(x, t), fatto evolvere da una PDE di reazione-diffusione-advezione. Agenti locali si attivano dove la concentrazione supera una soglia, leggono il campo, producono un output discreto e scrivono il proprio effetto nel campo.

Stato: v0.1.0, nucleo numerico senza encoder né agenti reali. Il modello e le scelte numeriche sono spiegati nei commenti dei moduli.

## Avvio rapido

Requisiti: Python ≥ 3.10 e PyTorch (testato con 2.15.0).

```bash
cd ~/Desktop/CVF-MAT
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install torch numpy             # numpy è facoltativo: evita solo un avviso di torch all'avvio
python -c "import cvf_mat; print(cvf_mat.__version__)"
```

Il pacchetto non va installato: i comandi si lanciano dalla radice del progetto, che importa `cvf_mat/` direttamente. Così ogni worktree esegue il proprio codice.

Su Linux il wheel PyPI di PyTorch include le librerie CUDA (circa 3 GB). Per la sola CPU installa prima torch dall'indice CPU di PyTorch:
`pip install torch --index-url https://download.pytorch.org/whl/cpu`.

## Esempio minimo

```python
import torch
from cvf_mat import ActivationGate, FieldDynamics, LatentField, default_structure, dispatch

structure = default_structure()                         # fogli: task (1), execution (8), error (1)
field = LatentField(structure)                          # state: [parallel=1, channels=10, rows=64, cols=64]
field.inject("task", torch.tensor([[0.3, 0.3], [0.7, 0.6]]), width=0.06)

dynamics = FieldDynamics(structure, decay=0.01)
gate = ActivationGate(structure, threshold=0.5, watched_layers=("task",), peak_window=7, max_activations=4)
task = structure.slice("task")

def agent(patch, site):
    change = torch.zeros_like(patch)
    change[task] = -patch[task]                         # toglie il lavoro che ha letto
    return f"artefatto@({site.row},{site.col})", change

with torch.no_grad():
    for step in range(200):
        dynamics.step(field, time_step=1.0)
        for site, result in dispatch(field, gate, agent, radius=3):
            print(step, result, round(site.energy, 2))
```

Un agente che fallisce può segnalarlo aggiungendo valore al foglio `error` nella sua modifica: il lavoro che resta si allontana da solo da quella zona, senza una logica di retry.

## Struttura

```
CVF-MAT/
├── pyproject.toml
└── cvf_mat/
    ├── structure.py       LayerStructure, FieldStructure: struttura dei fogli e della griglia
    ├── field.py           LatentField: stato del campo, iniezione delle richieste, patch locali
    ├── dynamics.py        FieldDynamics, LayerInteraction: evoluzione nel tempo
    ├── gate.py            ActivationGate: soglia → siti discreti
    └── agents.py          LocalAgent, dispatch: lettura → decodifica → write-back
```

Ogni modulo è commentato sezione per sezione: i commenti spiegano il ruolo di ogni blocco e le scelte numeriche, e sono la documentazione di riferimento del codice. I nomi sono scelti per essere comprensibili anche senza conoscere la matematica; i simboli delle equazioni compaiono solo nei commenti.

## Sviluppo

- Non ci sono test automatici, per scelta: dopo ogni modifica significativa esegui l'esempio minimo e verifica che il campo resti finito e che gli agenti si attivino.
- Nessuna dipendenza oltre a PyTorch e alla libreria standard.
- Nomi nel codice in inglese; commenti, docstring e README in italiano.
