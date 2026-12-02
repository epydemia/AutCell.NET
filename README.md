# AutCell — piano di riscrittura moderna

Questo repository contiene:

| Cartella | Contenuto |
|---|---|
| `OriginalQB/AUTC6.BAS` | **Sorgente originale** in QuickBASIC 4.5 (≈1400 righe, codepage CP437) |
| `OriginalQB/INFO_AUTCELL2.TXT/.DOC` | Documentazione originale (2002): descrizione del modello, commento al listato, configurazioni "caotiche" note |
| `AutCell_Lib`, `AutCell_CLI`, `AutCell_GUI` | Porting VB.NET (libreria, console, WinForms) |
| `ViewPortOpenGL` | Visualizzatore 3D C# (OpenTK) usato dalla GUI |

L'obiettivo del nuovo lavoro **non è un port fedele**: si riprende il *concept*
dell'originale (`AUTC6.BAS`) e lo si reimplementa da zero, in modo moderno e
**scalabile su GPU**, per simulare reti molto più grandi di quanto fosse possibile
nel 1990–2002. Il porting .NET resta solo come riferimento.

---

## 1. Il modello in sintesi

AutCell è un **automa cellulare 3D di neuroni** con sinapsi plastiche. Nelle intenzioni
dell'autore la rete non deve convergere in un minimo locale ma restare in uno **stato
caotico metastabile** (attività globale simile a un tracciato EEG), mantenendo le
sinapsi sempre capaci di modificarsi.

### 1.1 Topologia
- Popolazione: cubo di `N = ncl+1` neuroni per lato (3–10), **condizioni al contorno
  periodiche** (toro 3D, funzione `limiti`).
- Intorno: cubo di raggio `lv` (1–3) → `le = 2·lv+1`, `le³−1` vicini
  (`nci = le³−2` è l'indice massimo).
- Ogni vicino ha un **livello** = distanza di Chebyshev dal centro
  (`max(|dx|,|dy|,|dz|)`, `sinapsilivelli`), da 1 a `lv`.
- `w(i,j,k,a)`: peso della sinapsi **afferente** al neurone `(i,j,k)` dal vicino `a`
  (vicini enumerati in ordine x→y→z saltando il centro). Simmetria utile: la sinapsi
  *efferente* verso il vicino con offset `d` è `w(vicino, nci − a)`.

### 1.2 Stato nell'originale (aritmetica a virgola fissa, `INTEGER` a 16 bit)
| Array | Significato | Scala |
|---|---|---|
| `sp(t, i,j,k)` | buffer circolare delle attività degli ultimi `lv+1` cicli | 0…10000 ≙ 0…1 |
| `t(li)` | puntatore nel buffer: `sp(t(li))` = attività di `li` cicli fa (`tempi`, `sequenza`) | — |
| `s(0,…)` | soglia adattativa | /100 |
| `s(1,…)` | contatore di inattività; `-1` = neurone morto (apoptosi) | cicli |
| `s(2,…)` | cicli consecutivi con attività > 0.1 (solo modalità FM) | cicli |
| `w(…, a)` | pesi sinaptici | −10000…10000 ≙ −1…1 |
| `dt(…, a)` | variazioni dei pesi accumulate nel ciclo | idem |
| `d1(…)` | concentrazione del "fattore di retrodiffusione" | idem |

### 1.3 Ritardi assonali
Un vicino al livello `li` viene letto con **`li` cicli di ritardo** (`sp(t(li), …)`):
la velocità di conduzione è di una cellula per ciclo. Poiché `li ≥ 1`, nessun
neurone legge valori scritti nello stesso ciclo → l'aggiornamento è di fatto
**sincrono** e quindi parallelizzabile/vettorizzabile.

### 1.4 Ciclo principale (per ogni passo)
1. **Attivazione** (per ogni neurone vivo):
   - modalità **A** (ampiezza, `attivaneurone`):
     `net = sga · Σ_a w_a · x_a(t − li_a)` (in unità reali)
   - modalità **F** (frequenza, `attivaneurone2`):
     `u = x · cos(2π·x·s2_vicino + li·2π/lv)` al posto di `x`
   - `θ = s0/100`, `y = 1 / (1 + exp(−(net − θ)/ar))`
   - soglia: `s0 ← s0 + s0·(y/0.9) − s0/pr` (in F si usa `|θ|`): cresce con
     l'attività (refrattarietà) e decade con costante `pr`.
   - apoptosi: se `|net| < 1` e `|s0| < 2` per `cla` cicli consecutivi il neurone muore.
2. **Plasticità** (accumulata in `dt`, applicata a fine ciclo con clipping ±1):
   - **Hebb** (`modpesDH`): `Δw = 1e-6·(pre·post·sgn(w) − e·w)` con
     `e = e_in²·10000` (dimenticanza).
   - **Kandel** (`modpesDK`): per ogni coppia di afferenti `a ≠ b` dello stesso
     neurone `Δw_a += |x_a·x_b·w_b| / (dist²(a,b)·1e8·(nci+1)) · sgn(w_a)`
     — costo O(N³·nci²).
   - **Retrodiffusione** (`modpesDR`): `d1 ← (y + d1)/der`; rinforzo delle sinapsi
     afferenti proporzionale a `d1·x·1/li²` e, nella seconda parte, delle sinapsi
     dei neuroni dell'intorno.
3. `aggiornasinapsi` (somma `dt` e clippa), `sequenza` (ruota il buffer),
   registrazione di attività globale `Σy`, istogramma dei pesi per livello,
   pesi dei neuroni "elettrodo" scelti dall'utente.

### 1.5 Inizializzazione (`amps`)
- attività casuali uniformi in tutti gli slot del buffer, soglie a 10 (θ = 0.1);
- pesi `(±RND·vw + vmw)` con segno:
  - tipo 1: segno casuale **per sinapsi** (P(inibitoria) = `in/(ec+in)`);
  - tipo 2: segno casuale **per neurone** sulle sinapsi efferenti
    (**principio di Dale**: neuroni solo eccitatori o solo inibitori).

### 1.6 Parametri
`ncl`, `lv`, `vmw` (media pesi), `vw` (variabilità %), `e` (dimenticanza),
`ec/in` (rapporto ecc./inib.), `ru/rd/rt` (leggi attive), `der`, `r2$` (A/F),
`sga` (guadagno), `ar` (pendenza sigmoide), `pr` (periodo refrattario),
`cla` (cicli per apoptosi), `nr` + coordinate (elettrodi), `y1` (cicli), `seme`.
La documentazione originale riporta configurazioni risultate caotiche, ad es.:
`lato 6, lv 1, ar 2.5, pr 3, cla 50, vmw .5, vw 50%, e .5, sga 6, der 1.2, ec/in 7/6, Hebb, 10000 cicli, seme 2, modalità A, tipo 2`.

### 1.7 I/O su disco nell'originale
`<data><ora>.UC3` (parametri) + `.A01` attività globale, `.A02` attività,
`.A03` pesi degli elettrodi, `.A04` distribuzione pesi, `.A05` parametri di
sequenza (AutSeq), `.A06` coordinate elettrodi, `.A07` checkpoint completo,
`.A08` soglie. `filincor` e `imposta` gestiscono la ripresa automatica.
Tutto è binario QB (INTEGER LE 16 bit, SINGLE in formato **MBF** o IEEE a
seconda delle opzioni di compilazione — da verificare).

I file storici non verranno riletti: la nuova versione usa formati propri.

---

## 2. Scelte di modello (concept sì, port fedele no)

Non si cerca la compatibilità con l'originale: se ne conserva il **concept**
(automa 3D, ritardi proporzionali alla distanza, soglia adattativa, apoptosi,
plasticità Hebb/Kandel/retrodiffusione, stato caotico metastabile). Le
anomalie trovate nel listato diventano decisioni esplicite:

| Aspetto | Originale | Nuova versione |
|---|---|---|
| Aritmetica | interi a 16 bit, scale 10000/100 | `float32` per lo stato, `bf16/fp16` opzionale per i pesi |
| Ritardi nella plasticità | leggono slot fisici del buffer (bug) | stessi ritardi dell'attivazione (`x(t − li)`) |
| Indici Kandel/retrodiffusione | probabilmente scambiati | riformulati da zero (vedi §3.3) |
| Neuroni morti | continuano a emettere vecchi valori | attività 0, sinapsi congelate |
| Soglia | moltiplicativa, bloccata a 0 | `θ ← θ + α·y − (θ − θ₀)/pr` (rilassamento verso θ₀) |
| Griglia | cubo `N³`, toro | `Nx×Ny×Nz`, bordi periodici o aperti |
| Retrodiffusione | loop annidati sull'intorno | campo di concentrazione con diffusione (convoluzione 3D) |
| Aggiornamento | sequenziale cella per cella | sincrono, interamente parallelo |
| RNG | `RND` di QuickBASIC | generatore moderno con seme, riproducibile anche su GPU |

Ogni scelta sarà un parametro di configurazione, così da poterne misurare
l'effetto sulla dinamica.

---

## 3. Scalabilità

L'originale arrivava a 10³ = 1000 neuroni e ~342 000 sinapsi. Il modello si presta
molto bene all'hardware moderno:

- tutti i neuroni si aggiornano **in parallelo**: nessuno legge valori scritti nello
  stesso ciclo, grazie ai ritardi ≥ 1;
- la connettività è **locale e regolare** (stencil 3D): niente matrici sparse, gli
  indici dei vicini si calcolano e non si memorizzano;
- per ogni neurone le operazioni sono poche e uguali per tutti: è il caso ideale
  per una GPU.

### 3.1 Dimensioni raggiungibili (memoria dei soli pesi, `fp32`)

`K = (2·lv+1)³ − 1` sinapsi afferenti per neurone (26 / 124 / 342).

| Lato `N` | Neuroni | lv=1 | lv=2 | lv=3 |
|---|---|---|---|---|
| 128 | 2,1 M | 0,2 GB | 1,0 GB | 2,9 GB |
| 256 | 16,8 M | 1,7 GB | 8,3 GB | 23 GB |
| 512 | 134 M | 14 GB | 67 GB | 184 GB |
| 1024 | 1,07 G | 112 GB | 532 GB | — |

Con pesi in `bf16` la memoria si dimezza. Lo stato (buffer dei ritardi `lv+1`
copie, soglia, contatori, concentrazione) è trascurabile rispetto ai pesi.
Esempi: una GPU consumer da 24 GB gestisce `256³` con `lv=2`, cioè ~2 miliardi di
sinapsi, circa 6000 volte l'originale; una GPU da 80 GB arriva a `512³` con `lv=1`
o `256³` con `lv=3`; oltre si va su più GPU.

### 3.2 Prestazioni attese

Il passo è **limitato dalla banda di memoria**: si leggono e si riscrivono i pesi
una volta per ciclo. Ordine di grandezza (da misurare): con 8 GB di pesi servono
~5–6 ms per passo su una GPU con ~3 TB/s e ~15–20 ms con ~1 TB/s, cioè decine o
centinaia di cicli al secondo.

Per arrivarci:
- **kernel fuso**: attivazione + Hebb + applicazione di `Δw` in un solo passaggio
  sui pesi, senza l'array `dt` (che raddoppierebbe la memoria);
- **layout struttura-di-array** `w[K, Nz, Ny, Nx]`: accessi contigui (coalesced) per
  ogni offset del vicinato;
- buffer dei ritardi come array circolare `x[lv+1, Nz, Ny, Nx]` indicizzato a modulo.

### 3.3 Riformulazione delle regole costose

- **Kandel**: nell'originale è O(K²) per neurone con loop annidati. Si riscrive come
  `Δw_a ∝ sgn(w_a)·|x_a|·Σ_b M_ab·|x_b·w_b|`, dove `M_ab = 1/dist²(a,b)` è una matrice
  fissa K×K. Per tutta la rete diventa una **moltiplicazione di matrici**
  `(neuroni × K)·(K × K)`, eseguita dai tensor core (per `256³`, `lv=2`: ~0,5 TFLOP
  per passo). Si attiva solo ogni *n* cicli, coerentemente con il suo ruolo di legge
  lenta.
- **Retrodiffusione**: campo di concentrazione `C` con
  `C ← (C + y)/der` seguito da una **convoluzione 3D** con kernel ∝ 1/r² (diffusione
  sferica); poi `Δw_a ∝ C_post · x_pre · sgn(w_a)`. Costo O(neuroni·K).

### 3.4 Multi-GPU

Decomposizione del dominio in lastre lungo un asse: ogni GPU possiede un blocco di
neuroni con i loro pesi afferenti e a ogni passo scambia con le vicine solo un
**alone** spesso `lv` celle dell'attività (NCCL via `torch.distributed`). L'alone è
piccolo rispetto al volume, quindi lo scaling è quasi lineare. Permette di andare
oltre `512³`.

### 3.5 Misure e output su larga scala

Non si salva lo stato completo a ogni passo (con miliardi di sinapsi sarebbe
impossibile). Si calcolano sulla GPU e si salvano:
- attività globale (l'"EEG") e **potenziali di campo locali** (medie su
  sotto-volumi, gli "elettrodi" moderni);
- istogrammi dei pesi per livello, numero di neuroni vivi, statistiche delle soglie;
- snapshot sotto-campionati o a sezioni per la visualizzazione;
- checkpoint completi periodici (`safetensors`/Zarr) per riprendere le simulazioni.

---

## 4. Scelta del linguaggio

**Raccomandazione: Python 3.12+ con PyTorch, e kernel personalizzati in Triton
per le parti critiche.**

- PyTorch gira sulla stessa base di codice su CPU, GPU NVIDIA (CUDA), AMD (ROCm) e
  Apple (MPS); include `torch.compile` e il supporto multi-GPU (`torch.distributed`/NCCL).
- La prima versione si scrive con operazioni tensoriali standard
  (`torch.roll`, `conv3d`, `matmul`): leggibile, vicina alle formule e già veloce.
- Con **Triton** (kernel GPU scritti in Python) si scrive poi il kernel fuso di §3.2,
  senza passare a CUDA C++.
- Per analisi, sweep di parametri e notebook l'ecosistema Python (NumPy, SciPy,
  pandas, Jupyter, PyVista/napari per il 3D) non ha rivali.

Alternative: **JAX** (elegante, ottima compilazione XLA, ma kernel custom e
multi-GPU meno immediati); **CUDA C++/Rust** (massimo controllo, ma sviluppo molto
più lento e solo NVIDIA nel caso di CUDA); **Julia + CUDA.jl** (valida ma meno diffusa).

---

## 5. Piano di lavoro

### Fase 0 — Specifica del modello
`docs/model.md`: equazioni in unità reali per attivazione A/F, soglia, apoptosi,
Hebb, Kandel, retrodiffusione; tabella dei parametri con valori di default ricavati
dalle configurazioni "caotiche" documentate; decisioni di §2.

### Fase 1 — Implementazione di riferimento (piccola scala)
- PyTorch puro, `torch.roll`/`conv3d`/`matmul`, funziona su CPU e GPU.
- Configurazione TOML validata, CLI (`autcell run config.toml`), output Zarr/HDF5.
- Test (pytest): topologia, ritardi, simmetria delle sinapsi, ciascuna regola di
  plasticità su casi calcolabili a mano, riproducibilità con seme.
- Verifica qualitativa del concept: con i parametri documentati, l'attività
  globale deve risultare irregolare ("caotica") su dimensioni simili all'originale
  (10³). Facoltativo: un'esecuzione dell'originale con QB64 solo per un confronto
  visivo dei tracciati, non numerico.

### Fase 2 — Ottimizzazione su singola GPU
- Benchmark e profilazione (cicli/s, banda di memoria raggiunta).
- Kernel Triton fuso (attivazione + Hebb + aggiornamento pesi), layout SoA, pesi
  in `bf16`, Kandel come GEMM, retrodiffusione come convoluzione.
- Test di equivalenza tra kernel ottimizzato e implementazione di riferimento
  (entro tolleranza numerica).
- Obiettivo indicativo: `256³`, `lv=2` (~2·10⁹ sinapsi) su una GPU da 24 GB.

### Fase 3 — Multi-GPU
- Decomposizione del dominio con scambio di alone, test di equivalenza con la
  versione a una GPU, misure di scaling forte e debole.

### Fase 4 — Analisi scientifica
- Misure di caos: spettro di potenza dell'attività globale e dei potenziali locali,
  esponente di Lyapunov massimo (due copie con perturbazione minima), entropia,
  ricostruzione dell'attrattore.
- **Effetto della scala**: la metastabilità caotica persiste, cambia o
  scompare all'aumentare di `N`? Compaiono onde o strutture spaziali?
- Sweep di parametri in batch (più reti piccole in parallelo sulla stessa GPU)
  per mappare le regioni caotiche, periodiche e "morte" (equivalente moderno di AutSeq).

### Fase 5 — Visualizzazione e apprendimento
- Rendering volumetrico e a sezioni dell'attività (PyVista/napari o viewer web).
- Stimoli esterni su sotto-volumi (già sperimentati nel porting .NET) e verifica
  della capacità di apprendimento, la domanda rimasta aperta nel 2002.

### Struttura prevista
```
autcell/
  config.py         # parametri e validazione
  topology.py       # griglia, offset del vicinato, livelli, matrice M di Kandel
  state.py          # tensori di stato e buffer dei ritardi
  dynamics.py       # attivazione A/F, soglia, apoptosi
  plasticity/       # hebb.py, kandel.py, retro.py
  kernels/          # kernel Triton fusi
  distributed.py    # decomposizione del dominio, alone
  probes.py         # attività globale, potenziali locali, istogrammi
  io.py, cli.py
  analysis/         # spettri, Lyapunov, entropia, sweep
tests/
benchmarks/
docs/model.md
```

---

## 6. Domande aperte

- **Hardware disponibile** (GPU locale? modello e memoria? cloud?): determina gli
  obiettivi di dimensione della Fase 2 e se la Fase 3 serve davvero.
- Le modalità A e F vanno mantenute entrambe?
- Ha senso estendere il concept con connessioni a lungo raggio (piccolo mondo) o
  con più popolazioni (strati) oltre al cubo omogeneo?

---

## 7. Stato

Solo pianificazione: nessun codice nuovo ancora scritto. Il codice VB.NET e QB
originale è invariato.
