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

Lo stesso numero di progetto indica lo stesso progetto per tutti i sistemi dello stesso caso: i confronti vanno fatti riga contro riga.

In `parallel.csv`, `direct messages` recapita ogni messaggio dopo un passo del campo, `direct messages, 30 steps late` dopo 30.

## Le colonne

**Il caso**

| Colonna | Significato |
|---|---|
| `system` | il sistema, o il modo di fare, messo alla prova |
| `project` | il numero del progetto, che è anche il seme casuale; in `hidden_links` la posizione dentro il gruppo |
| `mix` | in `hidden_links`, il gruppo di progetti mescolati |
| `jobs` | quanti lavori ci sono insieme |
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
| `experiences_read`, `experiences_useful` | esperienze lette in tutto, e quante erano utili |
| `true_waits`, `missing_waits`, `useless_waits` | attese vere, dimenticate e aggiunte senza motivo |
| `right` | 1 se la risposta supera il controllo del lavoro |
| `kind`, `topic`, `job`, `repeat` | tipo, argomento e numero del lavoro, e numero della ripetizione |
| `request`, `reading`, `answer` | cosa è stato chiesto, cosa il modello ha letto prima, cosa ha risposto |

## Le risposte del modello

In `experiments/`, un oggetto JSON per riga nella forma `[domanda, risposta]`:

- `answers.jsonl`: prove 5-8. La domanda contiene modello, istruzioni, richiesta e seme casuale.
- `link_answers.jsonl`: prova 9. La domanda è la richiesta completa inviata a Ollama. Contiene anche le risposte date durante la messa a punto, che non entrano nei risultati.

## Da sapere

- Lavori, frasi, clienti e indirizzi (come `anna.rossi@posta.it`) sono **inventati**: non ci sono dati di persone o aziende reali.
- Le risposte sono scritte da `qwen3.5:4b` e `qwen3.5:9b`, i vettori delle frasi da `bge-m3`, entrambi in Ollama.
- In alcune prove le richieste al modello sono state riscritte durante la messa a punto, prima del confronto finale e in modo uguale per tutti i sistemi. Cosa è stato corretto è in RISULTATI.md, "Risultati corretti strada facendo".
