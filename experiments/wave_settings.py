"""
Il campo perde contro i messaggi solo perché l'onda è regolata male?

Nelle prove 8 e 10 l'onda delle notizie ha sempre gli stessi due numeri: quanto si allarga
(math: D = 0.1) e quanto in fretta si rafforza (math: ρ = 0.7). Qui si cambiano.

Prima si guarda l'onda da sola, senza agenti: quanti passi ci mette a coprire la griglia, e
quando si rompe. Si rompe in due modi:
    oscilla           succede se 8 D + ρ supera 2. Qui λ non conta, perché `news_climb`
                      compensa lo sbiadire
    sale da sola      spinta troppo forte, supera il gradino e comincia a salire verso il
                      successivo: una notizia che nessuno ha dato. Succede anche prima

Poi si rifanno le prove 8 (perdita zero) e 10 con le onde di WAVES, scelte guardando solo
l'onda da sola e non i progetti: quella usata finora, alcune più lente o più larghe e le
più veloci tra quelle che non si rompono, nemmeno perdendo metà delle comunicazioni.

Criterio, deciso prima di vedere i numeri. Il risultato dipendeva dalla regolazione se
almeno un'onda, a parità di durata e perdita, finisce tanti progetti quanti un rivale
(messaggi ripetuti o passaparola) e costa meno di lui in chiamate o in tempo, oltre il
margine, senza costare di più nell'altra misura. Provare molte onde e tenere la migliore
favorisce il campo: se una ci riesce va riprovata su altri 100 progetti; se non ci riesce
nessuna, la risposta è ancora più sicura.

Aggiunto dopo i primi numeri: nei progetti veri le due onde più veloci ogni tanto si rompono
lo stesso, e una notizia continua a salire da sola: la prova dell'onda da sola è necessaria
ma non basta. Per questo c'è anche l'onda "spread 0.12", scelta tra quattro guardando solo
se 40 progetti finivano, non quanto costavano; e un progetto si ferma dopo PATIENCE durate
di un lavoro.

Dalla radice del progetto:
    python -m experiments.wave_settings                  l'onda da sola, circa un minuto
    python -m experiments.export_data wave_settings      le prove, con Ollama acceso
    python -m experiments.summarize wave_settings
"""

from concurrent.futures import ProcessPoolExecutor  # più onde insieme

import torch  # operazioni di base sui tensori

from cvf_mat import FieldStructure, LatentField, LayerStructure

from .lost_communications import GRID, LossyDynamics  # il campo, con o senza perdite
from .parallel_work import news_climb  # come sale una notizia

RADIUS = 4  # la notizia parte da un quadrato di 9 celle per lato, come nelle prove
DECAY = 0.1  # math: λ

# Per ogni onda: quanto si allarga, quanto si rafforza, sotto quanto una traccia si cancella.
WAVES = {  # math: (D, ρ, soglia)
    "field, spread 0.05, growth 0.35": (0.05, 0.35, 0.02),
    "field, spread 0.10, growth 0.35": (0.10, 0.35, 0.02),
    "field, spread 0.10, growth 0.70": (0.10, 0.70, 0.02),  # quella di tutte le altre prove
    "field, spread 0.20, growth 0.30": (0.20, 0.30, 0.02),
    "field, spread 0.15, growth 0.50": (0.15, 0.50, 0.02),
    "field, spread 0.14, growth 0.80": (0.14, 0.80, 0.02),
    "field, spread 0.16, growth 0.60, fainter traces": (0.16, 0.60, 0.002),
    "field, spread 0.12, growth 0.60, fainter traces": (0.12, 0.60, 0.002),
}
# Con lavori lunghi l'onda pesa meno: si provano solo quella usata e le più veloci che reggono.
LONG_JOB_WAVES = (
    "field, spread 0.10, growth 0.70", "field, spread 0.15, growth 0.50",
    "field, spread 0.12, growth 0.60, fainter traces",
)
PATIENCE = 100  # nella prova 10 nessun progetto finito dal campo ne ha richieste più di 40


def wave_options(name: str) -> dict:
    return dict(zip(("news_spread", "news_growth", "faintest_trace"), WAVES[name]))


# Quanti passi servono perché una notizia arrivi in ogni cella, oppure come si rompe l'onda.
# Prova i gradini 1, 2 e 3 uno dopo l'altro, e dopo ognuno aspetta per vedere se resta fermo.
@torch.no_grad()
def steps_to_cover(
    spread: float,  # math: D
    growth: float,  # math: ρ
    faintest_trace: float,
    loss: float,
    seed: int = 0,
) -> int | str:
    structure = FieldStructure((LayerStructure("finished", 1, diffusion_rate=spread),), size=(GRID, GRID))
    field, dynamics = LatentField(structure), LossyDynamics(structure, DECAY, loss, seed)
    square = torch.arange(-RADIUS, RADIUS + 1) % GRID
    slowest = 0
    for level in (1, 2, 3):
        field.state[0, 0][square[:, None], square[None, :]] = level
        covered = None
        for step in range(1, 500):
            dynamics.step(field, time_step=1.0, source=news_climb(field.state, growth, faintest_trace, DECAY))
            if field.state.round().max() > level:
                return "sale da sola"
            if covered is None and (field.state.round() == level).all():
                covered = step
            if covered and step > covered + 200:
                break
        if covered is None:
            return "si ferma"
        if (field.state - level).abs().max() > 0.05:
            return "oscilla"
        slowest = max(slowest, covered)
    return slowest


# Con le perdite si ripete più volte: basta che l'onda si rompa una volta.
def describe(wave: tuple[float, float, float]) -> tuple[int | str, int | str]:
    torch.set_num_threads(1)
    with_losses = [steps_to_cover(*wave, loss=0.5, seed=seed) for seed in range(6)]
    broken = [result for result in with_losses if isinstance(result, str)]
    return steps_to_cover(*wave, loss=0.0), broken[0] if broken else max(with_losses)


def main() -> None:
    waves = [
        (spread, growth, faintest_trace)
        for faintest_trace in (0.02, 0.002) for spread in (0.05, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20)
        for growth in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
    ]
    waves += [wave for wave in WAVES.values() if wave not in waves]
    print("Passi per coprire la griglia. Una notizia che avanza di una cella a passo ce ne mette 24.")
    print(f"{'D':>6}{'ρ':>6}{'soglia':>8}{'8D+ρ':>7}{'senza perdite':>16}{'metà perse':>16}")
    with ProcessPoolExecutor(max_workers=10) as processes:
        for (spread, growth, faintest), (without, with_losses) in zip(waves, processes.map(describe, waves)):
            print(f"{spread:>6.2f}{growth:>6.2f}{faintest:>8.3f}{8 * spread + growth:>7.2f}{without:>16}{with_losses:>16}")


if __name__ == "__main__":
    main()
