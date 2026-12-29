# CVF-MAT: che cosa esiste già

Ricerca del 28 dicembre 2026; la parte sul passaparola e la lettura completa di Rodriguez, Ullah e Zhou sono del 29 dicembre. I risultati citati come "nostri" sono in [RISULTATI.md](RISULTATI.md).

## In breve

**Le singole idee del progetto esistono già. Non ho trovato nessuno che le metta insieme**: un campo continuo con onde che si propagano, usato per far partire al momento giusto agenti linguistici con lavori che dipendono l'uno dall'altro.

Tre lavori vanno citati e discussi per forza:

1. **Rodriguez 2026**: coordina agenti linguistici con un campo, senza chi dirige. Togliendo la propagazione il suo risultato non cambia in modo misurabile.
2. **Weyns e altri 2008**: confronta un campo con uno scambio di messaggi, su veicoli di magazzino simulati.
3. **REVISE 2026**: quando qualcosa cambia a metà, rifà solo i lavori toccati.

Il secondo suggerisce anche dove un campo potrebbe vincere: quando i messaggi si perdono. L'abbiamo provato (prova 10): **il campo resiste alle perdite, ma messaggi ripetuti e un semplice passaparola lo fanno a un costo minore**. Chi studia le reti se lo aspetterebbe: vedi [Il passaparola](#il-passaparola).

## Come leggere questo documento

- **[intero]**: ho letto tutto il testo, con le tabelle. Di Ullah non ho letto per intero le note finali con i testi dati ai modelli.
- **[passaggi]**: ho letto le parti principali del testo, non tutto l'articolo.
- **[riassunto]**: ho letto solo il riassunto o la scheda. Va letto prima di citarlo nell'articolo.
- Quasi tutti i lavori del 2025-2026 sono su arXiv, cioè pubblicati dagli autori senza che questo garantisca una revisione. I loro numeri sono quelli dichiarati da loro.

## I lavori più vicini

| Lavoro | In comune con noi | Diverso da noi |
|---|---|---|
| [Rodriguez 2026](https://arxiv.org/abs/2601.08129) [intero] | Agenti linguistici guidati da un campo, soglia di attivazione, segnali che svaniscono, nessuno che decide il contenuto | Il campo misura quanti conflitti ha ogni fascia oraria di un calendario. Nessuna equazione continua: la propagazione è di un solo passo. Nessuna dipendenza tra lavori, nessuna perdita |
| [Mitra 2026](https://arxiv.org/abs/2602.21220) [passaggi] | Quasi la nostra stessa equazione: diffusione, decadimento, sorgenti | Il campo è una **memoria** in cui cercare informazioni, non decide chi lavora. Niente onde né advezione |
| [Dubey 2026](https://arxiv.org/abs/2604.17400) [passaggi] | Un segnale continuo accende gli agenti seguendo le dipendenze | Il segnale è uno solo, uguale per tutti, e gira come la lancetta di un orologio |
| [Weyns, Boucké, Holvoet 2008](https://lirias.kuleuven.be/retrieve/44560) [passaggi] | Campo contro messaggi, per assegnare lavori | Veicoli in un magazzino simulato, non agenti linguistici |
| [REVISE 2026](https://arxiv.org/abs/2609.00643) [passaggi] | Un cambio a metà strada si propaga lungo le dipendenze | Lo fa un programma centrale che conosce tutto il grafo |

### Rodriguez: vince il campo o il lavoro in parallelo?

Ho letto la quarta versione, del 17 dicembre 2026. **Va citata solo questa**: un controllo del codice ha trovato due difetti nelle misure, e l'autore ha rifatto tutte le 1.350 prove. Anche il titolo è cambiato.

Il caso è uno solo: riempire un calendario di riunioni senza sovrapposizioni.

| Sistema | Calendari risolti | Testo letto e scritto dal modello, per prova |
|---|---|---|
| Campo | 43,7% | 1.014 mila *token* |
| Conversazione tra agenti | 9,3% | 192 mila |
| Capo | 9,3% | 40 mila |
| Giro in ordine fisso | 1,5% | 52 mila |
| A caso | 0,7% | 54 mila |

- **I rivali lavorano su una fascia oraria per volta, il campo su molte insieme.** Capo e conversazione restano bloccati sulla fascia più difficile. L'autore lo dichiara e lo difende come una differenza di metodo. Manca però un rivale che lavori in parallelo **senza** campo. Non ci sono nemmeno un elenco condiviso, messaggi diretti o un passaparola.
- **I pezzi tipici del campo non mostrano un effetto.** Senza propagazione risolve il 36,7% dei casi, con tutto acceso il 40,0%, con tutto spento il 36,7%. L'autore stesso attribuisce il vantaggio al lavoro in parallelo e al controllo severo di ogni modifica. Attenzione: con 30 prove per variante si vedono solo effetti grandi, quindi "non misurato" non vuol dire "nullo".
- **Un programma centrale c'è**: calcola il campo, distribuisce gli agenti e accetta una modifica solo se migliora il totale. Non decide però che cosa scrivere.
- **Il costo**: per ogni calendario risolto, circa 2,3 milioni di *token* contro 2,1 della conversazione. Per il capo l'articolo non lo calcola; dai suoi numeri vengono circa 0,4 milioni, ma quasi solo sui casi facili.

**Perché ci aiuta.** L'autore lascia al futuro proprio ciò che noi proviamo: una propagazione che attraversa molte celle, con lavori legati tra loro. Si aspetta che lì la propagazione serva, ma su problemi molto più grandi dei nostri. Nel nostro caso piccolo serve a portare la notizia, e un passaparola la porta a un costo minore. **I due risultati vanno nella stessa direzione, ma il nostro non smentisce la sua previsione.**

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

## Il passaparola

È il rivale che spiega il nostro risultato: a ogni passo ogni cella ripete alle 4 vicine tutto quello che sa (prova 10).

### Come chiamarlo nell'articolo

Il nostro **non è un *gossip* nel senso stretto**. [Birman 2007](https://research.cs.cornell.edu/Quicksilver/public_pdfs/2007PromiseAndLimitations.pdf) [intero] chiede, tra le altre cose, che ognuno scelga a caso con chi parlare e che lo faccia di rado. Noi parliamo con tutte le vicine, a ogni passo: è un ***flooding* ripetuto**. Nell'articolo va scritto così, con *gossip* solo come nome della famiglia.

### I classici da citare

| Lavoro | Che cosa dice | A che cosa ci serve |
|---|---|---|
| [Demers e altri 1987](https://none.cs.umass.edu/~shenoy/courses/fall04/readings/demers.pdf) [passaggi] | Copie di un archivio tenute uguali come in un'epidemia. La posta diretta è veloce ma a volte si perde; il confronto continuo tra copie è molto affidabile ma lento; la diceria costa meno ma può non arrivare a tutti | L'origine dell'idea. Il numero più recente vince sul più vecchio, come nella nostra scala delle notizie |
| [Birman 2007](https://research.cs.cornell.edu/Quicksilver/public_pdfs/2007PromiseAndLimitations.pdf) [intero] | Pregi e limiti: semplice e resistente ai guasti passeggeri, ma lento e pieno di ripetizioni. A parità di traffico un buon invio affidabile fa meglio | Prevede il nostro ordine d'arrivo: prima i messaggi con conferma, poi il passaparola |
| [Saltzer, Reed e Clark 1984](https://web.mit.edu/Saltzer/www/publications/endtoend/endtoend.txt) [intero] | La conferma che conta è quella di chi riceve e agisce, non quella della rete in mezzo | Giustifica il rivale "messaggi ripetuti finché non arriva la conferma" |
| [Ni e altri 1999](https://www.doi.org/10.1145/313451.313525) [riassunto] | Ripetere tutto a tutti intasa una rete radio: la "tempesta di trasmissioni" | Il difetto del nostro passaparola, che spedisce circa 1,8 milioni di comunicazioni a progetto |
| [Haas, Halpern e Li 2002](https://arxiv.org/abs/cs/0209011) [passaggi] | Ripetere solo con una certa probabilità: dal 25% al 35% di messaggi in meno. Su una griglia a 4 vicine sotto circa il 60% la notizia si spegne | Si può risparmiare, ma non troppo |
| [Trickle, Levis e altri 2004](https://www.usenix.org/legacy/events/nsdi04/tech/levisTrickle/levisTrickle_html/) [passaggi] | Passaparola "educato": chi ha appena sentito la stessa notizia tace; chi ne sente una vecchia manda quella nuova. Pochi messaggi all'ora, anche con perdite | Il rimedio noto al nostro spreco |

[Karp e altri 2000](https://doi.org/10.1109/SFCS.2000.892324) [riassunto] dimostra che, parlando a caso, non si può avere insieme il minimo di tempo e il minimo di messaggi. [Srivastava e Ulukus 2023](https://arxiv.org/abs/2307.08670) [passaggi] calcola quanto resta indietro una notizia su una griglia con i bordi uniti, come la nostra. Sono utili ma non indispensabili.

### Il legame con la nostra equazione

- **Il passaparola si descrive già con equazioni come la nostra.** [Klein, Hespanha e Madhow 2010](https://www.ccdc.ucsb.edu/node/11925) [riassunto] usano un'equazione di reazione-diffusione, con un'onda che avanza, per prevedere come un messaggio si sparge tra dispositivi mobili. In Demers la diceria cresce con lo stesso prodotto "chi sa × chi non sa" che c'è nella nostra ρ·s·(1 − s).
- **La mia lettura, da presentare come tale**: l'equazione è la descrizione *media* di un passaparola. Noi facciamo girare la descrizione al posto della cosa descritta, e la paghiamo in tempo. Spiega perché il passaparola semplice arriva prima.
- **Un appoggio da verificare**: Rodriguez cita [Parunak 2012](https://doi.org/10.1007/978-3-642-28400-7_9) per dire che i feromoni stanno a metà tra gli agenti e le equazioni medie, e che la propagazione li sposta dall'uno all'altro. Se è così, sostiene la lettura qui sopra. Non l'ho letto: va letto prima di citarlo.
- **Le tracce minime rallentano l'onda**: è un effetto noto, [Brunet e Derrida](https://arxiv.org/abs/cond-mat/0005362) [riassunto]. Coerente con la prova 11, dove abbassare la soglia da 0,02 a 0,002 fa partire l'onda prima.
- **Velocità contro affidabilità**: lo stesso scambio visto nella prova 11 è descritto da [Mo, Dasgupta e Beal 2021](https://arxiv.org/abs/2102.10319) [passaggi] per la diffusione di informazioni nel calcolo dei campi.

### Passaparola e perdite tra agenti linguistici

| Lavoro | Che cosa fa | Rispetto a noi |
|---|---|---|
| [Ullah e altri 2026](https://arxiv.org/abs/2610.41044) [intero] | Quattro difensori guidati da modelli linguistici, che a ogni giro ripetono ciò che sanno a chi raggiungono; vince il dato più recente. Provano il 30% di perdite, sparse e a raffica, e una radio a corto raggio | **Il più vicino**: stesso meccanismo del nostro passaparola. Lì però lo usano **tutte** le squadre: confrontano chi decide, non come viaggiano le notizie. Nessun campo, nessuna dipendenza tra lavori |
| [Zhou e altri 2026](https://arxiv.org/abs/2610.15459) [intero] | Oltre 29.000 esecuzioni con guasti messi apposta in un punto preciso: messaggi persi, in ritardo, vecchi, incompleti o alterati. Si dichiara il primo studio dedicato | Regge chi ha una **seconda strada** per la stessa informazione (53% di successi contro circa 3%). Provano anche il rinvio dei messaggi persi. Una catena fissa di ruoli, nessun campo |
| [MAS-FIRE](https://arxiv.org/abs/2602.19843) e [AgentChaos](https://arxiv.org/abs/2608.06790) [riassunto] | Guasti messi apposta in sistemi di agenti linguistici, il primo anche nello scambio di messaggi | Trovati leggendo Zhou. Vengono prima di Zhou: "primo studio" è una sua dichiarazione, non un fatto da ripetere |
| [Iannoli e altri 2026](https://arxiv.org/abs/2610.01569) [passaggi] | Dieci droni simulati con un modello piccolo. Un passaparola che manda solo le novità finisce sempre; ripetere tutto finisce tra il 70% e l'85% | Il danno viene dal **leggere** troppo, non dallo spedire. Da noi le ripetizioni non arrivano al modello, quindi non lo vediamo |
| [Habiba e Khan 2025](https://arxiv.org/abs/2508.01531) [riassunto], [Khan e altri 2025](https://arxiv.org/abs/2512.03285) [passaggi] | Propongono il passaparola per agenti linguistici | Solo un programma di ricerca: il secondo scrive che non riporta risultati |

**Che cosa dicono davvero i numeri di Ullah.** Quanto cambia la quota di partite perse rispetto alla rete perfetta, in punti, con il margine al 95%:

| Squadra | Perdite sparse | Perdite a raffica | Radio a corto raggio |
|---|---|---|---|
| Con un capo | −2 (da −16 a +13) | +10 (da −6 a +26) | **+18 (da +1 a +36)** |
| Con un'asta tra agenti | +2 (da −13 a +17) | 0 (da −15 a +15) | −2 (da −13 a +10) |
| Ognuno per sé | +2 (da −11 a +14) | +8 (da −6 a +23) | +12 (da −3 a +26) |

- **Le raffiche non sono una prova**: il margine comprende lo zero. Nella tabella l'unico peggioramento chiaro è quello del capo con la radio a corto raggio, cioè quando a volte non c'è proprio nessuna strada.
- **Perché le perdite sparse non pesano** (mia lettura): tra una decisione e l'altra ci sono 10 giri di comunicazione. Con il 30% di perdite, che si perdano tutti e 10 su uno stesso collegamento capita circa 6 volte su un milione. È ancora la ripetizione a proteggere.
- **Somiglia a noi anche nel metodo**: stesse partenze per tutte le squadre, differenze a coppie, risposte del modello salvate e pubblicate. Non possiamo presentarlo come una novità nostra.

**Che cosa dice davvero Zhou sulla ripetizione.** Tre precisazioni:

- **La seconda strada serve solo se l'informazione c'è già passata.** Se il guasto arriva prima, il vantaggio sta sotto 0,7 punti; se colpisce tutte le strade, sparisce. E il 53% dipende anche da come è fatta la prova: per costruzione, il guasto alla consegna finale non tocca la seconda strada.
- **Rispedire funziona**: contro messaggi persi o doppi il successo passa da 0% a 100%. È il parente più vicino dei nostri "messaggi ripetuti". Lì però il guasto è messo in un punto scelto; da noi ogni invio, e ogni conferma, può perdersi a caso.
- **Ripetere non cura un messaggio alterato.** I guasti più difficili da notare sono i messaggi leggibili ma incompleti: tre fallimenti su quattro passano senza alcun segnale. Noi non li abbiamo provati.

**Attenzione alla parola**: in altri lavori sugli agenti linguistici *gossip* vuol dire pettegolezzo, cioè la reputazione degli altri ([ALIGN](https://arxiv.org/abs/2602.07777) [riassunto]). È un altro argomento.

### Che cosa cambia per l'articolo

1. **Non si può scrivere** "i primi a provare agenti linguistici con comunicazioni che si perdono", né "i primi a usare un passaparola tra agenti linguistici".
2. **Il risultato va presentato come atteso** da chi conosce le reti. Il contributo è averlo misurato con agenti linguistici e lavori dipendenti, contro un campo.
3. **Obiezione probabile**: "il vostro passaparola spreca milioni di comunicazioni". La risposta è che il campo ne fa altrettante, e che esistono versioni parche come Trickle. Non le abbiamo provate: niente numeri su questo.
4. **Limiti da dichiarare**: le nostre perdite sono solo sparse, e un messaggio arriva intero o non arriva. Non abbiamo provato raffiche, vicine irraggiungibili (il caso che in Ullah pesa di più) né messaggi alterati (quelli che in Zhou passano inosservati).

## Che cosa è nuovo e che cosa no

**Non è nuovo, e non va scritto:**
- "il primo campo per coordinare agenti linguistici";
- "la prima equazione differenziale applicata ad agenti linguistici";
- "si adatta ai cambi senza ricominciare da capo", come se fosse un'esclusiva;
- "la prima prova di agenti linguistici con comunicazioni che si perdono" (Zhou, Ullah; forse anche MAS-FIRE, da leggere);
- "i primi a rispedire i messaggi persi tra agenti linguistici" (Zhou);
- "i primi a pubblicare le risposte salvate, per rifare le prove senza modello" (Ullah);
- "il primo passaparola tra agenti linguistici" (Iannoli, Ullah).

**Sembra nuovo**, nel senso che non l'ho trovato in questa ricerca:
- un campo con onde di reazione-diffusione che fa rispettare **dipendenze vere** ad agenti linguistici;
- la scala delle notizie "fatto, lo sto rifacendo, rifatto" che viaggia nel campo;
- una rete molto piccola che impara dai tentativi quando far partire un lavoro;
- un confronto alla pari tra campo, elenco condiviso, messaggi diretti e passaparola, **con agenti linguistici e lavori che dipendono l'uno dall'altro**.

L'ultimo punto è forse il più utile a chi legge: il lavoro più vicino, Rodriguez, non ha un rivale che lavori in parallelo senza campo. Un risultato onesto, con i costi e i limiti, è un contributo anche se il campo non vince.

## Dove il campo potrebbe avere un vantaggio

| Caso | Perché | Stato |
|---|---|---|
| **Messaggi che si perdono** | Il campo resta acceso: chi non lo legge adesso lo legge dopo. Un messaggio perso non torna | Provato (prova 10): nessun vantaggio su messaggi ripetuti e passaparola, nemmeno cambiando l'onda (prova 11). Weyns non aveva provato un rivale protetto |
| Distanza che costa davvero | È la condizione indicata da Weyns | Non provato: servono lavori in un luogo reale o simulato |
| Mondo che cambia di continuo | Indicato da NatureSwarm | Provato solo un cambio per progetto |
| Problemi grandi, con parti che si influenzano a catena | Indicato da Rodriguez: lì la propagazione dovrebbe servire | Provato solo in piccolo, 9 lavori: nessun vantaggio |
| Dipendenze sconosciute | Il campo potrebbe trovare da solo i destinatari | Provato: nessun vantaggio |

Il primo era il più semplice da provare, e il campo ha perso contro i messaggi **ripetuti finché non arrivano**. **L'articolo va quindi impostato come un confronto, non come un metodo migliore.** Il rivale più istruttivo è il [passaparola](#il-passaparola), un'idea nota nelle reti dal 1987.

## Limiti di questa ricerca

- Due giornate di ricerche, soprattutto su arXiv: possono mancare lavori pubblicati solo in riviste o atti di convegni.
- "Non l'ho trovato" non vuol dire "non esiste".
- Cinque testi sono stati letti per intero: Rodriguez, Ullah, Zhou, Birman e Saltzer. Prima di scrivere vanno letti per intero gli altri quattro della prima tabella: Mitra, Dubey, Weyns e REVISE.
- Rodriguez ha già cambiato numeri e titolo una volta: ricontrollare la versione prima di spedire.
- Sul passaparola tra agenti linguistici si pubblica ogni mese: la ricerca va ripetuta poco prima di spedire l'articolo.
