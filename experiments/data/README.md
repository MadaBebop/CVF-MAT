# Dati grezzi delle prove

Un file CSV per prova (UTF-8, separatore virgola), una riga per progetto e per sistema. I risultati sono discussi in [`../RISULTATI.md`](../RISULTATI.md).

Per rifare le tabelle bastano questi file e Python, senza PyTorch né modelli linguistici:

```
python -m experiments.summarize
```

## I file

| File | Prova in RISULTATI.md | Una riga è |
|---|---|---|
| `coordination.csv` | 1 e 3 | un progetto finto affrontato da un sistema |
| `trouble.csv` | 2 | un progetto con una zona difficile |
| `placement.csv` | 3, posizione dal significato | un progetto con posizioni scelte in un certo modo |
| `simulated_experience.csv` | 3, quando converrebbe | un progetto in cui leggere i vicini aiuta, per ipotesi |
| `experience.csv` | 4 | una risposta del modello a un lavoro |
| `real_agents.csv` | 5 | un progetto con agenti veri |
| `true_dependencies.csv` | 6 | un progetto con dipendenze vere |
| `changing_projects.csv` | 7 | un progetto che cambia a metà |
| `parallel.csv` | 8 | un progetto che cambia, con 3 agenti insieme |
| `hidden_links.csv` | 9 | un progetto di cui capire le dipendenze |
| `lost_communications.csv` | 10 | come `parallel.csv`, ma una parte delle comunicazioni si perde |
| `wave_settings.csv` | 11 | come `lost_communications.csv`, con onde diverse |
| `no_spreading.csv` | 1, controllo | un progetto finto, con le notizie che si propagano oppure no |
| `trainings.csv` | 1, controllo | un progetto da 25 lavori affrontato dalla rete dopo un allenamento |
| `more_tries.csv` | 3, controllo | un progetto a parole, con un grafo che fa 4 oppure 9 tentativi |
| `specialist_choice.csv` | 3, controllo | una frase, e lo specialista scelto dall'encoder |
| `sentence_pairs.csv` | 3, controllo | una coppia di frasi, e quanto sono distanti |
| `circular_waits.csv` | 9, controllo | un gruppo di progetti mescolati, e se le attese girano in tondo |

Lo stesso numero di progetto indica lo stesso progetto per tutti i sistemi dello stesso caso: i confronti vanno fatti riga contro riga.

In `parallel.csv`, `direct messages` recapita ogni messaggio dopo un passo del campo, `direct messages, 30 steps late` dopo 30. In `lost_communications.csv`, `direct messages` spedisce ogni messaggio una volta sola, `repeated messages` lo rispedisce finché non arriva la conferma, `relayed messages` lo fa passare di cella in cella sulla griglia del campo, e con `gossip` ogni cella ripete alle vicine tutto ciò che sa. In `wave_settings.csv`, `spread` è quanto l'onda si allarga (D), `growth` quanto in fretta si rafforza (ρ), e `fainter traces` vuol dire che una notizia si cancella solo sotto 0,002 invece che sotto 0,02.

In `trainings.csv`, `without help` è la rete che guarda le notizie di tutti i lavori e non solo quelle che il lavoro aspetta.

## Le colonne

**Il caso**

| Colonna | Significato |
|---|---|
| `system` | il sistema, o il modo di fare, messo alla prova |
| `project` | il numero del progetto, che è anche il seme casuale; in `hidden_links` la posizione dentro il gruppo |
| `mix` | in `hidden_links` e `circular_waits`, il gruppo di progetti mescolati |
| `training` | in `trainings`, il numero dell'allenamento, che è anche il suo seme casuale |
| `jobs` | quanti lavori ci sono insieme |
| `loss` | probabilità che una comunicazione si perda, da 0 a 1 |
| `zone_radius` | raggio della zona difficile, in frazioni del lato della griglia; 0 = nessuna |
| `useful_if`, `failures_avoided` | quando l'esperienza letta è utile, e che parte dei fallimenti evita |
| `job_steps`, `workers` | quanti passi del campo dura in media un lavoro, e quanti agenti lavorano insieme |
| `model`, `left_by_colleague` | il modello, e se il collega lascia un risultato o un consiglio |

**L'esito**

| Colonna | Significato |
|---|---|
| `finished` | 1 se il progetto è completo |
| `calls` | tentativi fatti dagli agenti: è il costo |
| `failed` | tentativi andati male, con tutto il necessario a disposizione |
| `too_early` | tentativi sprecati perché mancava qualcosa, o perché era superato |
| `repeated` | tentativi su lavori già finiti |
| `guessed` | lavori riusciti indovinando ciò che mancava |
| `wrong_at_the_end` | lavori che alla fine non rispettano la richiesta aggiornata |
| `finished_at_step` | il passo in cui il progetto è finito; vuoto se non è finito |
| `communications` | comunicazioni spedite, arrivate o no: per i messaggi le lettere e le conferme, per `field` e `gossip` quelle tra celle vicine a ogni passo |
| `experiences_read`, `experiences_useful` | esperienze lette in tutto, e quante erano utili |
| `true_waits`, `missing_waits`, `useless_waits` | attese vere, dimenticate e aggiunte senza motivo |
| `right` | 1 se la risposta supera il controllo del lavoro |
| `kind`, `topic`, `job`, `repeat` | tipo, argomento e numero del lavoro, e numero della ripetizione |
| `jobs_done` | lavori finiti, anche se il progetto è rimasto a metà |
| `chosen`, `similarity_to_design`, `similarity_to_code`, `similarity_to_test` | lo specialista scelto, e quanto la frase somiglia alla presentazione di ognuno |
| `same_kind`, `same_topic` | 1 se le due frasi hanno lo stesso tipo di lavoro, o lo stesso argomento |
| `squared_distance`, `squared_distance_on_map` | distanza al quadrato tra le due frasi, con tutti i 1024 numeri e con i due della mappa |
| `circular`, `jobs_in_a_circle` | 1 se qualche attesa gira in tondo, e quanti lavori non possono mai partire per questo |
| `readable_waits` | quante delle attese vere sono tra i lavori che si potevano leggere |
| `first_request`, `second_request` | le due frasi della coppia |
| `request`, `reading`, `answer` | cosa è stato chiesto, cosa il modello ha letto prima, cosa ha risposto |

## Le risposte del modello

In `experiments/`, un oggetto JSON per riga nella forma `[domanda, risposta]`:

- `answers.jsonl`: prove 5-8, 10 e 11. La domanda contiene modello, istruzioni, richiesta e seme casuale.
- `link_answers.jsonl`: prova 9. La domanda è la richiesta completa inviata a Ollama. Contiene anche le risposte date durante la messa a punto, che non entrano nei risultati.

## Da sapere

- Lavori, frasi, clienti e indirizzi (come `anna.rossi@posta.it`) sono **inventati**: non ci sono dati di persone o aziende reali.
- Le risposte sono scritte da `qwen3.5:4b` e `qwen3.5:9b`, i vettori delle frasi da `bge-m3`, entrambi in Ollama.
- In alcune prove le richieste al modello sono state riscritte durante la messa a punto, prima del confronto finale e in modo uguale per tutti i sistemi. Cosa è stato corretto è in RISULTATI.md, "Risultati corretti strada facendo".
