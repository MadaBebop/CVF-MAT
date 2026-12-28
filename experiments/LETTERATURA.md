# CVF-MAT: che cosa esiste già

Ricerca del 28 dicembre 2026. I risultati citati come "nostri" sono in [RISULTATI.md](RISULTATI.md).

## In breve

**Le singole idee del progetto esistono già. Non ho trovato nessuno che le metta insieme**: un campo continuo con onde che si propagano, usato per far partire al momento giusto agenti linguistici con lavori che dipendono l'uno dall'altro.

Tre lavori vanno citati e discussi per forza:

1. **Rodriguez 2026**: coordina agenti linguistici con un campo, senza chi dirige.
2. **Weyns e altri 2008**: confronta un campo con uno scambio di messaggi, su veicoli di magazzino simulati.
3. **REVISE 2026**: quando qualcosa cambia a metà, rifà solo i lavori toccati.

Il secondo suggerisce anche **dove un campo potrebbe vincere: quando i messaggi si perdono**. È un caso che non abbiamo provato.

## Come leggere questo documento

- **[passaggi]**: ho letto le parti principali del testo, non tutto l'articolo.
- **[riassunto]**: ho letto solo il riassunto o la scheda. Va letto prima di citarlo nell'articolo.
- Quasi tutti i lavori del 2025-2026 sono su arXiv, cioè pubblicati dagli autori senza che questo garantisca una revisione. I loro numeri sono quelli dichiarati da loro.

## I lavori più vicini

| Lavoro | In comune con noi | Diverso da noi |
|---|---|---|
| [Rodriguez 2026](https://arxiv.org/abs/2601.08129) [passaggi] | Agenti linguistici guidati da un campo, soglia di attivazione, segnali che svaniscono, nessuno che dirige | Il campo misura quanto è brutta ogni parte di un documento. Nessuna equazione continua: la propagazione è di un solo passo. Nessuna dipendenza tra lavori |
| [Mitra 2026](https://arxiv.org/abs/2602.21220) [passaggi] | Quasi la nostra stessa equazione: diffusione, decadimento, sorgenti | Il campo è una **memoria** in cui cercare informazioni, non decide chi lavora. Niente onde né advezione |
| [Dubey 2026](https://arxiv.org/abs/2604.17400) [passaggi] | Un segnale continuo accende gli agenti seguendo le dipendenze | Il segnale è uno solo, uguale per tutti, e gira come la lancetta di un orologio |
| [Weyns, Boucké, Holvoet 2008](https://lirias.kuleuven.be/retrieve/44560) [passaggi] | Campo contro messaggi, per assegnare lavori | Veicoli in un magazzino simulato, non agenti linguistici |
| [REVISE 2026](https://arxiv.org/abs/2609.00643) [passaggi] | Un cambio a metà strada si propaga lungo le dipendenze | Lo fa un programma centrale che conosce tutto il grafo |

### Rodriguez: attenzione ai rivali

Dichiara un vantaggio netto su un caso, l'assegnazione di sale riunioni. I rivali però sono un capo che assegna **un lavoro per volta**, una conversazione tra agenti, un giro in ordine fisso e uno a caso. Nei passaggi letti non compaiono né un elenco condiviso dei lavori né messaggi diretti, cioè proprio i metodi che da noi battono il campo.

Ho letto i passaggi della terza versione. L'articolo è stato aggiornato il 21 dicembre 2026, anche nel titolo e nei numeri: **prima di criticarlo va letta la versione nuova**.

### Weyns: il confronto l'avevano già fatto

Un articolo degli stessi autori, [Weyns e Holvoet 2007](https://lirias.kuleuven.be/retrieve/70340) [passaggi], riporta i numeri: dopo quattro ore simulate il campo ha completato 515 trasporti, i messaggi 467, il metodo classico 380. Campo e messaggi si scambiano quasi le stesse comunicazioni.

- **Se un messaggio si perde**, il campo continua con l'ultimo valore conosciuto; lo scambio di messaggi si blocca, se non si aggiungono protezioni. Con il 20% di messaggi persi il loro campo batte ancora il metodo classico senza perdite.
- **Manca però il confronto**: con i messaggi persi hanno misurato solo il campo. Lo scambio di messaggi con le protezioni aggiunte non è stato provato.
- **Condizione posta dagli autori**: la forza del campo deve corrispondere alla distanza reale tra veicolo e lavoro.

Questa condizione aiuta a capire i nostri risultati. In un magazzino la distanza è un costo vero. Da noi la posizione di un lavoro non dice nulla di utile (prove 3 e 4), quindi l'onda impiega tempo a viaggiare senza dare niente in cambio. È una mia interpretazione, non una prova.

### REVISE: il nostro "elenco aggiornato"

Trova i lavori toccati dal cambio, li ferma o li rifà, e tiene tutto il resto. Dichiara dal 41% al 56% di chiamate in meno rispetto a ricominciare da capo, su LangGraph e LLMCompiler. Un secondo lavoro, [Li e altri 2026](https://arxiv.org/abs/2609.24090) [riassunto], ha un'idea simile. L'idea di base è più vecchia: la usano i programmi che ricompilano solo i file cambiati ([Mokhov e altri 2018](https://www.microsoft.com/en-us/research/publication/build-systems-la-carte) [riassunto]).

**Conseguenza**: battere il grafo rilanciato da capo non basta più per un articolo. Il rivale giusto è chi rifà solo la parte toccata, e nelle nostre prove quel rivale vince.

## Da dove vengono le idee

| Idea | Origine | Da citare |
|---|---|---|
| Coordinare vuol dire gestire dipendenze | Teoria del coordinamento | [Malone e Crowston 1994](https://crowston.syr.edu/sites/default/files/acmcs94.pdf) [riassunto] |
| Lasciare tracce nell'ambiente invece di parlarsi | Feromoni digitali: si depositano, si propagano, evaporano | [Parunak e altri 2002](https://jmvidal.cse.sc.edu/lib/parunak02a.html) [riassunto] |
| Un campo che guida gli agenti | Co-Fields | [Mamei e altri 2004](https://iris.unimore.it/handle/11380/460675) [riassunto] |
| Programmare un sistema intero con i campi | Calcolo dei campi | [Viroli e altri 2019](https://jakebeal.github.io/Publications/JLAMP19-AggregateProgramming-survey.pdf) [riassunto] |
| Reazione e diffusione per coordinare | Ormoni digitali, in sciami di robot | [Shen e altri 2004](https://robots.isi.edu/prl/shen2004hormone-inspired-self-organization-and-distributed-control.pdf) [riassunto] |
| Onde che trovano la strada | Fronti di reazione-diffusione, per un robot | [Vázquez-Otero e altri 2012](https://comrob.fel.cvut.cz/papers/iros12aw.pdf) [riassunto] |
| Partire solo oltre una soglia | Divisione del lavoro negli insetti | [Theraulaz e altri 1998](https://pmc.ncbi.nlm.nih.gov/articles/PMC1688885) [riassunto] |

## Agenti linguistici senza chi dirige

- **[DeLM](https://arxiv.org/abs/2606.10662)** [passaggi]: una coda di lavori con le dipendenze scritte e uno spazio comune con i risultati verificati. È vicino al nostro elenco aggiornato, e dichiara di superare sistemi con un agente principale.
- **[ScaleMAS](https://arxiv.org/abs/2610.16120)** [riassunto]: un archivio comune in cui cercare i messaggi, provato fino a 128 agenti.
- **[Han e Zhang](https://arxiv.org/abs/2507.01701)** e **[Salemi e altri](https://arxiv.org/abs/2510.01285)** [riassunto]: una lavagna comune per agenti linguistici.
- **[LangGraph](https://docs.langchain.com/oss/python/langgraph/pregel)** [riassunto]: ogni nodo parte quando cambia un canale che ascolta. Il meccanismo somiglia ai nostri messaggi diretti. Il confronto serve per essere credibili, ma potrebbe dire poco di nuovo.
- **[Proxifield](https://arxiv.org/abs/2609.20889)** [riassunto]: collega gli agenti vicini nel significato. Nonostante il nome, è una rete di messaggi, non un campo.

## Quando conviene non avere chi dirige

- **[NatureSwarm](https://arxiv.org/abs/2612.06455)** [passaggi]: fino a 1.024 agenti. Chi dirige va bene finché può sentire tutti e rispondere in tempo. I metodi ispirati agli animali vincono quando **la radio arriva solo ai vicini, la base tace, o il mondo cambia mentre si decide**. Lì chi dirige è un modello linguistico, che si affatica al crescere del gruppo; il nostro elenco è un semplice programma e non ha questo limite.
- **[Kim e altri 2025](https://arxiv.org/abs/2512.08296)** [riassunto]: 260 configurazioni. Più agenti aiutano nei lavori divisibili (fino a +81%) e peggiorano nella pianificazione in sequenza (fino a −70%).

## Capire le dipendenze da un testo

La nostra prova 9 va nella stessa direzione di ciò che è noto:

- **[TaskLAMA](https://arxiv.org/abs/2308.15299)** [riassunto]: i modelli dividono bene un lavoro in passi, ma faticano a dire quale viene prima.
- **[CaT-Bench](https://arxiv.org/abs/2406.15823)** [riassunto]: tendono a vedere dipendenze che non ci sono. È lo stesso errore dei nostri agenti che leggono tutto: circa 3 attese inutili a progetto.
- **[LLMCompiler](https://arxiv.org/abs/2312.04511)** [riassunto]: un pianificatore scrive il grafo e i lavori indipendenti partono insieme.
- **[Tether](https://arxiv.org/abs/2610.25123)** [passaggi]: conviene annotare da cosa dipende un risultato **quando lo si produce**, perché dopo è difficile ricostruirlo.

## Che cosa è nuovo e che cosa no

**Non è nuovo, e non va scritto:**
- "il primo campo per coordinare agenti linguistici";
- "la prima equazione differenziale applicata ad agenti linguistici";
- "si adatta ai cambi senza ricominciare da capo", come se fosse un'esclusiva.

**Sembra nuovo**, nel senso che non l'ho trovato in questa ricerca:
- un campo con onde di reazione-diffusione che fa rispettare **dipendenze vere** ad agenti linguistici;
- la scala delle notizie "fatto, lo sto rifacendo, rifatto" che viaggia nel campo;
- una rete molto piccola che impara dai tentativi quando far partire un lavoro;
- un confronto alla pari tra campo, elenco condiviso e messaggi diretti, **con agenti linguistici**.

L'ultimo punto è forse il più utile a chi legge: chi propone un campo si confronta spesso con rivali deboli. Un risultato onesto, con i costi e i limiti, è un contributo anche se il campo non vince.

## Dove il campo potrebbe avere un vantaggio

| Caso | Perché | Stato |
|---|---|---|
| **Messaggi che si perdono** | Il campo resta acceso: chi non lo legge adesso lo legge dopo. Un messaggio perso non torna | **Non provato** da noi; da Weyns solo a metà, senza un rivale protetto |
| Distanza che costa davvero | È la condizione indicata da Weyns | Non provato: servono lavori in un luogo reale o simulato |
| Mondo che cambia di continuo | Indicato da NatureSwarm | Provato solo un cambio per progetto |
| Dipendenze sconosciute | Il campo potrebbe trovare da solo i destinatari | Provato: nessun vantaggio |

Il primo è il più semplice da provare: bastano gli stessi progetti e le risposte già salvate. Per essere onesto il confronto deve avere **due rivali**: i messaggi semplici e i messaggi **ripetuti finché non arrivano**. Contro i secondi il campo potrebbe perdere ancora, e in quel caso l'articolo va impostato come un confronto, non come un metodo migliore.

## Limiti di questa ricerca

- Una giornata di ricerche, soprattutto su arXiv: possono mancare lavori pubblicati solo in riviste o atti di convegni.
- "Non l'ho trovato" non vuol dire "non esiste".
- Nessun articolo è stato letto per intero. Prima di scrivere vanno letti per intero almeno i cinque della prima tabella.
