# Prestazioni e backend

Misure del 3 dicembre 2026 su Raspberry Pi 4 (4 core Cortex-A72, 1,5 GHz), Python 3.14,
NumPy 2.5, Numba 0.68. Configurazione: la ricetta con la membrana (guadagno 18, α 0,35,
1 livello, solo Hebb), `run.weight_stats_every = 100`. Script: `bench.py` in
`docs/esperimenti/2026-12-03-velocita/`.

## Dove va il tempo (NumPy)

Profilo di un ciclo a 32³ (55 ms): ~70% legge di Hebb e applicazione di Δw, ~10%
lettura dei presinaptici, ~9% misure registrate, il resto attivazione e soglia. Ogni
operazione vettoriale rilegge e riscrive l'intero array dei pesi (26 × neuroni float):
sul Pi ogni passata costa ~3 ms a 32³ qualunque cosa calcoli. Il backend NumPy è
quindi **limitato dalla banda di memoria**. Riscrivere Hebb "in place" con buffer
preallocati (stesse operazioni, risultati identici bit per bit) non ha dato alcun
guadagno ed è stato scartato.

## Backend

`run.backend`:

- `"numpy"` (default): implementazione di riferimento, deterministica bit per bit tra
  versioni, supporta tutte le leggi.
- `"numba"`: un ciclo completo in un kernel compilato (`autcell/numba_backend.py`). Per
  ogni piano di neuroni legge i presinaptici, calcola ingresso, membrana, attivazione,
  soglia, contatori, apoptosi e aggiorna i pesi con Hebb: i pesi si leggono due volte e
  si scrivono una, a blocchi contigui. Parallelo sui piani. Richiede
  `pip install -e '.[fast]'` (Numba ha versioni per Linux ARM e x86, macOS Apple
  Silicon e Intel, Windows).
  - **Non identico bit per bit** al backend NumPy (ordine delle somme, calcoli
    intermedi in float64): un ciclo coincide entro 2·10⁻⁵ (2·10⁻³ in modalità
    frequenza), poi in una dinamica caotica le traiettorie divergono. Le statistiche
    coincidono: sulla rete migliore del giro 4 con 3 semi, punteggio EEG
    1,000/0,887/0,940 con Numba contro 1,000/0,883/0,912 con NumPy, β e attività media
    quasi uguali.
  - Non supporta Kandel e retrodiffusione (errore esplicito: usare NumPy).
  - Numero di thread: variabile d'ambiente `NUMBA_NUM_THREADS`. Con più simulazioni in
    parallelo (`multiprocessing`) impostarla a 1.
  - La prima esecuzione compila il kernel (~10–20 s); poi resta in cache in
    `__pycache__`.

## Misure (ms per ciclo)

| lato | neuroni | NumPy, prima | NumPy, ora | Numba, 1 thread | Numba, 4 thread |
|---|---|---|---|---|---|
| 16 | 4.096 | 10,5 | 8,8 | 5,1 | 1,6 |
| 32 | 32.768 | 52 | 50 | 35 | 10 |
| 48 | 110.592 | 178 | 172 | 111 | 33 |
| 64 | 262.144 | 499 | 472 | — | 67 |

"Prima" è il branch `claude/membrana`, "ora" il passo 1 (presinaptici con alone e
`weight_stats_every`), sempre in NumPy. Numba a 1 thread è stato misurato con
`weight_stats_every = 1` (le misure registrate pesano di più, vedi sotto).

- Numba con 4 thread: **5–7 volte** più veloce di NumPy (5× a 32³, 7× a 64³).
- Il lato 32 (potenza di 2) era patologico in una prima versione del kernel che
  procedeva "per neurone": le 26 sinapsi di un neurone distano esattamente una griglia
  (128 KB) e si scontrano nella cache a 2 vie del Cortex-A72 (176 ms/ciclo). Procedere
  "per piano e per sinapsi" legge memoria contigua e risolve.
- Per molte simulazioni in parallelo (algoritmo genetico): 4 processi × 1 thread a 32³
  danno ~34 ms/ciclo ciascuno, cioè circa lo stesso throughput di 1 processo × 4 thread.
- Le misure registrate a ogni ciclo pesano: con Numba a 32³ si passa da 10 a 15 ms/ciclo
  con `weight_stats_every = 1`. Per run lunghi conviene `weight_stats_every` ≥ 100.

## Misure su Mac Apple M1

Misure del 3 dicembre 2026 su Mac Apple M1 (8 core: 4 di prestazione e 4 di efficienza,
16 GB), Python 3.13 di Homebrew, NumPy 2.5, Numba 0.68. Stessa configurazione e stesso
script (`bench.py` con `BENCH=stats`). Tra parentesi il Raspberry Pi 4 della tabella
sopra.

| lato | NumPy | Numba, 1 thread | Numba, 4 thread | Numba, 8 thread |
|---|---|---|---|---|
| 16 | 0,62 (8,8) | 0,50 | 0,21 (1,6) | 0,23 |
| 32 | 6,4 (50) | 3,7 | 1,11 (10) | 1,11 |
| 48 | 22,8 (172) | 14,6 | 3,6 (33) | 3,5 |
| 64 | 58,7 (472) | 29,3 | 8,4 (67) | 8,25 |

- L'M1 è **8–9 volte più veloce** del Pi 4 con entrambi i backend.
- Numba con 4 thread è 6–7 volte più veloce di NumPy, come sul Pi.
- Da 4 a 8 thread non si guadagna nulla: i core in più sono di efficienza e il kernel è
  limitato dalla banda di memoria (~30 M neuroni·ciclo/s da 32³ in su).
- Molte simulazioni in parallelo (algoritmo genetico), 32³, Numba a 1 thread per
  processo:

  | configurazione | ms/ciclo per processo | throughput totale |
  |---|---|---|
  | 1 processo × 4 thread | 1,11 | ~900 cicli/s |
  | 4 processi × 1 thread | ~4,2 | ~960 cicli/s |
  | 8 processi × 1 thread | 6,1–8,8 | ~1.150 cicli/s |

  Per il GA sull'M1 conviene quindi usare 8 processi con `NUMBA_NUM_THREADS=1`.

## Ottimizzazioni ancora possibili

- Calcolare |w| medio dentro il kernel (gratis, i pesi sono già in cache).
- Backend MLX sulla GPU del Mac (solo Apple Silicon, previsto dal piano originale).
- Kandel e retrodiffusione nel kernel Numba.
