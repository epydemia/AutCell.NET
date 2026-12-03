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

## Ottimizzazioni ancora possibili

- Calcolare |w| medio dentro il kernel (gratis, i pesi sono già in cache).
- Backend MLX sulla GPU del Mac (solo Apple Silicon, previsto dal piano originale).
- Kandel e retrodiffusione nel kernel Numba.
