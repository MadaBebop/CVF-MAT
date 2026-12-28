"""
Capire dalle parole chi ha bisogno di chi.

Finora ogni lavoro sapeva già quali altri aspettare. Qui c'è solo una frase per lavoro, e
le dipendenze vanno ricavate. Più progetti sono mescolati insieme, più è facile
confondersi. Quattro modi:

    - pianificatore: una sola domanda al modello, con tutti i lavori insieme;
    - ognuno legge tutto: una domanda per lavoro, con l'elenco completo;
    - ognuno legge i vicini: come sopra, ma vede solo i lavori dal significato più simile;
    - solo somiglianza: nessuna domanda, aspetta quelli che gli somigliano molto.

Dalla radice del progetto, con Ollama acceso:  python -m experiments.hidden_links
"""

import json  # le risposte del modello sono in formato JSON
import sys  # per leggere quanti progetti mescolare
from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati
from pathlib import Path  # dove tenere le risposte
from random import Random  # progetti ripetibili

from .chained_jobs import FIRST, LAST, MIDDLE, STEPS, THINGS  # i lavori e le dipendenze vere
from .encoder import encode  # dalla frase ai numeri
from .ollama_client import call_ollama  # il collegamento con Ollama

MODEL = "qwen3.5:9b"
ANSWERS = Path(__file__).with_name("link_answers.jsonl")  # le risposte già date, una per riga
NEIGHBOURS = 8  # quanti lavori legge chi guarda solo i vicini

# Il lavoro come lo descriverebbe chi lo chiede: dice cosa serve, ma non quale lavoro lo produce.
DESCRIPTIONS = {
    "prefisso": "Scegli le lettere con cui cominciano i codici per {thing}",
    "cifre": "Decidi quanto è lungo il numero dentro i codici per {thing}",
    "sfondo": "Scegli il colore di fondo dell'etichetta per {thing}",
    "codice": "Scrivi un codice di esempio per {thing}, con le lettere iniziali e la lunghezza decise",
    "regola": "Scrivi l'espressione regolare che accetta solo i codici per {thing} con quelle iniziali e quella lunghezza",
    "scritta": "Scegli il colore del testo dell'etichetta per {thing}, che si legga bene sul fondo",
    "etichetta": "Componi la riga dell'etichetta per {thing}: il codice di esempio seguito dal colore del testo",
    "successivo": "Calcola il codice che viene subito dopo quello di esempio per {thing}",
    "sbagliato": "Cambia il codice di esempio per {thing} in modo che l'espressione regolare lo rifiuti",
    "stile": "Scrivi lo stile CSS dell'etichetta per {thing}, con il colore del testo e quello di fondo",
    "numero": "Ricava solo il numero dal codice di esempio per {thing}",
}


##-- I lavori mescolati --
@dataclass(frozen=True)
class MixedJob:
    text: str
    project: int
    needs: frozenset[int]  # le dipendenze vere, come posizioni nell'elenco: servono solo a correggere


# Alcuni progetti insieme, su cose diverse, in ordine casuale.
def mixed_jobs(projects: int, seed: int) -> list[MixedJob]:
    random = Random(f"mixed/{projects}/{seed}")
    things = random.sample(THINGS, projects)
    entries = [
        (project, name) for project in range(projects) for name in (*FIRST, *MIDDLE, *random.sample(LAST, 3))
    ]
    random.shuffle(entries)
    return [
        MixedJob(
            DESCRIPTIONS[name].format(thing=things[project]), project,
            frozenset(entries.index((project, needed)) for needed in STEPS[name].depends_on),
        )
        for project, name in entries
    ]


##-- Le domande al modello --
_answers: dict[str, dict] = {}
if ANSWERS.exists():
    _answers.update(json.loads(line) for line in ANSWERS.read_text(encoding="utf-8").splitlines())


# La risposta deve seguire `form`, uno schema JSON: Ollama non lascia uscire altro. Se il
# modello si dilunga e la risposta resta a metà, vale come nessuna risposta: {}.
def ask_for_numbers(request: str, form: dict, longest: int) -> dict:
    question = {
        "model": MODEL,
        "messages": [{"role": "user", "content": request}],
        "format": form,
        "think": False,  # il ragionamento libero spesso non arriva alla risposta: vedi `NEEDS_FORM`
        "stream": False,
        "keep_alive": "30m",
        # `num_ctx` è quanto testo riesce a tenere presente, risposta compresa.
        "options": {"seed": 1, "temperature": 0, "num_predict": longest, "num_ctx": 32768, "presence_penalty": 0},
    }
    key = json.dumps(question, ensure_ascii=False)
    if key not in _answers:
        text = call_ollama("chat", question)["message"]["content"]
        try:
            _answers[key] = json.loads(text)
        except json.JSONDecodeError:
            _answers[key] = {}
        with ANSWERS.open("a", encoding="utf-8") as file:
            file.write(json.dumps([key, _answers[key]], ensure_ascii=False) + "\n")
    return _answers[key]


"""
Un ragionamento breve: prima spiega in poche parole, poi elenca cosa gli serve, infine
cerca chi lo produce. Chiedendo subito i numeri rispondeva quasi sempre "tutti";
lasciandolo ragionare a piacere, spesso esauriva lo spazio senza rispondere.
La spiegazione è tagliata a 300 caratteri.
"""
NEEDS_FORM = {
    "type": "object",
    "properties": {
        "spiegazione": {"type": "string", "maxLength": 300},
        "informazioni_da_ricevere": {"type": "array", "items": {"type": "string"}},
        "lavori_che_le_producono": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["spiegazione", "informazioni_da_ricevere", "lavori_che_le_producono"],
}
EXPLANATION = (
    "Un lavoro ha bisogno di un altro solo se per farlo bisogna prima conoscere il risultato dell'altro. Esempio: per "
    "\"Monta la cornice intorno alla foto per gatti\" serve la foto scelta, quindi ha bisogno di \"Scegli la foto per "
    "gatti\"; ma \"Scegli la foto per gatti\" non ha bisogno di nessuno. I lavori riguardano cose diverse (clienti, "
    "ordini...): contano solo quelli sulla stessa cosa. Chi decide qualcosa da zero non ha bisogno di nessuno."
)
FIRST_EXPLAIN = "spiega in una o due frasi brevi che cosa bisogna già conoscere per farlo e quale lavoro lo decide, poi elenca"


# I lavori indicati nella risposta, senza i numeri inventati.
def who_is_needed(answer: dict, others: list[int]) -> set[int]:
    return set(answer.get("lavori_che_le_producono", ())) & set(others)


def numbered(jobs: list[MixedJob], chosen: list[int]) -> str:
    return "\n".join(f"{number}. {jobs[number].text}" for number in chosen)


##-- I quattro modi --
# Ognuno restituisce, per ogni lavoro, quelli che secondo lui deve aspettare.
def ask_planner(jobs: list[MixedJob]) -> list[set[int]]:
    everyone = list(range(len(jobs)))
    names = [str(number) for number in everyone]
    form = {"type": "object", "properties": {name: NEEDS_FORM for name in names}, "required": names}
    answer = ask_for_numbers(
        f"Questi sono i lavori da fare:\n{numbered(jobs, everyone)}\n\n{EXPLANATION}\nPer ogni lavoro {FIRST_EXPLAIN} le "
        "informazioni che deve ricevere dagli altri, se ce ne sono, e i numeri dei lavori che le producono.", form,
        longest=350 * len(jobs),
    )
    return [who_is_needed(answer.get(name, {}), everyone) - {int(name)} for name in names]


def ask_each(jobs: list[MixedJob], readable: list[list[int]]) -> list[set[int]]:
    guesses = []
    for number, others in enumerate(readable):
        answer = ask_for_numbers(
            f"Il tuo lavoro è il numero {number}: {jobs[number].text}\n\nGli altri lavori:\n{numbered(jobs, others)}\n\n{EXPLANATION}\nPer il tuo "
            f"lavoro {FIRST_EXPLAIN} le informazioni che deve ricevere dagli altri, se ce ne sono, e i numeri dei lavori "
            "che le producono.", NEEDS_FORM, longest=600,
        )
        guesses.append(who_is_needed(answer, others))
    return guesses


def everyone_else(jobs: list[MixedJob]) -> list[list[int]]:
    return [[other for other in range(len(jobs)) if other != number] for number in range(len(jobs))]


# I lavori dal significato più vicino, scritti nell'ordine dell'elenco.
def nearest(jobs: list[MixedJob], how_many: int = NEIGHBOURS) -> list[list[int]]:
    vectors = encode([job.text for job in jobs])
    similarity = (vectors @ vectors.T).fill_diagonal_(-1)  # se stesso non conta
    return [sorted(row.topk(how_many).indices.tolist()) for row in similarity]


# La soglia è quella che funziona meglio su altri progetti, vedi `best_threshold`.
def by_similarity(jobs: list[MixedJob], threshold: float) -> list[set[int]]:
    vectors = encode([job.text for job in jobs])
    similarity = (vectors @ vectors.T).fill_diagonal_(-1)
    return [set((row > threshold).nonzero().flatten().tolist()) for row in similarity]


##-- Correzione --
# Chi viene prima di ogni lavoro, anche indirettamente.
def all_before(needs: list[set[int]]) -> list[set[int]]:
    before = [set(direct) for direct in needs]
    for _ in needs:
        before = [found.union(*(before[other] for other in found)) for found in before]
    return before


# Per ogni progetto: quante attese mancano e quante sono inutili. Un'attesa che c'è già
# indirettamente non manca, e aspettare qualcuno che viene comunque prima non fa danni.
def mistakes(jobs: list[MixedJob], guesses: list[set[int]]) -> list[tuple[int, int]]:
    truly_before = all_before([set(job.needs) for job in jobs])
    guessed_before = all_before(guesses)
    count = {job.project: [0, 0] for job in jobs}
    for number, job in enumerate(jobs):
        count[job.project][0] += len(job.needs - guessed_before[number])
        count[job.project][1] += len(guesses[number] - truly_before[number])
    return [tuple(pair) for pair in count.values()]


# Scelta su progetti diversi da quelli della prova.
def best_threshold(projects: int) -> float:
    practice = [mixed_jobs(projects, seed) for seed in range(100, 104)]
    return min(
        (step / 100 for step in range(50, 100, 2)),
        key=lambda threshold: sum(sum(pair) for jobs in practice for pair in mistakes(jobs, by_similarity(jobs, threshold))),
    )


##-- Prova --
def main(sizes: str = "1,2,4,8", total: str = "24") -> None:
    for projects in map(int, sizes.split(",")):
        mixes = [mixed_jobs(projects, seed) for seed in range(int(total) // projects)]
        threshold = best_threshold(projects)
        ways = {
            "pianificatore": ask_planner,
            "ognuno legge tutto": lambda jobs: ask_each(jobs, everyone_else(jobs)),
            "ognuno legge i vicini": lambda jobs: ask_each(jobs, nearest(jobs)),
            "solo somiglianza": lambda jobs: by_similarity(jobs, threshold),
        }
        close = [nearest(jobs) for jobs in mixes]
        visible = [len(job.needs & set(near)) for jobs, seen in zip(mixes, close) for job, near in zip(jobs, seen)]
        needed = [len(job.needs) for jobs in mixes for job in jobs]
        print(f"\n{projects * 9} lavori insieme. Tra gli {NEIGHBOURS} vicini c'è il {sum(visible) / sum(needed):.0%} di ciò che serve")
        print(f"{'modo':24}{'progetti capiti':>16}{'attese mancanti':>17}{'attese inutili':>16}   (per progetto)")
        for name, way in ways.items():
            found = [pair for jobs in mixes for pair in mistakes(jobs, way(jobs))]
            print(
                f"{name:24}{sum(pair == (0, 0) for pair in found) / len(found):>16.0%}"
                f"{sum(missing for missing, _ in found) / len(found):>17.2f}"
                f"{sum(useless for _, useless in found) / len(found):>16.2f}", flush=True
            )


if __name__ == "__main__":
    main(*sys.argv[1:])
