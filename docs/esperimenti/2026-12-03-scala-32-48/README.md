# Le migliori reti su griglie più grandi (32³ e 48³), 3 dicembre 2026

Versione: `f92ff76` (branch `claude/keen-fermi-6c1ri5`), backend NumPy, Raspberry Pi 4, fitness `eegscore3.py` (nella cartella del giro 3). *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Seguito di [`../2026-12-03-evolutivo-eeg-giro3`](../2026-12-03-evolutivo-eeg-giro3/README.md).
Prima di cambiare il modello ([proposta](../../proposte/2026-12-03-processi-lenti.md)) le
5 migliori reti del giro 3, trovate a lato 16 (4.096 neuroni), sono state rifatte a lato
32 (32.768) e 48 (110.592). Domanda: il caos debole scala, si spegne o esplode?

## Impostazione

- Stessi parametri delle reti del giro 3, stessa fitness v3 (`eegscore3.py`), 4.000
  cicli, primi 500 scartati, λ con il metodo corretto (400 cicli gemelli).
- Oltre al segnale globale, due **"elettrodi"**: media dell'attività in una sfera di
  raggio 3 (113 neuroni) e 6 (~900) al centro della rete.
- `big.py`, `plot_big.py`; tempi misurati con `bench_side.py`.

## Costo sul Raspberry Pi 4 (modalità ampiezza, un processo)

| lato | neuroni | ms/ciclo | 4.000 cicli | RAM |
|---|---|---|---|---|
| 16 | 4.096 | 10 | 0,7 min | 42 MB |
| 24 | 13.824 | 22 | 1,5 min | 52 MB |
| 32 | 32.768 | 56 | 3,7 min | 65 MB |
| 40 | 64.000 | 98 | 6,5 min | 91 MB |
| 48 | 110.592 | 198 | 13 min | 133 MB |
| 64 | 262.144 | 553 | 37 min | 261 MB |

La modalità frequenza costa circa 4 volte di più. Con 4 processi in parallelo ogni rete
48³ ha richiesto 60–100 minuti invece di ~15: a quella dimensione il limite è la banda
di memoria, non la CPU. La RAM non è un problema.

## Risultati

![scala](scala_lyapunov.png)

| rete | lato 16: λ / EEG | lato 32: λ / EEG | lato 48: λ / EEG |
|---|---|---|---|
| #1 guadagno 6, inibizione 65% | +0,12 / 0,55 | +0,17 / 0,40 | +0,27 / 0,30 |
| #2 guadagno 3,6, inibizione 42% | +0,15 / 0,55 | +0,56 / 0,55 | +0,71 / 0,55 |
| #3 guadagno 3,6, inibizione 43%, retro | +0,12 / 0,55 | +0,44 / 0,55 | +0,63 / 0,53 |
| #4 guadagno 5,5, inibizione 56%, Kandel | +0,15 / 0,55 | +0,28 / 0,55 | +0,52 / 0,52 |
| #5 guadagno 3,6, inibizione 42% | +0,07 / 0,55 | +0,40 / 0,50 | +0,57 / 0,52 |

(EEG = punteggio v3 del segnale globale senza il cancello sul caos.)

- **Il caos cresce con la dimensione** per tutte le reti; nessuna muore o si congela.
  Ipotesi: più neuroni significano più sottoregioni che amplificano le perturbazioni in
  modo indipendente. Le reti trovate "al bordo del caos" a lato 16 non lo sono più a 32.
- **Più inibizione, meno crescita**: la rete al 65% resta quasi nel caos debole (0,27 a
  48), quelle al 42% arrivano a 0,6–0,7. La rete al 65% però perde somiglianza EEG
  (più alternanze ciclo per ciclo: potenza sopra 0,3 cicli⁻¹ dal 15% al 20%).
- **Attività collettiva**: il coefficiente di variazione del segnale globale passa ad
  esempio da 7,5% (16³) a 2,6% (48³) per la #2. Con neuroni indipendenti scenderebbe di
  √27 ≈ 5 volte, a 1,4%: c'è quindi una parte coordinata su tutta la rete.
- **β resta negativo** (da −1,2 a −1,7 sul globale) a tutte le dimensioni: la scala da
  sola non porta lo spettro 1/f.
- **Elettrodi**: hanno fluttuazioni molto più grandi (CV 10–60%) ma sono dominati da un
  ritmo quasi regolare di periodo 5–8 cicli (picchi a 0,12–0,19 cicli⁻¹). Il β = −0,46
  dell'elettrodo r6 della rete #1 a lato 32 *non* è un 1/f: fondo piatto più picchi forti,
  con un po' di potenza alle frequenze bassissime (`elettrodi_rete1_32.png`).

![elettrodi](elettrodi_rete1_32.png)

## Conclusioni

1. Il caos debole **non è invariante di scala**: per lavorare a 32³ o più bisogna
   ritarare inibizione e guadagno (più inibizione o meno guadagno), o cercare con il GA
   direttamente alla dimensione finale (a 32³ circa 20–25 minuti a rete con 4 in
   parallelo, quindi un giro di 8 generazioni da 12 richiede circa 10 ore).
2. La mancanza di 1/f non dipende dalla dimensione né dal punto di misura: rafforza
   l'ipotesi che servano processi lenti nel modello
   ([proposta](../../proposte/2026-12-03-processi-lenti.md)).
