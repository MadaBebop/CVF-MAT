"""
Da una frase a un elenco di numeri che ne riassume il significato.

Frasi che dicono cose simili danno elenchi simili, anche con parole diverse.
Il lavoro lo fa un modello già pronto, che gira su questo computer dentro
Ollama: le frasi non escono da qui.

Per vedere come se la cava, dalla radice del progetto:  python -m experiments.encoder
"""

import torch  # per restituire i numeri come tensore
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .ollama_client import call_ollama  # il collegamento con Ollama

MODEL = "bge-m3"  # capisce più di 100 lingue


# Una riga di numeri per frase: [frasi, numeri]. Ogni riga ha lunghezza 1, quindi
# la somiglianza tra due frasi è la somma dei prodotti: 1 = stesso significato.
def encode(texts: list[str]) -> Tensor:
    return torch.tensor(call_ollama("embed", {"model": MODEL, "input": texts})["embeddings"])


##-- Prova --
# Coppie che dicono la stessa cosa con parole diverse: se l'encoder funziona,
# ogni frase somiglia più alla sua compagna che a tutte le altre.
EXAMPLES = [
    "Disegna la pagina di accesso",
    "Prepara la grafica della schermata di login",
    "Scrivi la funzione che ordina una lista",
    "Programma un algoritmo che mette in ordine gli elementi",
    "Controlla che il pagamento funzioni",
    "Scrivi i test per il modulo dei pagamenti",
]

if __name__ == "__main__":
    vectors = encode(EXAMPLES)
    similarity = vectors @ vectors.T  # ogni frase con ogni altra: [frasi, frasi]
    print(f"{vectors.shape[1]} numeri per frase\n")
    for number, text in enumerate(EXAMPLES):
        row = "  ".join(f"{value:.2f}" for value in similarity[number].tolist())
        others = similarity[number].clone()
        others[number] = -1  # se stessa non conta
        companion = number + 1 if number % 2 == 0 else number - 1
        found = "giusta" if others.argmax() == companion else "SBAGLIATA"
        print(f"{row}   {found:10} {text}")
