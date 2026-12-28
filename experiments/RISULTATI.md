# CVF-MAT: risultati delle prove

Aggiornato al 28 dicembre 2026. Nucleo `cvf_mat/` al commit `5a93b89`.

## In breve

**Il campo coordina davvero gli agenti, ma finora non ha battuto il metodo più semplice.** Fa partire ogni lavoro al momento giusto senza un programma centrale che decida l'ordine, e costa quasi quanto un grafo scritto a mano. Costano però ancora meno sia un elenco dei lavori pronti sempre aggiornato, sia semplici messaggi diretti tra i lavori, che fanno a meno anche loro di un programma centrale.

| Domanda | Risposta | Prova |
|---|---|---|
| Il campo sa rispettare l'ordine da solo? | **Sì**, completa il 100% dei progetti | 1, 5, 6 |
| Quanto costa in più del grafo ideale, con agenti veri? | **Poco**: 0,18 chiamate su circa 10 | 6 |
| Una piccola rete può imparare quando far partire un lavoro? | **Sì**, un po' meglio della regola scritta a mano | 1 |
| Se il progetto cambia a metà, il campo si adatta? | **Sì**, e costa meno che rilanciare il grafo | 7, 8 |
| Batte un elenco sempre aggiornato? | **No**, mai | 7, 8 |
| Batte dei messaggi diretti tra i lavori? | **No**; quasi pari solo se i messaggi sono molto lenti | 8 |
| L'advezione serve? | **In parte**: aiuta, ma saltare a caso funziona meglio | 2 |
| Conviene mettere vicini i lavori dal significato simile? | **Nessun vantaggio dimostrato** | 3, 4, 9 |
| Leggere l'esperienza di altri agenti aiuta? | **Nessun aiuto dimostrato** | 4 |
| Se nessuno sa chi dipende da chi, il campo ha un vantaggio? | **No**, un solo pianificatore capisce meglio | 9 |

## Come leggere i numeri

- **Chiamata**: un agente prova un lavoro. È il costo principale. Con 9 lavori il minimo è 9; di più vuol dire fallimenti, ripetizioni o partenze in anticipo.
- **±**: intervallo di confidenza al 95%. Se il numero dopo ± è più grande della differenza, può essere solo fortuna.
- **Stessi progetti per tutti**: ogni sistema affronta gli stessi progetti. Dove c'è scritto "in più di...", il confronto è fatto progetto per progetto.
- **Agenti finti**: riescono o falliscono per sorteggio, il 90% delle volte nel loro mestiere e il 30% negli altri.
- **Agenti veri**: un modello linguistico (`qwen3.5`) fa piccoli lavori e un programma controlla il risultato.

I sistemi a confronto:

| Sistema | Cosa fa |
|---|---|
| A caso | un agente qualunque prova un lavoro qualunque |
| Grafo a mano | qualcuno ha scritto l'ordine giusto; si arrende dopo 4 tentativi, oppure mai (**grafo ideale**) |
| Grafo rilanciato | se alla fine qualcosa non torna, ricomincia da capo riusando le risposte già avute |
| Elenco aggiornato | un programma che sa sempre tutto di tutti e assegna i lavori pronti |
| Messaggi diretti | nessuno dirige: chi finisce, o deve rifare il suo lavoro, scrive solo a chi usa il suo risultato |
| **Campo** | nessuno dirige: chi finisce accende una notizia, che si propaga e fa crescere i lavori che la aspettavano |

Il campo usa una regola scritta a mano oppure una **rete allenata da noi** (345 numeri) per decidere quando far crescere un lavoro. In tutti i casi, tranne nella prova 9, **ogni lavoro dichiara chi deve aspettare**: sparisce chi dirige, non l'informazione sulle dipendenze.

## Le prove

### 1. Coordinare agenti finti

400 progetti da 9 lavori. File: `compare.py`, `growth_rules.py`, `train.py`.

| Sistema | Completati | Chiamate |
|---|---|---|
| A caso | 100% | 40,41 ± 1,49 |
| A caso, ma conosce l'ordine | 100% | 18,07 ± 0,43 |
| Campo, regola a mano | 100% | 10,54 ± 0,13 |
| **Campo, con la rete** | **100%** | **10,15 ± 0,12** |
| Grafo a mano, 4 tentativi | 99,8% | 9,96 ± 0,10 |

- Senza la propagazione delle notizie nessun progetto arriva in fondo (11 provati): è proprio l'onda a coordinare.
- La rete ha imparato per tentativi, senza vedere la regola. Riceve però un aiuto: guarda solo le notizie che il lavoro aspetta. Senza, su progetti da 25 lavori un allenamento su tre si bloccava sempre.
- L'onda è stabile solo se 8·D + ρ − λ < 2. Oltre, oscilla e la notizia si perde.

### 2. L'advezione

500 progetti con una zona nascosta in cui quasi tutto fallisce. Chiamate medie. File: `trouble.py`.

| Zona difficile | Resta fermo | Advezione | Salta in un punto a caso |
|---|---|---|---|
| Nessuna | **10,63** | 11,22 | 10,73 |
| Piccola | 12,96 | 11,91 | **11,01** |
| Media | 21,10 | 14,89 | **11,95** |
| Grande | 34,48 | 23,14 | **13,78** |

L'advezione porta il lavoro fuori dalla zona senza che nessuno la indichi, ma deve fallire più volte per uscirne. Dove non serve costa circa 0,6 chiamate.

### 3. Lavori scritti a parole

Il tipo di lavoro non è più dato, va capito dalla frase con l'encoder `bge-m3`. File: `encoder.py`, `texts.py`, `placement.py`, `closeness.py`.

**Capire chi deve fare il lavoro** (400 progetti, agenti finti):

| Sistema | Completati | Chiamate |
|---|---|---|
| Campo, tipo di lavoro dato | 100% | 10,54 ± 0,13 |
| Campo, dal testo, specialista fisso | 100% | 16,33 ± 0,54 |
| **Campo, dal testo, cambia specialista se fallisce** | **100%** | **13,47 ± 0,28** |
| Grafo, dal testo, 4 tentativi | 88,5% | 12,01 ± 0,22 |

L'encoder sceglie lo specialista giusto per 31 frasi su 42. In una prova a parte, il grafo con 9 tentativi completava tutto con 12,62 chiamate, contro 13,46 del campo.

**Posizione dal significato** (differenza rispetto a posizioni a caso):

| Posizioni | 9 lavori (200 progetti) | 16 lavori (100 progetti) |
|---|---|---|
| A caso, distanziate | **−0,20 ± 0,12** | **−0,54 ± 0,34** |
| Dal significato | +0,11 ± 0,16 | +0,18 ± 0,39 |
| Dal significato, distanziate | −0,10 ± 0,15 | −0,21 ± 0,36 |

L'unico vantaggio sicuro viene dalla distanza, non dal significato. Passando da 1024 numeri a due coordinate resta il 15% delle differenze tra le frasi, e l'encoder riconosce il tipo di lavoro molto meglio dell'argomento.

**Quando converrebbe**: se leggere un lavoro vicino evitasse almeno metà dei fallimenti, e solo per lavori dello stesso tipo (−0,27 ± 0,26; −0,60 ± 0,29 se li evitasse tutti). Qui l'aiuto lo decidevamo noi.

### 4. L'esperienza degli altri, con agenti veri

24 piccoli lavori. Quanto cambia la percentuale di riusciti, rispetto a non leggere nulla. File: `jobs.py`, `language_agent.py`, `experience.py`.

| Cosa legge | 4b, risultato | 4b, consiglio | 9b, risultato | 9b, consiglio |
|---|---|---|---|---|
| *Niente (riusciti)* | *46,5%* | *46,9%* | *53,5%* | *53,5%* |
| Dallo stesso tipo di lavoro | −1,3 ± 6,7 | −1,0 ± 5,8 | +3,1 ± 10,6 | +1,4 ± 7,7 |
| Dallo stesso argomento | −3,3 ± 10,8 | −3,5 ± 8,0 | −7,6 ± 9,5 | +0,7 ± 9,5 |
| Da un lavoro che non c'entra | −1,7 ± 11,3 | −2,8 ± 7,2 | −6,9 ± 9,1 | −1,4 ± 8,0 |
| Consiglio scritto da una persona | | −1,0 ± 7,8 | | +7,3 ± 12,4 |
| **Controprova: lo stesso lavoro** | **+20,2 ± 15,7** | −2,1 ± 13,0 | **+27,8 ± 17,5** | +6,6 ± 9,9 |

Con la soluzione davanti il modello migliora, quindi la prova è in grado di vedere un aiuto grande. Un aiuto piccolo può esserci: con 24 lavori i margini sono larghi. Per criterio deciso prima, la strada è stata abbandonata.

### 5. Il campo con agenti veri

100 progetti da 9 lavori, modello `qwen3.5:9b`. File: `real_agents.py`.

| Sistema | Completati | Chiamate |
|---|---|---|
| A caso | 100% | 25,27 ± 2,03 |
| Campo, regola a mano | 100% | 11,92 ± 0,52 |
| **Campo, con la rete** | **100%** | **11,54 ± 0,50** |
| Grafo, 4 tentativi | 91% | 10,79 ± 0,33 |
| Grafo ideale | 100% | 11,24 ± 0,42 |

Campo con la rete: +0,30 ± 0,12 chiamate rispetto al grafo ideale, e nessun lavoro partito in anticipo. Qui l'ordine è ancora inventato: chi viene dopo aspetta, ma non usa il risultato di chi viene prima. Sono esclusi 8 lavori su 24, quasi impossibili per il modello.

### 6. Dipendenze vere

100 progetti da 9 lavori in cui ogni risultato serve davvero al lavoro successivo: prefisso, cifre e colori, poi codice, regola e scritta, infine etichetta e controlli. File: `chained_jobs.py`, `true_dependencies.py`.

| Sistema | Completati | Chiamate | In più del grafo ideale |
|---|---|---|---|
| Grafo ideale | 100% | 10,20 | |
| **Campo, con la rete** | **100%** | **10,38** | **+0,18 ± 0,09** |
| Campo, regola a mano | 100% | 10,71 | +0,51 ± 0,13 |
| Grafo, 4 tentativi | 93% | 9,19 | −1,01 ± 0,88 (7 progetti incompleti) |
| A caso | 100% | 22,46 | +12,26 ± 2,08 |

Chi parte presto lavora davvero, ma senza ciò che gli serve: indovina 0,83 volte a progetto e va a vuoto 12,26 volte. Aspettare serve per davvero.

### 7. Il progetto cambia a metà strada

Il cliente cambia idea su una decisione già presa. 99 progetti: un altro è impossibile per il modello, con qualunque sistema. Tutti riusano le risposte già avute. File: `changing_projects.py`.

| Sistema | Chiamate | In più dell'elenco |
|---|---|---|
| **Elenco aggiornato** | **14,84** | |
| Campo, con l'avviso "lo sto rifacendo" | 15,49 | +0,66 ± 0,34 |
| Campo, con la rete | 15,60 | +0,76 ± 0,34 |
| Campo, senza avviso | 15,65 | +0,81 ± 0,36 |
| Grafo rilanciato | 16,80 | +1,96 ± 0,30 |
| Grafo fisso | non si accorge del cambio | |

Il campo fa **1,30 ± 0,40 chiamate in meno del grafo rilanciato**: il cambio arriva solo nel punto interessato e da lì si propaga.

### 8. Lavori che durano, più agenti insieme

Come la prova 7, con 3 agenti in parallelo e lavori che durano da 1 a 500 passi del campo. 98 progetti. Su questo computer un lavoro dura circa 55 passi. File: `parallel_work.py`.

| Un lavoro dura | Elenco | Grafo rilanciato | Campo senza avviso | Campo con avviso |
|---|---|---|---|---|
| **Chiamate** | | | | |
| 15 passi | **13,97** | 15,24 | 14,91 | 14,88 |
| 55 passi | **13,97** | 15,24 | 15,30 | 14,89 |
| 200 passi | **13,97** | 15,24 | 15,47 | 14,51 |
| 500 passi | **13,97** | 15,24 | 15,55 | 14,45 |
| **Tempo totale**, in durate di un lavoro | | | | |
| 15 passi | **6,68** | 8,00 | 13,26 | 11,45 |
| 55 passi | **6,69** | 8,00 | 8,37 | 8,04 |
| 200 passi | **6,69** | 8,01 | 7,30 | 7,09 |
| 500 passi | **6,69** | 8,01 | 7,13 | 6,86 |

**Il campo contro i messaggi diretti.** Le notizie sono le stesse del campo ("fatto", "lo sto rifacendo", "rifatto"), ma arrivano solo a chi servono, dopo un passo. La seconda versione le fa arrivare dopo 30 passi. Stessi 98 progetti:

| Un lavoro dura | Messaggi: chiamate / tempo | Campo in più: chiamate | Campo in più: tempo | Contro messaggi lenti: chiamate | Contro messaggi lenti: tempo |
|---|---|---|---|---|---|
| 1 passo | 14,84 / 9,64 | **−0,83 ± 0,39** | +94,13 ± 6,42 | −1,10 ± 0,40 | +0,88 ± 6,30 |
| 15 passi | 14,15 / 6,90 | +0,72 ± 0,24 | +4,54 ± 0,35 | −0,14 ± 0,23 | −1,62 ± 0,35 |
| 55 passi | 14,07 / 6,75 | +0,82 ± 0,20 | +1,29 ± 0,11 | +0,23 ± 0,14 | −0,43 ± 0,11 |
| 200 passi | 14,06 / 6,71 | +0,45 ± 0,15 | +0,38 ± 0,04 | +0,20 ± 0,14 | −0,10 ± 0,04 |
| 500 passi | 14,06 / 6,70 | +0,39 ± 0,14 | +0,16 ± 0,03 | +0,29 ± 0,13 | −0,04 ± 0,03 |

- **I messaggi diretti sono migliori del campo** per ogni durata realistica, e coordinano anche loro senza un programma centrale. L'unica eccezione è nelle chiamate con lavori istantanei, dove però il campo impiega circa 11 volte il tempo.
- Con messaggi lenti i due quasi si equivalgono: il distacco del campo viene soprattutto dal tempo di viaggio dell'onda.
- Controllo: con messaggi istantanei si ottengono esattamente i numeri dell'elenco aggiornato.

**Il campo contro l'elenco:**

- Più i lavori sono lunghi, meno pesa il tempo delle onde: a 500 passi il campo è indietro di 0,17 ± 0,04 lavori sull'elenco, circa il 3%.
- Con lavori lunghi l'avviso funziona: toglie circa 1,1 chiamate a progetto.
- Con lavori brevissimi (1 passo) il campo impiega circa 16 volte il tempo dell'elenco.

### 9. Nessuno sa chi dipende da chi

Ogni lavoro ha solo una frase, e le dipendenze vanno capite. 16 progetti per dimensione, mescolati tra loro, con circa 10 attese vere a progetto. Errori medi per progetto (attese mancanti / inutili). File: `hidden_links.py`.

| Modo | 9 lavori | 18 | 36 | 72 |
|---|---|---|---|---|
| **Pianificatore unico** | 1,6 / 0,9 | 2,4 / 1,6 | 1,8 / 0,2 | **2,2 / 0,3** |
| Ognuno legge tutto | 0,8 / 2,9 | 1,1 / 3,0 | 0,6 / 3,8 | 2,4 / 3,6 |
| Ognuno legge gli 8 vicini | 0,8 / 2,9 | 1,0 / 3,1 | 1,8 / 2,5 | **6,2 / 1,6** |
| Solo somiglianza | 7,7 / 1,8 | 9,6 / 0 | 9,9 / 0 | 10,0 / 0 |

Il criterio, deciso prima: il campo ha senso qui solo se guardare i vicini regge meglio del pianificatore quando i lavori sono tanti. **Non è così**, quindi il campo non è stato collegato.

- Con 72 lavori solo il 61% di ciò che serve è tra gli 8 più simili: i testi più vicini sono spesso lo stesso lavoro di un altro progetto.
- Chi guarda i vicini crea quasi sempre attese circolari, in cui nessuno può partire: 29 gruppi su 30, contro 4 su 30 per il pianificatore.
- Quasi nessun progetto è stato capito senza errori, con nessun metodo.
- I gruppi grandi sono pochi: 4 da 36 lavori e 2 da 72.

## Risultati corretti strada facendo

Vanno usati i numeri di questo documento, non quelli dati prima.

- **"L'advezione evita i blocchi"**: falso. Aggirava un errore di lettura tra macchie vicine, poi corretto. Il suo effetto vero è nella prova 2.
- **"Il campo fa 4,4 chiamate in meno del grafo rilanciato"**: il rivale era troppo debole, perché pagava di nuovo i lavori identici. Il numero giusto è 1,30.
- **Prima misura dell'esperienza condivisa**: scartata, perché il modello rispondeva in modo troppo casuale e non superava la controprova.
- **Prova 9, prime versioni**: nella domanda mancava il numero del lavoro di chi chiedeva, e il modello si confondeva.

## Limiti comuni a tutte le prove

- **Progetti piccoli**: quasi sempre 9 lavori.
- **Un canale per ogni lavoro**: con centinaia di lavori il campo, così com'è, non regge.
- **Lavori piccoli e schemi ripetitivi**, scritti da noi. Un solo tipo di modello linguistico.
- **I rivali sono scritti da noi**: imitano i sistemi esistenti, ma non sono LangGraph o CrewAI.
- **`LayerInteraction`**, la rete dentro il nucleo, non è mai stata allenata: oggi non ha effetto. Quella usata qui sta solo in `experiments/`.

## Cosa si può scrivere nella tesi

**Si può:**
- un campo continuo può coordinare agenti veri senza un programma centrale, a un costo vicino a quello di un grafo ideale;
- si adatta a un cambio in corsa meglio di un grafo rilanciato, sia nelle chiamate sia, con lavori abbastanza lunghi, nel tempo;
- una rete molto piccola può imparare la regola di attivazione dai tentativi.

**Non si può:**
- che il campo sia più efficiente dei metodi semplici: l'elenco aggiornato e i messaggi diretti sono davanti;
- che per coordinare senza un programma centrale serva un campo: lo fanno anche i messaggi diretti, a un costo minore;
- che la vicinanza nel significato aiuti gli agenti;
- che il campo elimini le dipendenze: elimina chi dirige, ma ogni lavoro dichiara ancora cosa aspetta.

## Cosa resta da provare

- **Messaggi che si perdono**: l'elenco aggiornato presuppone un programma che sa sempre tutto, e i messaggi diretti presuppongono che arrivino tutti. Secondo la [letteratura](LETTERATURA.md) è qui che un campo può avere un vantaggio.
- Un lavoro nuovo che arriva a metà progetto, e progetti più grandi.
- Un archivio comune in cui cercare le esperienze più simili.
- Un confronto con sistemi esistenti.

## Dati e controllo dei numeri

I dati grezzi sono in [`data/`](data/README.md), una riga per progetto e per sistema. Il 28 dicembre 2026 tutte le prove sono state rifatte da capo e hanno ridato gli stessi numeri; nelle prove 5-9 riusando le risposte già salvate del modello, nella 4 chiedendole di nuovo. Le tabelle si ricostruiscono con `python -m experiments.summarize`, senza PyTorch né modelli.

Alcuni numeri citati nel testo vengono invece da controlli a parte e **non sono in questi dati**: la prova senza propagazione, gli allenamenti su 25 lavori, la scelta dello specialista su 42 frasi, il grafo con 9 tentativi e la fedeltà della mappa dei significati (prove 1 e 3), le attese circolari (prova 9). Prima di pubblicarli vanno rifatti e salvati.

## Come rifare le prove

Dalla radice del progetto; con Ollama acceso per quelle con testi e agenti veri. Le risposte del modello usate nelle prove 5-9 sono salvate in `answers.jsonl` e `link_answers.jsonl`: **senza quei file i numeri potrebbero cambiare**.

| Prova | Comando |
|---|---|
| tutti i dati grezzi | `python -m experiments.export_data` (e `export_data experience` per la prova 4) |
| 1 e 3 | `python -m experiments.compare` |
| 2 | `python -m experiments.trouble` |
| 3, quando converrebbe | `python -m experiments.closeness` |
| 4 | `python -m experiments.experience results 20 qwen3.5:4b` (oppure `advice 12`, e `qwen3.5:9b`) |
| 5 | `python -m experiments.real_agents` |
| 6 | `python -m experiments.true_dependencies` |
| 7 | `python -m experiments.changing_projects` |
| 8 | `python -m experiments.parallel_work` |
| 9 | `python -m experiments.hidden_links 1,2,4,8 16` |

Modelli: `bge-m3` (`790764642607`), `qwen3.5:4b` (`d8b0f5e9760c`), `qwen3.5:9b` (`56671c2ab938`). PyTorch 2.15.0, Python 3.13.5.
