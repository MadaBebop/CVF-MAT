"""
Lavori che usano davvero il risultato di quelli prima.

Ogni progetto prepara i codici e le etichette di qualcosa: clienti, fatture, ordini.
Prima si decide (il prefisso, quante cifre, lo sfondo), poi si costruisce su quelle
decisioni (un codice, la regola che lo riconosce, il colore della scritta), infine si
mette insieme. La richiesta contiene i risultati ricevuti e il controllo li usa: la
stessa risposta può essere giusta in un progetto e sbagliata in un altro.
"""

import re  # le espressioni regolari
from collections.abc import Callable  # il tipo delle funzioni, usato nelle firme
from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati
from random import Random  # progetti ripetibili

from .jobs import contrast, looks_like  # i controlli sui colori
from .projects import Project, Subtask  # la forma di un progetto

THINGS = ("clienti", "fatture", "ordini", "prodotti", "negozi", "contratti", "fornitori", "appuntamenti")
MISSING = "(non ancora deciso)"  # cosa si legge al posto di un risultato che non c'è


##-- Il progetto --
# Le condizioni iniziali. Le vede solo il lavoro che ne ha bisogno: gli altri
# scoprono cosa si è deciso dal risultato che ricevono.
@dataclass(frozen=True)
class Setting:
    thing: str  # di cosa sono i codici
    prefix_from: str  # la parola da cui viene l'iniziale del prefisso
    fewest_digits: int  # il numero di cifre si sceglie tra questo e i due successivi
    separator: str  # il segno tra prefisso e numero
    hue: str  # la tinta dello sfondo
    dark: bool  # sfondo scuro o chiaro


# Un tipo di lavoro. `values` sono i risultati dei lavori da cui dipende, per nome.
@dataclass(frozen=True)
class Step:
    kind: str  # "design", "code" o "test", come sempre
    title: str  # poche parole, per l'encoder: {thing} diventa "clienti", "fatture"...
    depends_on: tuple[str, ...]
    request: Callable[[Setting, dict[str, str]], str]
    is_right: Callable[[Setting, dict[str, str], str], bool]
    right_answer: Callable[[Setting, dict[str, str]], str]  # una risposta giusta, per provare i controlli


##-- Controlli --
def is_colour(answer: str) -> bool:
    return re.fullmatch(r"#[0-9a-fA-F]{6}", answer) is not None


def right_background(setting: Setting, answer: str) -> bool:
    if not is_colour(answer) or not looks_like(answer, setting.hue):
        return False
    return contrast(answer, "#FFFFFF" if setting.dark else "#000000") >= 7


def right_code(setting: Setting, prefix: str, digits: str, answer: str) -> bool:
    number = answer.removeprefix(prefix + setting.separator)
    # Solo cifre semplici, e non tutte 9: il codice successivo ne avrebbe una in più.
    return number != answer and re.fullmatch(rf"[0-9]{{{digits}}}", number) is not None and set(number) != {"9"}


# Codici giusti e sbagliati costruiti con il prefisso e le cifre decisi prima.
def right_pattern(setting: Setting, prefix: str, digits: str, answer: str) -> bool:
    if len(answer) > 200:  # un'espressione enorme potrebbe non finire mai
        return False
    try:
        pattern = re.compile(answer)
    except re.error:
        return False
    sign, length = setting.separator, int(digits)
    other_sign = "/" if sign != "/" else "-"
    good = [prefix + sign + "0" * length, prefix + sign + "1234567890"[:length], prefix + sign + "9" * length]
    bad = [
        prefix + sign + "1" * (length - 1), prefix + sign + "1" * (length + 1), prefix + "1" * length,
        prefix + other_sign + "1" * length, prefix.lower() + sign + "1" * length, "X" + prefix[1:] + sign + "1" * length,
        prefix + sign + "1" * (length - 1) + "A",
    ]
    return all(pattern.fullmatch(code) for code in good) and not any(pattern.fullmatch(code) for code in bad)


def next_code(setting: Setting, code: str) -> str:
    prefix, number = code.split(setting.separator)
    return f"{prefix}{setting.separator}{int(number) + 1:0{len(number)}}"


def one_change(code: str, answer: str) -> bool:
    return len(code) == len(answer) and sum(old != new for old, new in zip(code, answer)) == 1


# Gli spazi in più e le maiuscole nei colori non contano.
def same_text(expected: str, answer: str) -> bool:
    return " ".join(expected.lower().split()) == " ".join(answer.lower().split())


##-- I lavori --
COLOUR_FORMAT = "Rispondi solo con il codice del colore, nel formato #RRGGBB."

STEPS = {
    # Prima: si decide
    "prefisso": Step(
        "design", "Scegli il prefisso dei codici per {thing}", (),
        lambda s, v: f"I codici per {s.thing} cominciano con un prefisso. Scegline uno da 2 a 4 lettere maiuscole, "
                     f"con la stessa iniziale della parola \"{s.prefix_from}\". Rispondi solo con il prefisso.",
        lambda s, v, a: re.fullmatch(r"[A-Z]{2,4}", a) is not None and a[0] == s.prefix_from[0].upper(),
        lambda s, v: s.prefix_from[:3].upper(),
    ),
    "cifre": Step(
        "design", "Decidi quante cifre hanno i codici per {thing}", (),
        lambda s, v: f"I codici per {s.thing} finiscono con un numero. Scegli quante cifre deve avere, da "
                     f"{s.fewest_digits} a {s.fewest_digits + 2}. Rispondi solo con quante cifre.",
        lambda s, v, a: a in {str(s.fewest_digits + more) for more in range(3)},
        lambda s, v: str(s.fewest_digits + 1),
    ),
    "sfondo": Step(
        "design", "Scegli lo sfondo dell'etichetta per {thing}", (),
        lambda s, v: f"Scegli lo sfondo dell'etichetta per {s.thing}: un {s.hue} molto {'scuro' if s.dark else 'chiaro'}, "
                     f"con un contrasto WCAG di almeno 7 con il {'bianco' if s.dark else 'nero'}. {COLOUR_FORMAT}",
        lambda s, v, a: right_background(s, a),
        lambda s, v: {"blu": ("#1E3A8A", "#BFDBFE"), "verde": ("#14532D", "#BBF7D0"),
                      "viola": ("#4C1D95", "#DDD6FE")}[s.hue][0 if s.dark else 1],
    ),
    # Poi: si costruisce sulle decisioni
    "codice": Step(
        "code", "Scrivi un codice di esempio per {thing}", ("prefisso", "cifre"),
        lambda s, v: f"Un codice per {s.thing} è fatto così: il prefisso {v['prefisso']}, il segno \"{s.separator}\" e un "
                     f"numero lungo {v['cifre']} cifre, non tutte 9. Scrivi un codice di esempio. Rispondi solo con il "
                     "codice.",
        lambda s, v, a: right_code(s, v["prefisso"], v["cifre"], a),
        lambda s, v: v["prefisso"] + s.separator + "1234567890"[:int(v["cifre"])],
    ),
    "regola": Step(
        "code", "Scrivi l'espressione regolare che riconosce i codici per {thing}", ("prefisso", "cifre"),
        lambda s, v: f"Scrivi un'espressione regolare per Python che riconosce i codici per {s.thing}: il prefisso "
                     f"{v['prefisso']}, il segno \"{s.separator}\" e un numero lungo {v['cifre']} cifre, né di più "
                     "né di meno. Rispondi solo con l'espressione, senza virgolette e senza codice intorno.",
        lambda s, v, a: right_pattern(s, v["prefisso"], v["cifre"], a),
        lambda s, v: f"{v['prefisso']}{s.separator}[0-9]{{{v['cifre']}}}",
    ),
    "scritta": Step(
        "design", "Scegli il colore della scritta sull'etichetta per {thing}", ("sfondo",),
        lambda s, v: f"L'etichetta per {s.thing} ha lo sfondo {v['sfondo']}. Scegli il colore della scritta: deve avere un "
                     f"contrasto WCAG di almeno 4.5 con lo sfondo. {COLOUR_FORMAT}",
        lambda s, v, a: is_colour(a) and contrast(a, v["sfondo"]) >= 4.5,
        lambda s, v: max(("#FFFFFF", "#000000"), key=lambda colour: contrast(colour, v["sfondo"])),
    ),
    # Infine: si mette insieme
    "etichetta": Step(
        "code", "Componi il testo dell'etichetta per {thing}", ("codice", "scritta"),
        lambda s, v: f"Componi l'etichetta per {s.thing} su una riga: il codice, la parola \"in\" e il colore della "
                     f"scritta, separati da uno spazio. Codice: {v['codice']}. Colore della scritta: {v['scritta']}. "
                     "Rispondi solo con la riga.",
        lambda s, v, a: same_text(f"{v['codice']} in {v['scritta']}", a),
        lambda s, v: f"{v['codice']} in {v['scritta']}",
    ),
    "successivo": Step(
        "code", "Calcola il codice successivo per {thing}", ("codice",),
        lambda s, v: f"I codici per {s.thing} sono in ordine: ognuno ha il numero del precedente più 1, con le stesse cifre "
                     f"in tutto. L'ultimo codice usato è {v['codice']}. Scrivi il successivo. Rispondi solo con il codice.",
        lambda s, v, a: a == next_code(s, v["codice"]),
        lambda s, v: next_code(s, v["codice"]),
    ),
    "sbagliato": Step(
        "test", "Trova un codice sbagliato che la regola per {thing} rifiuta", ("codice", "regola"),
        lambda s, v: f"Questa espressione regolare riconosce i codici per {s.thing}: {v['regola']}\nAccetta per esempio "
                     f"{v['codice']}. Riscrivi quel codice mettendo una lettera al posto dell'ultima cifra, così verrà "
                     "rifiutato. Rispondi solo con il codice cambiato.",
        lambda s, v, a: one_change(v["codice"], a) and re.fullmatch(v["regola"], a) is None,
        lambda s, v: v["codice"][:-1] + "X",
    ),
    "stile": Step(
        "code", "Scrivi lo stile CSS dell'etichetta per {thing}", ("sfondo", "scritta"),
        lambda s, v: f"Scrivi lo stile CSS dell'etichetta per {s.thing}, nella forma \"color: SCRITTA; background: "
                     f"SFONDO;\". Sfondo: {v['sfondo']}. Scritta: {v['scritta']}. Rispondi solo con lo stile.",
        lambda s, v, a: same_text(f"color: {v['scritta']}; background: {v['sfondo']};", a),
        lambda s, v: f"color: {v['scritta']}; background: {v['sfondo']};",
    ),
    "numero": Step(
        "test", "Ricava il numero da un codice per {thing}", ("codice",),
        lambda s, v: f"Dal codice {v['codice']}, usato per {s.thing}, ricava solo il numero, con tutte le sue cifre. "
                     "Rispondi solo con il numero.",
        lambda s, v, a: a == v["codice"].split(s.separator)[1],
        lambda s, v: v["codice"].split(s.separator)[1],
    ),
}
FIRST = ("prefisso", "cifre", "sfondo")
MIDDLE = ("codice", "regola", "scritta")
LAST = ("etichetta", "successivo", "sbagliato", "stile", "numero")  # ogni progetto ne ha tre
TITLES = {"titles": tuple(step.title.format(thing=thing) for thing in THINGS for step in STEPS.values())}


# Un progetto casuale: condizioni iniziali, e tre dei cinque lavori finali.
def chained_project(seed: int) -> tuple[Setting, Project]:
    random = Random(f"chained/{seed}")
    thing = random.choice(THINGS)
    setting = Setting(
        thing=thing, prefix_from=thing, fewest_digits=random.randint(3, 5),
        separator=random.choice("-/_"), hue=random.choice(("blu", "verde", "viola")), dark=random.random() < 0.5,
    )
    names = (*FIRST, *MIDDLE, *random.sample(LAST, 3))
    subtasks = (
        Subtask(name, STEPS[name].kind, STEPS[name].depends_on, STEPS[name].title.format(thing=setting.thing))
        for name in names
    )
    return setting, Project(tuple(subtasks))
