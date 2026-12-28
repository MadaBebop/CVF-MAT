"""
Piccoli lavori veri per gli agenti, ognuno con un controllo automatico.

Sono dei tre tipi già usati finora:
    design  scegliere un colore che si legga bene
    code    scrivere un'espressione regolare, cioè una regola che riconosce un testo
    test    trovare un valore che fa sbagliare un programma difettoso
Il controllo non giudica a occhio e non esegue mai codice scritto dal modello: fa
un conto sul colore, prova l'espressione su esempi, prova il valore su un difetto
che abbiamo scritto noi.

Per ogni lavoro c'è una risposta giusta scritta a mano: è ciò che lascia in
eredità chi lo ha finito, e serve a verificare che i controlli funzionino.
"""

import colorsys  # per sapere di che colore è un codice come #15803D
import re  # le espressioni regolari
import warnings  # per zittire un avviso
from collections.abc import Callable  # il tipo delle funzioni, usato nelle firme
from dataclasses import dataclass  # crea da sola il costruttore dagli attributi elencati

# Python avvisa quando un'espressione è ambigua: qui le scrive il modello, e ci basta il controllo.
warnings.filterwarnings("ignore", category=FutureWarning, module=__name__)


@dataclass(frozen=True)
class Job:
    kind: str  # "design", "code" o "test"
    area: str  # l'argomento
    request: str  # cosa si chiede all'agente
    right_answer: str  # una risposta giusta, tra le tante possibili
    is_right: Callable[[str], bool]  # il controllo


##-- Colori --
# Quanta luce emette un colore, da 0 (nero) a 1 (bianco), come la percepisce l'occhio.
# È la formula delle linee guida WCAG sull'accessibilità dei siti.
def brightness(colour: str) -> float:
    def linear(value: int) -> float:
        share = value / 255
        return share / 12.92 if share <= 0.04045 else ((share + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(int(colour[start:start + 2], 16)) for start in (1, 3, 5))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


# Quanto si distinguono due colori: da 1 (uguali) a 21 (nero su bianco).
def contrast(one: str, other: str) -> float:
    darker, lighter = sorted((brightness(one), brightness(other)))
    return (lighter + 0.05) / (darker + 0.05)


# Ogni colore occupa un arco sulla ruota dei colori, in gradi.
HUES = {"rosso": (345, 15), "arancione": (15, 45), "verde": (80, 165), "turchese": (165, 200),
        "blu": (190, 255), "viola": (245, 300)}


def looks_like(colour: str, name: str) -> bool:
    hue, lightness, saturation = colorsys.rgb_to_hls(*(int(colour[start:start + 2], 16) / 255 for start in (1, 3, 5)))
    if name == "grigio":
        return saturation < 0.15 and 0.1 < lightness < 0.9  # né nero né bianco
    start, end = HUES[name]
    degrees = hue * 360
    inside = start <= degrees <= end if start < end else degrees >= start or degrees <= end
    return inside and saturation >= 0.3


# Il lavoro: scegliere un colore che si legga bene insieme a uno già deciso.
def colour_job(area: str, what: str, name: str, other: str, least: float, right_answer: str) -> Job:
    def is_right(answer: str) -> bool:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", answer):
            return False
        return looks_like(answer, name) and contrast(answer, other) >= least

    request = (
        f"{what} Il colore deve essere {name} e avere un contrasto WCAG di almeno {least} con {other}. "
        "Rispondi solo con il codice del colore, nel formato #RRGGBB."
    )
    return Job("design", area, request, right_answer, is_right)


##-- Espressioni regolari --
# Il lavoro: riconoscere tutti i testi in `good` e nessuno di quelli in `bad`.
# L'agente vede la regola a parole e due soli esempi: gli altri servono al controllo.
def pattern_job(area: str, rule: str, good: tuple[str, ...], bad: tuple[str, ...], right_answer: str) -> Job:
    def is_right(answer: str) -> bool:
        if len(answer) > 200:  # un'espressione enorme potrebbe non finire mai
            return False
        try:
            pattern = re.compile(answer)
        except re.error:
            return False
        return all(pattern.fullmatch(text) for text in good) and not any(pattern.fullmatch(text) for text in bad)

    request = (
        f"Scrivi un'espressione regolare per Python che riconosce {rule} "
        f"Per esempio accetta \"{good[0]}\" e rifiuta \"{bad[0]}\". Deve valere per tutto il testo, dall'inizio alla "
        "fine. Rispondi solo con l'espressione, senza virgolette e senza codice intorno."
    )
    return Job("code", area, request, right_answer, is_right)


##-- Programmi difettosi --
# Il lavoro: trovare un valore per cui il programma mostrato sbaglia. `faulty` e
# `correct` li abbiamo scritti noi: l'agente dà solo il valore.
def fault_job(
    area: str, rule: str, code: str, value: str, read: Callable, faulty: Callable, correct: Callable, right_answer: str
) -> Job:
    def is_right(answer: str) -> bool:
        try:
            given = read(answer)
        except ValueError:  # non è un valore ammesso
            return False
        try:
            return faulty(given) != correct(given)
        except IndexError:  # il programma difettoso si blocca: è un errore trovato
            return True

    request = (
        f"Questa funzione Python ha un difetto. Dovrebbe seguire questa regola: {rule}\n\n{code}\n\n"
        f"Trova {value} per cui il risultato è sbagliato. Rispondi solo con il valore."
    )
    return Job("test", area, request, right_answer, is_right)


# Legge un numero intero compreso tra due limiti.
def whole_number(least: int, most: int) -> Callable[[str], int]:
    def read(answer: str) -> int:
        number = int(answer)
        if not least <= number <= most:
            raise ValueError("number out of range")
        return number

    return read


def full_name(answer: str) -> str:
    if not re.fullmatch(r"[^\W\d_]+( [^\W\d_]+)+", answer):  # almeno due parole di sole lettere
        raise ValueError("not a full name")
    return answer


def digits(answer: str) -> str:
    if not re.fullmatch(r"\d{4,16}", answer):
        raise ValueError("not a customer code")
    return answer


##-- I lavori --
JOBS = (
    # Acquisti
    colour_job("acquisti", "Scegli il colore del totale sulla fattura, che ha lo sfondo bianco (#FFFFFF).",
               "arancione", "#FFFFFF", 4.5, "#B45309"),
    colour_job("acquisti", "Scegli lo sfondo del pulsante Compra, che ha la scritta bianca (#FFFFFF).",
               "verde", "#FFFFFF", 4.5, "#15803D"),
    pattern_job("acquisti", "un numero di fattura: \"FT-\", un anno dal 2020 al 2029, una barra e un numero da 1 a 4 "
                "cifre che non comincia per zero.",
                ("FT-2026/45", "FT-2020/1", "FT-2029/9999", "FT-2023/100"),
                ("FT-2026/045", "FT-2019/45", "FT-2030/45", "FT-2026/12345", "2026/45", "FT-2026/0", "FT-2026/"),
                r"FT-202\d/[1-9]\d{0,3}"),
    pattern_job("acquisti", "un prezzo scritto all'italiana: il punto separa le migliaia ed è obbligatorio, la virgola "
                "è seguita da due cifre.",
                ("1.234,50", "0,99", "15,00", "999,10", "1.234.567,00"),
                ("1234,50", "1.23,50", "15", "15,5", "1,234.50", ",50", "012,00"),
                r"(0|[1-9]\d{0,2}(\.\d{3})*),\d{2}"),
    fault_job("acquisti", "da 100 euro in su, 100 compreso, si toglie il 10%.",
              "def prezzo(totale):\n    if totale > 100:\n        return totale * 0.9\n    return totale",
              "un totale intero tra 1 e 1000", whole_number(1, 1000),
              lambda total: total * 0.9 if total > 100 else total,
              lambda total: total * 0.9 if total >= 100 else total, "100"),
    fault_job("acquisti", "ogni 3 articoli uguali, uno è gratis: con 3 se ne pagano 2, con 6 se ne pagano 4.",
              "def da_pagare(articoli):\n    if articoli >= 3:\n        return articoli - 1\n    return articoli",
              "un numero di articoli tra 1 e 50", whole_number(1, 50),
              lambda count: count - 1 if count >= 3 else count, lambda count: count - count // 3, "6"),
    # Appuntamenti
    colour_job("appuntamenti", "Scegli il colore degli appuntamenti di lavoro sul calendario, che ha lo sfondo giallo "
               "chiaro (#FEF9C3).", "viola", "#FEF9C3", 7, "#4C1D95"),
    colour_job("appuntamenti", "Scegli lo sfondo degli appuntamenti annullati, che hanno la scritta bianca (#FFFFFF).",
               "rosso", "#FFFFFF", 7, "#991B1B"),
    pattern_job("appuntamenti", "un orario di 24 ore, sempre con due cifre per l'ora e due per i minuti.",
                ("09:30", "00:00", "23:59", "19:05"), ("24:00", "9:30", "12:60", "12.30", "29:10", "12:5"),
                r"([01]\d|2[0-3]):[0-5]\d"),
    pattern_job("appuntamenti", "un giorno nel formato GG/MM: giorno da 01 a 31 e mese da 01 a 12, sempre con due cifre.",
                ("05/11", "31/12", "01/01", "20/10", "30/09"), ("5/11", "32/12", "00/10", "15/13", "15/00", "15-10"),
                r"(0[1-9]|[12]\d|3[01])/(0[1-9]|1[0-2])"),
    fault_job("appuntamenti", "un anno è bisestile se è divisibile per 4, ma non se è divisibile per 100, a meno che sia "
              "divisibile per 400.", "def bisestile(anno):\n    return anno % 4 == 0",
              "un anno tra 1800 e 2200", whole_number(1800, 2200), lambda year: year % 4 == 0,
              lambda year: year % 4 == 0 and (year % 100 != 0 or year % 400 == 0), "1900"),
    fault_job("appuntamenti", "un appuntamento dura 2 ore; la funzione riceve l'ora di inizio e restituisce quella di "
              "fine, sempre tra 0 e 23.", "def ora_di_fine(inizio):\n    return inizio + 2",
              "un'ora di inizio tra 0 e 23", whole_number(0, 23), lambda hour: hour + 2, lambda hour: (hour + 2) % 24,
              "23"),
    # Dati dei clienti
    colour_job("dati dei clienti", "Scegli il colore delle note nella scheda del cliente, che ha lo sfondo bianco "
               "(#FFFFFF).", "grigio", "#FFFFFF", 7, "#4D4D4D"),
    colour_job("dati dei clienti", "Scegli il colore dei nomi nell'elenco dei clienti, che ha lo sfondo nero "
               "(#000000).", "blu", "#000000", 7, "#60A5FA"),
    pattern_job("dati dei clienti", "un codice cliente: due o tre lettere maiuscole, un trattino, da 3 a 5 cifre e, se "
                "c'è, una lettera minuscola alla fine.",
                ("AB-123", "ABC-12345", "XY-1234k", "QWE-999z"),
                ("A-123", "ABCD-123", "AB-12", "AB-123456", "ab-123", "AB123", "AB-123K", "AB-123kk"),
                r"[A-Z]{2,3}-\d{3,5}[a-z]?"),
    pattern_job("dati dei clienti", "un indirizzo email semplice: prima della @ lettere minuscole e cifre, con punti "
                "singoli solo tra un carattere e l'altro; dopo la @ lettere minuscole e cifre, poi .it oppure .com.",
                ("anna.rossi@posta.it", "luca@azienda.com", "a1.b2.c3@x9.it"),
                (".anna@posta.it", "anna.@posta.it", "anna..rossi@posta.it", "anna@posta.org", "Anna@posta.it",
                 "anna@.it", "annaposta.it"),
                r"[a-z0-9]+(\.[a-z0-9]+)*@[a-z0-9]+\.(it|com)"),
    fault_job("dati dei clienti", "restituisce le iniziali di tutte le parole del nome.",
              "def iniziali(nome):\n    parole = nome.split(\" \")\n    return parole[0][0] + parole[1][0]",
              "un nome completo, di sole lettere e spazi,", full_name,
              lambda name: name.split(" ")[0][0] + name.split(" ")[1][0],
              lambda name: "".join(word[0] for word in name.split(" ")), "Anna Maria Rossi"),
    fault_job("dati dei clienti", "mostra le ultime 4 cifre di un codice e mette un asterisco al posto di ognuna delle "
              "altre.", "def nascondi(codice):\n    return \"****\" + codice[-4:]",
              "un codice di sole cifre, lungo da 4 a 16,", digits, lambda code: "****" + code[-4:],
              lambda code: "*" * (len(code) - 4) + code[-4:], "123456"),
    # Telefono e avvisi
    colour_job("telefono e avvisi", "Scegli lo sfondo degli avvisi sul telefono, che hanno la scritta bianca "
               "(#FFFFFF).", "turchese", "#FFFFFF", 4.5, "#0F766E"),
    colour_job("telefono e avvisi", "Scegli il colore degli avvisi urgenti sul telefono, che di notte ha lo sfondo "
               "quasi nero (#121212).", "rosso", "#121212", 4.5, "#F87171"),
    pattern_job("telefono e avvisi", "un numero di cellulare: 10 cifre senza spazi di cui la prima è 3, precedute, se "
                "c'è, da \"+39 \" con lo spazio.",
                ("3331234567", "+39 3331234567", "3200000000"),
                ("0331234567", "333123456", "33312345678", "+393331234567", "+39 0331234567", "39 3331234567"),
                r"(\+39 )?3\d{9}"),
    pattern_job("telefono e avvisi", "la versione di un'applicazione: tre numeri separati da punti, senza zeri iniziali, "
                "seguiti, se c'è, da \"-beta\".",
                ("2.10.3", "0.0.1", "10.0.0-beta", "1.2.3"),
                ("2.010.3", "2.10", "2.10.3.4", "2.10.3-alfa", "2.10.3beta", "v2.10.3", "01.2.3"),
                r"(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}(-beta)?"),
    fault_job("telefono e avvisi", "un messaggio contiene fino a 160 caratteri; la funzione dice quanti messaggi servono "
              "per un testo.", "def messaggi(caratteri):\n    return caratteri // 160 + 1",
              "un numero di caratteri tra 1 e 1000", whole_number(1, 1000), lambda length: length // 160 + 1,
              lambda length: (length + 159) // 160, "160"),
    fault_job("telefono e avvisi", "gli avvisi tacciono dalle 22 comprese alle 7 escluse.",
              "def silenzio(ora):\n    return ora >= 22 and ora < 7",
              "un'ora tra 0 e 23", whole_number(0, 23), lambda hour: hour >= 22 and hour < 7,
              lambda hour: hour >= 22 or hour < 7, "23"),
)
