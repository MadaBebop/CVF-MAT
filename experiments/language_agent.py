"""
Un agente vero: un piccolo modello linguistico, che gira su questo computer
dentro Ollama, riceve un lavoro a parole e dà la sua risposta. Quando ha finito
può lasciare ai colleghi il risultato, oppure un consiglio.
"""

from functools import cache  # ricorda i consigli già scritti, invece di riscriverli

from .jobs import Job  # i lavori da fare
from .ollama_client import call_ollama  # il collegamento con Ollama

MODEL = "qwen3.5:4b"  # piccolo apposta: se non sbagliasse mai, non si vedrebbe se l'esperienza aiuta

INSTRUCTIONS = "Fai piccoli lavori con precisione. Rispondi solo con il risultato richiesto, senza spiegazioni."


# Una domanda al modello. Con lo stesso `seed` e le stesse parole la risposta è la stessa.
def ask_model(instructions: str, request: str, seed: int) -> str:
    answer = call_ollama("chat", {
        "model": MODEL,
        "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": request}],
        "think": False,  # risponde subito, senza ragionare prima: è molto più veloce
        "stream": False,  # la risposta arriva tutta insieme
        "keep_alive": "30m",  # tiene il modello in memoria anche tra una prova e l'altra: ricaricarlo è lento
        "options": {
            "seed": seed,
            "temperature": 0.3,  # quanto va a caso: di suo è 1, troppo per lavori con una risposta precisa
            "num_predict": 200,  # al massimo 200 pezzi di parola: le risposte sono brevi
            "presence_penalty": 0,  # di suo il modello evita di ripetersi, ma un'espressione regolare si ripete
        },
    })
    # Le risposte sono di una riga: quello che a volte il modello aggiunge dopo, e le
    # virgolette o gli apici intorno, non ne fanno parte.
    around = "`\"' \n"
    return answer["message"]["content"].strip(around).split("\n")[0].strip(around)


# Fa un lavoro e restituisce la risposta. `reading` è ciò che legge prima di cominciare.
def do_job(request: str, reading: str = "", seed: int = 0) -> str:
    return ask_model(INSTRUCTIONS, f"{reading}Il tuo lavoro: {request}", seed)


##-- Cosa si lascia ai colleghi --
# Il lavoro finito così com'è: richiesta e risultato.
def leave_result(finished: Job) -> str:
    return (
        f"Un collega ha già finito questo lavoro, e il risultato è stato approvato.\n"
        f"Lavoro: {finished.request}\nRisultato: {finished.right_answer}\n\n"
    )


def leave_advice(advice: str) -> str:
    return f"Consiglio di un collega che ha appena finito un altro lavoro: {advice}\n\n"


# Il modello ripensa a un lavoro finito e scrive cosa ha imparato. Vede i suoi
# tentativi sbagliati, se ce ne sono stati, e il risultato approvato.
@cache
def write_advice(finished: Job, tries: int = 5) -> str:
    attempts = [do_job(finished.request, seed=1000 + number) for number in range(tries)]
    wrong = list(dict.fromkeys(answer for answer in attempts if not finished.is_right(answer)))  # senza doppioni
    history = f"Tentativi sbagliati: {'; '.join(wrong)}\n" if wrong else ""
    return ask_model(
        "Aiuti i colleghi a lavorare meglio. Scrivi una sola frase, chiara e concreta.",
        f"Hai finito questo lavoro.\nLavoro: {finished.request}\n{history}Risultato approvato: "
        f"{finished.right_answer}\n\nScrivi in una frase cosa hai imparato, come consiglio per un collega che dovrà "
        "fare un altro lavoro simile ma non uguale. Spiega come ragionare, non ripetere il risultato.",
        seed=0,
    )
