"""
Le frasi dei sotto-compiti, e come il campo le usa.

Ogni frase è scritta a mano e di ognuna conosciamo il tipo di lavoro. L'encoder
non lo riceve: lo deve capire dal testo, e così possiamo contare gli errori.
"""

from pathlib import Path  # dove tenere i numeri già calcolati

import torch  # operazioni di base sui tensori
from torch import Tensor  # il tipo delle griglie di numeri, usato nelle firme

from .placement import MeaningMap  # da una frase a un punto sulla griglia

VECTORS = Path(__file__).with_name("text_vectors.pt")  # così Ollama serve solo la prima volta

##-- Le frasi, per tipo di lavoro --
TEXTS = {
    "design": (
        "Scegli i colori e i caratteri del sito",
        "Fai uno schizzo della pagina iniziale",
        "Crea l'icona dell'applicazione",
        "Decidi come disporre i pulsanti nel carrello",
        "Prepara un bozzetto del profilo utente",
        "Progetta l'aspetto del menu per il telefono",
        "Disegna il calendario degli appuntamenti",
        "Crea le illustrazioni della guida",
        "Studia come mostrare gli avvisi all'utente",
        "Impagina la fattura da stampare",
        "Proponi un nuovo logo",
        "Definisci lo stile dei grafici nel riepilogo mensile",
        "Disegna la mappa dei negozi",
        "Rendi più leggibile la scheda del prodotto",
    ),
    "code": (
        "Collega il sito al database dei clienti",
        "Aggiungi il salvataggio automatico delle bozze",
        "Realizza la funzione che calcola lo sconto",
        "Implementa l'esportazione in PDF",
        "Correggi l'errore che blocca il carrello",
        "Sviluppa il servizio che sincronizza gli appuntamenti",
        "Scrivi lo script che importa i contatti",
        "Rendi più veloce il caricamento delle immagini",
        "Crea l'interfaccia di programmazione per i fornitori",
        "Automatizza il calcolo delle tasse in fattura",
        "Programma le notifiche sul telefono",
        "Sposta l'archivio sul nuovo server",
        "Aggiungi il supporto a più lingue",
        "Scrivi la procedura che cancella i dati vecchi",
    ),
    "test": (
        "Verifica che lo sconto sia calcolato bene",
        "Prova il sito con molti utenti insieme",
        "Assicurati che la fattura riporti i totali corretti",
        "Cerca errori nel salvataggio delle bozze",
        "Controlla che il menu si apra su ogni telefono",
        "Simula un ordine dall'inizio alla fine",
        "Verifica che i dati importati siano completi",
        "Collauda la sincronizzazione del calendario",
        "Controlla che nessuno veda i dati degli altri",
        "Misura quanto tempo impiega la pagina ad aprirsi",
        "Prova cosa succede se manca la connessione",
        "Scrivi i casi di prova per l'esportazione",
        "Controlla che le notifiche arrivino una volta sola",
        "Verifica le traduzioni in tutte le lingue",
    ),
}

# Di cosa parla ogni frase, deciso a mano. L'encoder non lo riceve: serve solo a
# stabilire quando l'esperienza di un lavoro è utile a un altro (vedi field_system.py).
AREAS = {
    "acquisti": (
        "Decidi come disporre i pulsanti nel carrello",
        "Impagina la fattura da stampare",
        "Disegna la mappa dei negozi",
        "Rendi più leggibile la scheda del prodotto",
        "Realizza la funzione che calcola lo sconto",
        "Correggi l'errore che blocca il carrello",
        "Crea l'interfaccia di programmazione per i fornitori",
        "Automatizza il calcolo delle tasse in fattura",
        "Verifica che lo sconto sia calcolato bene",
        "Assicurati che la fattura riporti i totali corretti",
        "Simula un ordine dall'inizio alla fine",
    ),
    "telefono e avvisi": (
        "Progetta l'aspetto del menu per il telefono",
        "Studia come mostrare gli avvisi all'utente",
        "Programma le notifiche sul telefono",
        "Controlla che il menu si apra su ogni telefono",
        "Controlla che le notifiche arrivino una volta sola",
    ),
    "appuntamenti": (
        "Disegna il calendario degli appuntamenti",
        "Sviluppa il servizio che sincronizza gli appuntamenti",
        "Collauda la sincronizzazione del calendario",
    ),
    "dati dei clienti": (
        "Prepara un bozzetto del profilo utente",
        "Collega il sito al database dei clienti",
        "Scrivi lo script che importa i contatti",
        "Sposta l'archivio sul nuovo server",
        "Scrivi la procedura che cancella i dati vecchi",
        "Verifica che i dati importati siano completi",
        "Controlla che nessuno veda i dati degli altri",
    ),
    "documenti e lingue": (
        "Crea le illustrazioni della guida",
        "Definisci lo stile dei grafici nel riepilogo mensile",
        "Aggiungi il salvataggio automatico delle bozze",
        "Implementa l'esportazione in PDF",
        "Aggiungi il supporto a più lingue",
        "Cerca errori nel salvataggio delle bozze",
        "Scrivi i casi di prova per l'esportazione",
        "Verifica le traduzioni in tutte le lingue",
    ),
    "pagine del sito": (
        "Scegli i colori e i caratteri del sito",
        "Fai uno schizzo della pagina iniziale",
        "Crea l'icona dell'applicazione",
        "Proponi un nuovo logo",
        "Rendi più veloce il caricamento delle immagini",
        "Prova il sito con molti utenti insieme",
        "Misura quanto tempo impiega la pagina ad aprirsi",
        "Prova cosa succede se manca la connessione",
    ),
}
AREA_OF = {text: area for area, texts in AREAS.items() for text in texts}

# Come si presenta ogni specialista: chi somiglia di più alla frase fa il lavoro.
SPECIALISTS = {
    "design": "Un grafico che disegna pagine e immagini",
    "code": "Un programmatore che scrive codice",
    "test": "Un collaudatore che controlla che tutto funzioni e scrive test",
}


##-- Lettura --
# Tiene i numeri di ogni frase e risponde alle due domande del campo: come si
# descrive un sotto-compito, e quale specialista gli serve.
class TextReader:
    def __init__(self, vectors: dict[str, Tensor], channels: int = 32) -> None:
        self.vectors = vectors  # 1024 numeri per frase
        # 1024 canali renderebbero il campo lentissimo: ogni frase si riassume in pochi
        # numeri, ognuno un miscuglio casuale ma fisso di tutti i 1024. Le somiglianze
        # si conservano all'incirca, tanto meglio quanti più canali si tengono.
        length = len(next(iter(vectors.values())))
        self.mixing = torch.randn(length, channels, generator=torch.Generator().manual_seed(0))
        # La mappa si costruisce sulle frasi dei lavori, non sulle presentazioni degli specialisti.
        self.map = MeaningMap(torch.stack([row for text, row in vectors.items() if text not in SPECIALISTS.values()]))

    # Descrizioni da scrivere nel campo, una riga per frase: [frasi, channels].
    def describe(self, texts: list[str]) -> Tensor:
        full = torch.stack([self.vectors[text] for text in texts])
        # Tutte le frasi hanno una parte in comune, che non aiuta a distinguerle: si toglie.
        short = (full - full.mean(dim=0)) @ self.mixing
        return short / short.norm(dim=1, keepdim=True)

    # Un punto per frase, dal significato: [frasi, 2].
    def places(self, texts: list[str]) -> Tensor:
        return self.map(torch.stack([self.vectors[text] for text in texts]))

    # Quale specialista provare, dopo `failures` tentativi andati male. Si parte da
    # quello la cui presentazione somiglia di più alla frase; se fallisce si passa al
    # secondo, poi al terzo, poi si ricomincia: l'encoder può aver letto male.
    def choose_kind(self, text: str, failures: int = 0) -> str:
        def closeness(kind: str) -> float:
            return (self.vectors[text] @ self.vectors[SPECIALISTS[kind]]).item()

        ranking = sorted(SPECIALISTS, key=closeness, reverse=True)
        return ranking[failures % len(ranking)]


# Prepara il lettore. Chiede i numeri a Ollama solo se mancano o se le frasi sono cambiate.
def load_reader(channels: int = 32, texts: dict[str, tuple[str, ...]] = TEXTS, file: Path = VECTORS) -> TextReader:
    needed = [text for phrases in texts.values() for text in phrases] + list(SPECIALISTS.values())
    vectors = torch.load(file) if file.exists() else {}
    if set(vectors) != set(needed):
        from .encoder import encode  # solo qui: chi ha già il file non ha bisogno di Ollama

        # clone: ogni riga si salva da sola, non insieme a tutta la tabella.
        vectors = {text: row.clone() for text, row in zip(needed, encode(needed))}
        torch.save(vectors, file)
    return TextReader(vectors, channels)
