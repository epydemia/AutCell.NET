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
- `"mlx"`: il ciclo sulla GPU dei Mac Apple Silicon (`autcell/mlx_backend.py`,
  `pip install -e '.[gpu]'`); vedi "Backend MLX" sotto.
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

## Backend MLX (GPU del Mac)

Aggiunto il 6 dicembre 2026 (`autcell/mlx_backend.py`). Il ciclo è scritto come
operazioni vettoriali su tutta la rete e compilato con `mx.compile`, che le fonde in
pochi kernel Metal; i presinaptici si leggono con un'unica `take` indicizzata sul buffer
dei ritardi. Tutto in `float32` (Metal non ha `float64`).

- **Stato condiviso senza copie**: dopo ogni ciclo i campi di `sim.state` sono viste
  NumPy degli array MLX (memoria unificata). Leggerli non costa nulla, le modifiche sul
  posto arrivano al ciclo successivo, un campo sostituito viene ricaricato.
- **Correttezza**: `tests/test_mlx_backend.py` (gli stessi casi del backend Numba, più
  modifiche dello stato e λ con i gemelli), più i ritardi e la soglia con η e λ. Sulla
  CPU del Pi tutti passano: un ciclo coincide con NumPy entro 2·10⁻⁵.
- **Sulla CPU del Pi** (`mlx[cpu]`, 1 thread, con il Pi già occupato da un esperimento):
  16³ 10,3 ms/ciclo contro 4,9 di Numba e 13,4 di NumPy; 32³ 62 contro 33 e 104. Più
  veloce di NumPy, circa due volte più lento di Numba (che fa tutto in un solo
  passaggio sulla memoria). Sul Pi resta Numba.
- **Sulla GPU dell'M1** (misurato il 6 dicembre 2026, commit `13c9afa`, branch
  `claude/mlx`; Mac M1 dell'elenco in `CLAUDE.md`, MLX 0,32.5; tutti i 132 test passano
  anche sulla GPU). Una simulazione alla volta, ricetta della membrana,
  `weight_stats_every = 100`, ms/ciclo:

  | lato | NumPy | Numba 4 thread | MLX (GPU) |
  |---|---|---|---|
  | 16³ | 0,71 | **0,22** | 0,48 |
  | 32³ | 6,46 | **1,11** | 1,22 |
  | 48³ | 23,0 | 3,84 | **3,08** |
  | 64³ | 55,2 | 8,48 | **6,77** |

  A 16³ pesa il costo fisso di ogni ciclo (lancio dei kernel, sincronizzazione): MLX è
  due volte più lento di Numba. A 32³ sono pari, da 48³ MLX guadagna circa il 20%.

  **Più processi in parallelo** a 32³ (`parallelo.py`, 3.000 cicli per processo;
  throughput = somma di 1000/ms dei processi):

  | configurazione | cicli/s totali |
  |---|---|
  | Numba, 1 processo × 4 thread | ~800 |
  | MLX, 2 processi | ~1.160 |
  | Numba, 8 processi × 1 thread | ~1.270 |
  | MLX, 4 processi | ~1.320 |
  | **3 processi MLX + 5 processi Numba × 1 thread** | **~1.930** |

  Da sola la GPU vale circa quanto gli 8 core con Numba; il guadagno vero viene dall'usarle
  **insieme** (+50% rispetto al miglior GA finora). Per sfruttarlo i lavoratori del GA
  devono poter usare backend diversi. Attenzione: MLX (float32) e Numba non sono identici
  bit per bit, solo statisticamente: valutare ogni individuo sempre con lo stesso backend,
  o accettare la differenza esplicitamente.

Misura sul Mac:

```
pip install -e '.[gpu]'
python -m pytest -q tests/test_mlx_backend.py     # correttezza sulla GPU
cd docs/esperimenti/2026-12-03-velocita
REPO=$PWD/../../.. BENCH=stats python bench.py mlx 16 32 48 64 96
REPO=$PWD/../../.. BENCH=stats NUMBA_NUM_THREADS=4 python bench.py numba 16 32 48 64 96
```

### Più reti insieme: `BatchSimulation` (`autcell/mlx_batch.py`)

A 16³ sulla GPU il costo fisso di ogni ciclo pesa quanto il calcolo. Due rimedi, nella
classe `BatchSimulation`:

1. **batch**: B reti con la stessa griglia avanzano insieme, un'unica chiamata per ciclo.
   Ogni rete ha la sua configurazione (seme, guadagno, pendenza, α anche eterogeneo, η,
   λ, Hebb, apoptosi...): i parametri numerici sono vettori di lunghezza B, quindi una
   sola funzione compilata serve a un'intera generazione del GA. Devono coincidere solo
   le scelte strutturali: griglia, livelli, bordi, ritardi, modalità, regola della
   soglia, Hebb acceso e `every`, `preserve_sign`, apoptosi accesa.
2. **più cicli per chiamata**: `run(T, U, masks, amps, pick=..., quiet=..., chunk=64)`
   esegue i cicli a blocchi senza sincronizzare. L'ingresso `Σ_c amps·U[t,c]·maschera_c`
   (come `drive_channels`) si calcola sulla GPU e tornano a NumPy solo le attività dei
   neuroni letti (B × T × n), la media dei neuroni senza ingresso (il segnale EEG) e
   l'attività media di ogni rete. Ingressi e maschere possono essere uguali per tutte le
   reti o diversi per rete.

`tests/test_batch.py` confronta ogni rete del batch con la sua simulazione NumPy:
batch con parametri misti, tutte le strutture, ingresso a canali contro `drive_channels`.
Sulla CPU del Pi (`mlx[cpu]`, con l'esperimento 25 in corso) il batch non guadagna
(16³: 105 reti·cicli/s con B 1, 141 con B 4, 92 con B 16): la CPU resta limitata dalla
banda. Il guadagno atteso è sulla GPU. Misura sul Mac (reti·cicli/s = cicli/s di tutte le
reti sommate, da confrontare con i cicli/s totali di `parallelo.py`):

```
cd docs/esperimenti/2026-12-03-velocita
REPO=$PWD/../../.. python batch.py 16           # B = 1 2 4 8 16 32 64, chunk 1 e 64
REPO=$PWD/../../.. python batch.py 32 1 2 4 8
for i in 1 2 3 4 5 6 7 8; do NUMBA_NUM_THREADS=1 python parallelo.py numba 16 20000 & done; wait
```

**Misure sul Mac M1** (6 dicembre 2026, commit `efe5d6a`, branch `claude/mlx`; Mac M1
dell'elenco in `CLAUDE.md`, MLX 0.32.5; 143 test passati sulla GPU). `batch.py`,
640 cicli per misura, reti·cicli/s:

| B | 16³ chunk 1 | 16³ chunk 64 | 32³ chunk 1 | 32³ chunk 64 |
|---|---|---|---|---|
| 1 | 1.736 | 7.219 | 636 | 1.166 |
| 2 | 2.627 | 9.556 | 750 | 1.343 |
| 4 | 4.482 | 10.191 | 894 | 1.508 |
| 8 | 5.285 | 11.101 | 1.140 | 1.546 |
| 16 | 5.541 | 10.582 | 1.279 | 1.399 |
| 32 | 6.475 | 10.954 | | |
| 64 | 8.413 | 11.209 | | |

- **Conta più il chunk del batch.** Con una rete sola e chunk 64 MLX ora batte Numba con
  4 thread anche sulle reti piccole: 16³ 0,14 ms/ciclo contro 0,22; 32³ 0,86 contro 1,11.
- **Il batch satura presto**: oltre B ≈ 8 (16³) o B 4–8 (32³) la GPU è piena. Massimo
  ~11.000 reti·cicli/s a 16³ e ~1.550 a 32³, circa +20% rispetto a 8 processi Numba ×
  1 thread (9.100 a 16³ con `parallelo.py`, 20.000 cicli; 1.270 a 32³).
- **GPU e CPU insieme** (un processo `batch.py` con chunk 64 più 5 processi Numba × 1
  thread nello stesso momento):

  | lato | batch MLX | 5 Numba | totale | contro 8 Numba |
  |---|---|---|---|---|
  | 16³ (B 8) | 9.856 | 7.375 | **~17.200** | ×1,9 |
  | 32³ (B 4) | 1.384 | 857 | **~2.240** | ×1,75 |

  Limiti della misura: le due parti non si sovrappongono del tutto (`batch.py` misura
  prima chunk 1 e poi chunk 64, Numba gira per tutto il tempo), quindi il totale reale
  può essere un po' più basso; `batch.py` simula un compito vero (2 canali, 500 neuroni
  letti), `parallelo.py` una rete senza ingresso, a sfavore di MLX.
- **Per i GA e le batterie**: una generazione (o i semi di una rete) dentro una
  `BatchSimulation` con chunk 64, più 4–5 processi Numba × 1 thread per gli altri
  individui. MLX e Numba non sono identici bit per bit: tenere ogni individuo sullo
  stesso backend per tutta la valutazione.

## Backend JAX (GPU Nvidia): `autcell/jax_batch.py`

La stessa `BatchSimulation` di MLX, scritta con [JAX](https://github.com/jax-ml/jax) per
le GPU Nvidia (gira anche sulla CPU, così i test si fanno sul Pi). Stessa interfaccia
(`step`, `run`, `state`), stessi test (`tests/test_batch.py`, parametrizzati su `mlx` e
`jax`). Differenze:

- un blocco di `chunk` cicli è un `jax.lax.scan`, cioè **un'unica chiamata compilata**
  sulla GPU (con MLX i cicli si accodano senza sincronizzare, ma restano chiamate
  separate);
- la GPU Nvidia ha la sua memoria, separata dalla RAM: lo stato resta sempre sulla GPU
  (la memoria dello stato vecchio si riusa, `donate_argnums`) e torna alla CPU solo con
  `state(b)`; per questo non c'è un backend a una rete come `MLXStepper`, che ogni ciclo
  dà lo stato a NumPy;
- la corrente d'ingresso si calcola con `precision=HIGHEST`, per evitare il TF32 delle
  GPU recenti.

**Sulla CPU del Pi** (6 dicembre 2026, commit `1cde5be`, Pi libero; `jax` 0.12.1,
`mlx[cpu]` 0.32.5, Numba 0.68.1). Script `confronto_cpu.py`, nelle condizioni di un
compito vero: ingresso a 2 canali, 500 neuroni letti, media dei neuroni senza ingresso.
Numba con `Simulation` + `drive_channels`, come negli esperimenti; JAX e MLX con
`BatchSimulation.run`, 64 cicli per chiamata. ms per ciclo di rete:

| configurazione | 16³ | 32³ |
|---|---|---|
| 1 core (`taskset -c 0`), Numba | 4,80 | 32,1 |
| 1 core, JAX | **3,12** | **17,6** |
| 1 core, MLX | 8,07 | 51,5 |
| tutto il Pi, Numba 4 thread | **1,84** | **10,2** |
| tutto il Pi, JAX (XLA usa da solo i 4 core) | 2,22 | 13,7 |
| 4 processi Numba, uno per core | 5,2–5,9 (**~740 cicli/s**) | 34 (**~117 cicli/s**) |
| 4 processi JAX, uno per core | 6,6–6,8 (~600 cicli/s) | 63–65 (~63 cicli/s) |

Su un core solo JAX è 1,5–1,8 volte più veloce di Numba: fa tutto il blocco di cicli in
codice compilato, mentre con Numba ogni ciclo passa da Python (corrente d'ingresso in
NumPy, `Recorder`). Ma con tutti i core occupati, il caso degli esperimenti, il vantaggio
sparisce: la banda di memoria condivisa limita tutti, e JAX muove più dati per ciclo
(buffer intermedi). **Sul Pi resta Numba** (più processi × 1 thread). Una prima misura
fatta con l'esperimento 25 in corso (JAX 11,8 ms su un core già occupato, e 3,0 ms
lasciando a XLA tutti i core) era falsata dal carico.

**Su GPU Nvidia, Kaggle** (misura di Daniele, 9 dicembre 2026). Due GPU T4 (l'offerta
"GPU T4 × 2" di Kaggle; versione del pacchetto e di JAX non registrate), un
processo `batch.py jax 32 1 4 8` per GPU con `BATCH_T=3200`; nelle condizioni di un compito
vero (2 canali d'ingresso, 500 neuroni letti). Le due GPU danno gli stessi numeri al
centesimo: la misura è stabile.

| B | chunk | ms/ciclo del batch | ms/ciclo per rete | reti·cicli/s (una GPU) |
|---|---|---|---|---|
| 1 | 1 | 2,76 | 2,76 | 362 |
| 1 | 64 | **0,150** | **0,150** | **6.650** |
| 4 | 1 | 3,39 | 0,85 | 1.180 |
| 4 | 64 | 0,833 | 0,208 | 4.800 |
| 8 | 1 | 3,87 | 0,48 | 2.070 |
| 8 | 64 | 1,30 | 0,163 | 6.150 |

Che cosa dicono:

- **Il chunk è indispensabile.** Con chunk 1 ogni ciclo paga ~2,7 ms di lancio e
  sincronizzazione fra CPU e GPU (Python, trasferimento delle letture): 18 volte più lento
  di chunk 64. Con `lax.scan` su 64 cicli il costo fisso sparisce.
- **Una rete 32³ da sola è velocissima**: 0,150 ms/ciclo, 7 volte Numba con 4 thread
  sull'M1 (1,11 ms) e 5,7 volte MLX sull'M1 con chunk 64 (0,86 ms).
- **Il batch non aiuta, anzi.** Con chunk 64 il tempo per rete sale da 0,150 (B 1) a 0,208
  (B 4) e 0,163 (B 8): il throughput totale non cresce. Non è la banda: una rete 32³ muove
  circa 11 MB per ciclo, cioè ~77 GB/s a 0,150 ms, un quarto dei ~320 GB/s di una T4. Più
  probabilmente il batch rende meno efficienti la lettura indicizzata dei presinaptici
  (`take` su B × L·N) o la fusione dei kernel dentro lo `scan`; B 4 peggio di B 8 indica
  scelte diverse del compilatore XLA. Da capire prima di usare il batch su Nvidia.
- **Conviene una rete per GPU, B 1 e chunk 64**: con le due GPU ~13.200 reti·cicli/s a 32³.
  Confronti a 32³: ×8,5 sul miglior batch MLX dell'M1 (~1.550), ×5,9 su M1 con GPU e CPU
  insieme (~2.240), ×10 su 8 processi Numba dell'M1 (~1.270), ×110 sul Pi (4 processi Numba,
  ~117). Una batteria della baseline 5 (~104.000 cicli per seme) durerebbe ~16 secondi per
  seme su una GPU, contro ~8 minuti su MLX a una rete.

**Seconda serie su Kaggle** (9 dicembre, due T4, notebook `colab_jax.ipynb` da master
`9ebc51e`, JAX 0.11.1), 32³:

*Baseline nuove*, un processo, `BATCH_T=3200`, ms/ciclo del batch (reti·cicli/s):

| B | baseline 4, chunk 64 | baseline 4, chunk 256 | baseline 5, chunk 64 | baseline 5, chunk 256 |
|---|---|---|---|---|
| 1 | **0,197** (5.080) | 0,365 (2.740) | **0,240** (4.170) | 0,392 (2.550) |
| 2 | 0,451 (4.440) | 0,650 (3.080) | 0,586 (3.410) | 0,804 (2.490) |
| 4 | 1,03 (3.870) | 1,23 (3.260) | 1,23 (3.250) | 1,44 (2.780) |

*Più processi*, B 1, chunk 64, `BATCH_T=6400`: 4 processi con la ricetta di sempre sulla
stessa GPU fanno 0,42–0,46 ms/ciclo ciascuno, **~9.170 reti·cicli/s in tutto**; la baseline 5
con un processo per GPU 0,235 ms su ciascuna, **~8.540 con le due T4**.

Che cosa dicono:

- **A 32³ il batch non usa la capacità libera della GPU.** Quattro processi con B 1 sulla
  stessa T4 fanno ×1,38 rispetto a un processo solo (9.170 contro 6.650) e ×1,9 rispetto a un
  processo con B 4 (4.800). Con le baseline nuove il batch peggiora ancora: baseline 5 da
  0,240 ms per rete (B 1) a 0,29 (B 2) e 0,31 (B 4). Ma dipende dal lato: vedi sotto.
- **Chunk 256 è peggio di 64** (baseline 4: 0,365 contro 0,197 ms): blocchi più lunghi non
  tolgono altro costo fisso e rallentano lo `scan`, probabilmente per le letture registrate
  (B × chunk × 500) o per il compilatore. Resta chunk 64.
- **Le baseline nuove costano poco di più**: baseline 4 ×1,3 e baseline 5 ×1,6 rispetto alla
  ricetta di sempre (31 sinapsi invece di 26 con le connessioni lontane, buffer dei ritardi
  più lungo con i ritardi eterogenei, mappe per neurone).
- **Baseline 5 su Nvidia**: 4.200–4.300 reti·cicli/s per T4, ~8.540 con due: ×6 sul miglior
  batch MLX dell'M1 per la stessa rete (~710) per GPU, ×12 con due, ×20 su MLX a una rete
  (4,6 ms/ciclo). Una batteria completa di un seme (~104.000 cicli) dura ~24 secondi.
- **A 32³ su Nvidia**: B 1, chunk 64, **più processi per GPU** (con 4 si guadagna ×1,38;
  8 da provare) e un gruppo di processi per ogni GPU (`CUDA_VISIBLE_DEVICES`,
  `XLA_PYTHON_CLIENT_PREALLOCATE=false` per dividere la memoria).

*Per lato*, ricetta di sempre, un processo, `BATCH_T=640` (reti·cicli/s, chunk 1 → 64):

| B | 16³ | 32³ | 64³ |
|---|---|---|---|
| 1 | 425 → 11.590 (0,086 ms) | 409 → 5.960 (0,168 ms) | 239 → 550 (1,82 ms) |
| 4 | 1.560 → 32.020 | 1.250 → 4.730 | 444 → 634 |
| 8 | | | 521 → 641 |
| 16 | 6.140 → 47.510 | 3.190 → 6.340 | |
| 64 | 18.930 → 63.540 | 5.070 → 6.620 | |
| 256 | 39.480 → **68.830** | | |

- **A 16³ il batch funziona benissimo**: da 11.590 (B 1) a 68.830 reti·cicli/s (B 256), ×5,9.
  Una rete 16³ da sola lascia la GPU quasi vuota. Rispetto all'M1 è ×6 sul miglior batch MLX
  (~11.200) e ×7,6 su 8 processi Numba (~9.100): un GA a 16³ con 256 individui per batch
  valuta ~69.000 cicli·rete al secondo su una T4.
- **A 32³ il batch è quasi piatto**: 5.960 con B 1, 4.730 con B 4, 6.620 con B 64 (+11%).
  Una rete 32³ riempie già gran parte della GPU, e i B piccoli pagano qualcosa in più nella
  lettura indicizzata dei presinaptici. Il guadagno dei 4 processi (×1,38) viene piuttosto dal
  sovrapporre il lavoro della CPU (Python, copia delle letture a ogni blocco) al calcolo di
  un altro processo: con un processo solo la GPU resta ferma in quei momenti.
- **A 64³**: 1,82 ms/ciclo con B 1, ×3,7 su MLX dell'M1 (6,77) e ×4,7 su Numba 4 thread
  (8,48); il batch dà solo +17% (B 8). Circa 50 GB/s di traffico stimato, un sesto della banda
  della T4: il limite sembra la lettura indicizzata (accessi sparsi), non la banda.
- **Quindi, su Nvidia**: a 16³ un batch grande (B 64–256); a 32³ B 1 (o B 64) con più processi
  per GPU; a 64³ una rete per processo.

Ancora da misurare: i test sulla GPU e 8 processi per GPU a 32³. Dal 9 dicembre il backend JAX ha anche le funzioni
dell'esperimento 36 (ritardi eterogenei nel batch, guadagno/η/α per neurone,
`from_simulations`): le baseline 4 e 5 girano su Nvidia. `batch.py` le misura con
`BATCH_RETE=baseline4|baseline5` (e `BATCH_CHUNKS=64,256`); il notebook
[`colab_jax.ipynb`](esperimenti/2026-12-03-velocita/colab_jax.ipynb) funziona anche su Kaggle
(due T4) e fa tutte queste prove, più l'esperimento 36 su JAX (`AUTCELL_BATCH=jax rivaluta.py`).
Sulla CPU dell'M1 (JAX 0.12.1, `JAX_PLATFORMS=cpu`) la baseline 5 coincide con NumPy entro
3·10⁻⁷ dopo 10 cicli e l'esperimento 36 dà gli stessi punteggi di MLX sul seme 0.

Prova su GPU Nvidia senza averne una: il notebook
[`colab_jax.ipynb`](esperimenti/2026-12-03-velocita/colab_jax.ipynb) (Google Colab, T4
gratuita) scarica il branch, esegue i test sulla GPU e misura il throughput a 16³, 32³
e 64³. Su una macchina in affitto (RunPod, Vast.ai...) basta:

```
git clone https://github.com/epydemia/AutCell.NET.git && cd AutCell.NET
pip install -e '.[dev]' 'jax[cuda12]'
python -m pytest -q tests/test_batch.py
cd docs/esperimenti/2026-12-03-velocita
REPO=$PWD/../../.. python batch.py jax 16 1 4 16 64 256
```

## Ottimizzazioni ancora possibili

- Calcolare |w| medio dentro il kernel (gratis, i pesi sono già in cache).
- Backend MLX: kernel Metal scritto a mano (`mx.fast.metal_kernel`) che faccia tutto il
  ciclo in un passaggio come Numba, se la versione compilata risulta limitata dalla banda.
- Usare `BatchSimulation` nei GA e nelle batterie (una generazione, o i semi di una rete,
  in un solo processo), affiancata da processi Numba: le misure sul Mac lo confermano
  (×1,75–1,9, vedi sopra).
- Backend JAX: a 32³ il batch con B piccolo peggiora il tempo per rete, mentre più processi
  B 1 sulla stessa GPU guadagnano ×1,38; a 64³ si usa un sesto della banda. Provare la
  lettura dei presinaptici senza `take` (spostamenti della griglia, come NumPy, per le
  sinapsi locali), `vmap` di una funzione a una rete, e una copia delle letture
  asincrona per non fermare la GPU fra un blocco e l'altro.
- Pesi in float16: il modello è limitato dalla banda e i pesi sono la parte più grande
  dello stato; da verificare che la memoria nei pesi di Hebb non ne soffra.
- Kandel e retrodiffusione nel kernel Numba.
