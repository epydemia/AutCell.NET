# Sweep evolutivo con fitness "EEG", 2 dicembre 2026

Versione: `f92ff76` (branch `claude/keen-fermi-6c1ri5`), backend NumPy, Raspberry Pi 4, fitness `eegscore.py`. *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Seguito di [`../2026-12-02-sweep-griglia`](../2026-12-02-sweep-griglia/README.md).
Invece di una griglia fissa, un algoritmo genetico cerca le configurazioni la cui
attività globale somiglia di più a un EEG umano a riposo.

## Impostazione

- Rete 16×16×16, 1 livello, seme 0; 2.500 cicli per individuo, misure sugli ultimi
  2.000. Le reti congelate vengono fermate in anticipo, come nello sweep a griglia
  (dal ciclo 300, variabilità < 10⁻³ negli ultimi 200 cicli).
- **Genoma** (12 geni): `gain` 1,5–10, `slope` 1,5–8, frazione inibitoria
  0,30–0,75, `refractory` 1,5–6, `weight_mean` 0,2–0,9, `weight_spread` 0,1–0,9,
  `hebb.forget` 0,1–1, `hebb.rate` 0,001–0,05 (scala log), Kandel sì/no,
  retrodiffusione sì/no, `retro.decay` 1,1–5, modalità ampiezza/frequenza.
- **Popolazione** di 12 per 8 generazioni: 2 élite invariate, 8 figli dai 4 migliori
  (ogni gene preso da un genitore o, per i geni continui, una miscela casuale dei due;
  poi mutazione gaussiana con probabilità 0,3 per gene, 10% dell'intervallo), 2
  immigrati casuali. Generazione 0: le 8 reti vive dello sweep a griglia più 4
  individui casuali. 82 valutazioni in tutto, circa 50 minuti su Raspberry Pi 4.
- **Fitness** (`eegscore.py`, 0–1), dallo spettro di Welch tra 0,004 e 0,3 cicli⁻¹:
  - 35% fondo aperiodico 1/f^β (fit robusto, come FOOOF), obiettivo β tra 1 e 2;
  - 30% altezza del picco sopra il fondo, obiettivo tra 0,3 e 1 unità log10;
  - 20% "burst": variabilità dell'inviluppo del ritmo dominante, obiettivo 0,3–0,7;
  - 15% entropia spettrale normalizzata, obiettivo ≥ 0,85.

  Ogni termine vale 1 dentro l'intervallo e cala come una gaussiana fuori. Le reti
  piatte o congelate prendono 0. Sulle reti vive dello sweep a griglia il punteggio va
  da 0,21 a 0,60, e la migliore (guadagno 6, pendenza 2,5, inibizione 55%) è quella
  che a occhio sembrava più "EEG".
- File: `ga.py`, `eegscore.py`, `lyap_best.py`, `individui.jsonl` (tutte le
  valutazioni), `migliori.json`, `log.txt`, `evoluzione.png`.

## Risultati

| generazione | migliore | media | vive |
|---|---|---|---|
| 0 | 0,738 | 0,35 | 10/12 |
| 1 | 0,786 | 0,52 | 10/12 |
| 2 | 0,846 | 0,71 | 11/12 |
| 3 | 0,846 | 0,69 | 11/12 |
| 4 | 0,908 | 0,76 | 11/12 |
| 5 | 0,949 | 0,76 | 11/12 |
| 6 | 0,949 | 0,71 | 10/12 |
| 7 | 0,949 | 0,82 | 12/12 |

**Migliore (0,949)**: guadagno 2,78, pendenza 2,45, inibizione 41%, refrattario 1,97,
pesi 0,27 ± 0,66, dimenticanza 0,37, Hebb 0,050, retrodiffusione (decay 3,0),
modalità frequenza; β = 0,40, picco 0,76, entropia 0,92, burst 0,45.

**Profilo comune ai 20 individui con fitness > 0,85:**

- modalità **frequenza** 20/20, **retrodiffusione** 20/20, Kandel 11/20;
- refrattario 1,5–2,4 (mediana 1,97), inibizione 36–47% (mediana 41%);
- peso medio iniziale basso, 0,20–0,31; Hebb veloce, 0,031–0,050;
- decadimento della retrodiffusione 2,9–3,9; guadagno e pendenza molto variabili.

Due geni sono finiti sui limiti dell'intervallo: `hebb.rate` (massimo 0,05) e
`refractory` (minimo 1,5).

![evoluzione](evoluzione.png)

## Valutazione onesta: la fitness è stata "aggirata" in parte

1. **Gli spettri evoluti sono quasi piatti** (rumore quasi bianco, β 0,3–0,5), non
   1/f con β 1–2. La fitness li premia perché il termine di entropia spinge verso uno
   spettro piatto e i termini di picco e burst sono soddisfatti facilmente da un
   segnale rumoroso. Un EEG vero ha **più** potenza alle frequenze lente, non la
   stessa ovunque.
2. **Sono reti fortemente caotiche.** Lyapunov stimato sui 4 migliori:
   **+2,9 … +3,3 per ciclo**, cioè una perturbazione si moltiplica per circa 20 a ogni
   ciclo. La rete dimentica tutto in un ciclo: inutile per un reservoir.
   - Causa probabile: in modalità frequenza l'ingresso è
     `p · cos(2π · p · c + …)`, la cui derivata cresce con `2π · c`, quindi i
     neuroni attivi da molti cicli amplificano enormemente le piccole differenze.
   - Nota tecnica: `autcell lyapunov` (metodo twin su `buf`, `theta`, `w`) **non è
     valido** in modalità frequenza o con la retrodiffusione. Non rinormalizza né
     `conc` né i contatori interi `active_count`, quindi la copia B resta
     permanentemente diversa e la stima esce intorno a +12 per ciclo. In
     `lyap_best.py` ho incluso `conc` e riallineato i contatori a ogni ciclo. I
     contatori divergono raramente (0,02–0,03 neuroni per ciclo), quindi λ ≈ +3 viene
     davvero dalla dinamica continua.
3. **L'attività media sale al 50%** (contro il 30% dello sweep a griglia):
   refrattario circa 2 vuol dire che la soglia omeostatica punta a `0,9 / 2 = 0,45`.

Cosa resta utile:
- modalità frequenza e retrodiffusione **rompono il ritmo unico** di 10 cicli e
  allargano lo spettro;
- l'algoritmo genetico funziona ed è veloce: da 0,35 a 0,82 di media in 8
  generazioni.

## Prossimo giro (proposta)

- Fitness corretta: togliere il premio all'entropia "piatta" e chiedere un'entropia
  intermedia; pesare di più β; **vincolare il caos** (λ tra 0 e circa 0,2, calcolato
  con il metodo corretto) o, meglio, misurare direttamente la memoria (memory
  capacity con ingresso e readout lineare).
- Allargare gli intervalli di `hebb.rate` e `refractory`.
- Run più lunghi (circa 5.000 cicli) per vedere le frequenze lente, dove un EEG ha la
  maggior parte della potenza.
- Sistemare `autcell lyapunov` nel pacchetto: includere `conc` e riallineare i
  contatori.
