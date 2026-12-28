"""
Il collegamento con Ollama, il programma che fa girare i modelli su questo
computer. Lo usano sia l'encoder sia gli agenti: niente esce da qui.
"""

import json  # il formato con cui si parla con Ollama
from urllib.error import HTTPError, URLError  # cosa può andare storto
from urllib.request import ProxyHandler, Request, build_opener  # per inviare la richiesta

# Dove risponde Ollama su questo computer. Non "localhost": Windows lo cerca prima a un
# altro indirizzo, e ogni richiesta perderebbe circa 2 secondi.
ADDRESS = "http://127.0.0.1:11434/api/"

# Senza proxy: la richiesta deve restare su questo computer.
_opener = build_opener(ProxyHandler({}))


# Invia una richiesta e restituisce la risposta. `service` è il servizio di Ollama
# da usare: "embed" per i numeri di una frase, "chat" per far rispondere un modello.
def call_ollama(service: str, question: dict) -> dict:
    data = json.dumps(question).encode()
    request = Request(ADDRESS + service, data=data, headers={"Content-Type": "application/json"})
    try:
        with _opener.open(request, timeout=1800) as response:  # lenta quando carica il modello o quando ragiona a lungo
            return json.load(response)
    except HTTPError as problem:  # Ollama ha risposto, ma con un errore
        details = problem.read().decode(errors="replace")
        raise RuntimeError(f"Ollama refused the request, try `ollama pull {question['model']}`: {details}") from problem
    except URLError as problem:  # nessuno ha risposto
        raise RuntimeError(f"Ollama is not running at {ADDRESS}") from problem
