"""
Leggere l'esperienza di un altro lavoro aiuta davvero?

Finora l'aiuto lo decidevamo noi (vedi closeness.py). Qui lo si misura: un modello
linguistico fa gli stessi lavori da solo, oppure dopo aver letto ciò che ha lasciato
chi ha finito un lavoro dello stesso tipo, dello stesso argomento, o che non c'entra
niente. L'ultimo caso è il controllo: se aiuta anche quello, non conta il contenuto.

Chi finisce può lasciare due cose:
    results   il lavoro finito così com'è, richiesta e risultato
    advice    un consiglio di una frase, scritto dal modello stesso
In entrambi i casi c'è una controprova, l'esperienza dello stesso identico lavoro:
se non aiutasse nemmeno quella, il modello ignorerebbe ciò che legge.

Dalla radice del progetto, con Ollama acceso:
    python -m experiments.experience results
    python -m experiments.experience advice
In coda si possono aggiungere le ripetizioni e un altro modello: advice 12 qwen3.5:9b
"""

import sys  # per leggere cosa provare e quante ripetizioni fare
from random import Random  # scelte ripetibili
from statistics import mean, stdev  # media e variabilità

from . import language_agent  # per cambiare modello
from .jobs import JOBS, Job  # i lavori, con i loro controlli
from .language_agent import do_job, leave_advice, leave_result, write_advice  # l'agente vero

KINDS = ("design", "code", "test")

# Il miglior consiglio che sappiamo dare per ogni tipo di lavoro. Serve da confronto: se
# aiuta questo e non quello del modello, il problema è chi scrive, non l'idea.
HANDWRITTEN = {
    "design": "il contrasto dipende da quanto un colore è chiaro o scuro, non dalla tinta. Accanto al bianco o a un "
              "colore chiaro scegli una versione molto scura della tinta richiesta; accanto al nero, una molto chiara.",
    "code": "traduci la regola un pezzo alla volta, nell'ordine in cui è scritta. Se le cifre vanno da un minimo a un "
            "massimo usa {minimo,massimo}, se un pezzo può mancare mettilo tra parentesi seguito da ?, e se un numero "
            "ha un limite elenca i casi separati da |.",
    "test": "prova i valori sul confine esatto della regola e i casi rari che la funzione non considera. Per ognuno "
            "calcola il risultato della funzione e quello giusto secondo la regola, e scegli un valore in cui sono "
            "diversi.",
}


##-- Chi può leggere cosa --
def same_kind(finished: Job, waiting: Job) -> bool:
    return finished.kind == waiting.kind and finished.area != waiting.area


def same_area(finished: Job, waiting: Job) -> bool:
    return finished.kind != waiting.kind and finished.area == waiting.area


def unrelated(finished: Job, waiting: Job) -> bool:
    return finished.kind != waiting.kind and finished.area != waiting.area


# Un lavoro finito a caso tra quelli adatti. Si scartano quelli la cui risposta
# andrebbe bene anche qui: basterebbe copiarla, e non sarebbe esperienza.
def choose(suitable, job: Job, random: Random) -> Job:
    return random.choice([other for other in JOBS if suitable(other, job) and not job.is_right(other.right_answer)])


# Per ogni caso, cosa si legge prima di fare il lavoro.
RESULTS = {
    "nessuna esperienza": lambda job, random: "",
    "stesso tipo": lambda job, random: leave_result(choose(same_kind, job, random)),
    "stesso argomento": lambda job, random: leave_result(choose(same_area, job, random)),
    "non c'entra": lambda job, random: leave_result(choose(unrelated, job, random)),
    "lo stesso, risolto": lambda job, random: leave_result(job),
}
ADVICE = {
    "nessun consiglio": lambda job, random: "",
    "stesso tipo": lambda job, random: leave_advice(write_advice(choose(same_kind, job, random))),
    "stesso argomento": lambda job, random: leave_advice(write_advice(choose(same_area, job, random))),
    "non c'entra": lambda job, random: leave_advice(write_advice(choose(unrelated, job, random))),
    "sullo stesso lavoro": lambda job, random: leave_advice(write_advice(job)),
    "a mano": lambda job, random: leave_advice(HANDWRITTEN[job.kind]),
    "a mano, altro tipo": lambda job, random: leave_advice(
        HANDWRITTEN[random.choice([kind for kind in KINDS if kind != job.kind])]
    ),
}


##-- Prova --
def main(what: str = "advice", repeats: str = "12", model: str = language_agent.MODEL) -> None:
    language_agent.MODEL = model
    cases = {"results": RESULTS, "advice": ADVICE}[what]
    right = {case: [] for case in cases}  # per ogni caso, quante volte ogni lavoro è riuscito: tra 0 e 1
    for job in JOBS:
        for case, prepare in cases.items():
            results = []
            for number in range(int(repeats)):
                reading = prepare(job, Random(f"{case}/{job.request}/{number}"))
                results.append(job.is_right(do_job(job.request, reading, seed=number)))
            right[case].append(mean(results))
        print(f"{job.kind:7}{job.area:19}" + "".join(f"{right[case][-1]:6.0%}" for case in cases), flush=True)

    print(f"\n{'':20}{'riusciti':>9}{'rispetto al primo':>21}   " + "".join(f"{kind:>7}" for kind in KINDS))
    alone = next(iter(right.values()))
    for case, shares in right.items():
        # Ogni lavoro si confronta con se stesso; il margine viene da quanto i lavori sono diversi tra loro.
        gaps = [mine - other for mine, other in zip(shares, alone)]
        margin = 1.96 * stdev(gaps) / len(gaps) ** 0.5
        by_kind = [mean(share for share, job in zip(shares, JOBS) if job.kind == kind) for kind in KINDS]
        print(f"{case:20}{mean(shares):9.1%}{mean(gaps):+12.1%} ± {margin:5.1%}   " + "".join(f"{share:7.0%}" for share in by_kind))


if __name__ == "__main__":
    main(*sys.argv[1:])
