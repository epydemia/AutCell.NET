# AutCell — piano di riscrittura moderna

Questo repository contiene:

| Cartella | Contenuto |
|---|---|
| `OriginalQB/AUTC6.BAS` | **Sorgente originale** in QuickBASIC 4.5 (≈1400 righe, codepage CP437) |
| `OriginalQB/INFO_AUTCELL2.TXT/.DOC` | Documentazione originale (2002): descrizione del modello, commento al listato, configurazioni "caotiche" note |
| `AutCell_Lib`, `AutCell_CLI`, `AutCell_GUI` | Porting VB.NET (libreria, console, WinForms) |
| `ViewPortOpenGL` | Visualizzatore 3D C# (OpenTK) usato dalla GUI |
| `autcell/` | **Nuova implementazione** in Python (NumPy, backend Numba opzionale) |
| `docs/model.md` | Specifica del nuovo modello: equazioni, parametri, motivazioni delle modifiche, differenze dall'originale |
| `docs/membrana.md` | La membrana con memoria: perché, paralleli biologici, risultati |
| `docs/esperimenti/` | Esperimenti: [sintesi](docs/esperimenti/README.md) e un report per cartella |
| `docs/prestazioni.md` | Backend e misure di velocità (Raspberry Pi 4, Mac M1) |
| `docs/proposte/` | Modifiche al modello proposte e non ancora fatte |
| `configs/` | Configurazioni di esempio (TOML) |
| `tests/` | Test (pytest) |

L'obiettivo del nuovo lavoro **non è un port fedele**: si riprende il *concept*
dell'originale (`AUTC6.BAS`) e lo si reimplementa da zero, in modo moderno e
**scalabile sulla GPU di un Mac M1**, per simulare reti molto più grandi di quanto fosse possibile
nel 1990–2002. Il porting .NET resta solo come riferimento.

---

## Avvio rapido

### Prerequisiti

Serve **Python ≥ 3.11** (provato con 3.13 su Mac M1 e 3.14 su Raspberry Pi 4) e git.

| sistema | come avere Python |
|---|---|
| macOS | il Python di sistema è 3.9: `brew install python@3.13` (con [Homebrew](https://brew.sh)) |
| Linux (Debian, Ubuntu, Raspberry Pi OS) | `sudo apt install python3 python3-venv python3-pip git` |
| Windows | installer da [python.org](https://www.python.org/downloads/) (spuntare "Add python.exe to PATH") |

### Installazione

```bash
git clone https://github.com/epydemia/AutCell.NET.git
cd AutCell.NET
python3 -m venv .venv                 # su macOS: python3.13 -m venv .venv
source .venv/bin/activate             # Windows: .venv\Scripts\activate
pip install -r requirements.txt       # NumPy, Numba, matplotlib, pytest e il pacchetto autcell
```

Le dipendenze sono in [`requirements.txt`](requirements.txt): NumPy è l'unica
obbligatoria; Numba è il backend veloce (5–7 volte), matplotlib serve agli script degli
esperimenti, pytest ai test. In alternativa, solo quello che serve:
`pip install -e .` (solo NumPy) oppure `pip install -e ".[fast,plots,dev]"`.

Ogni volta che si apre un terminale nuovo va riattivato il venv (`source .venv/bin/activate`).

### Verifica

```bash
autcell --help                        # elenco dei comandi
pytest                                # test (qualche minuto; sul Pi 4 circa 10)
```

### Primi run

```bash
autcell info configs/default.toml                   # dimensioni e memoria stimata
autcell run configs/autcell2002.toml -o runs/2002   # configurazione storica (6³, 10 000 cicli)
autcell run configs/default.toml --set 'grid.shape=[48,48,48]' --set run.steps=500
autcell run configs/default.toml --set run.backend=numba --set run.steps=10000
autcell resume runs/2002 --steps 20000              # riprende/prolunga dal checkpoint
autcell summary runs/2002                           # riassunto della dinamica
autcell lyapunov configs/autcell2002.toml           # esponente di Lyapunov (caos se > 0)
```

Con il backend Numba il primo run impiega qualche secondo in più: compila le funzioni (poi
restano in cache).

### Visualizzatore 3D in tempo reale

```bash
autcell view configs/ga7-migliore.toml
```

Poi aprire nel browser **http://localhost:8765** (dallo stesso computer) oppure
`http://<indirizzo del computer>:8765` da un altro dispositivo della rete di casa. Ctrl-C
ferma il server. Si vede la rete migliore del GA (16³) con l'ingresso del compito sul 20%
dei neuroni e il talamo sul 50%, come negli esperimenti; ingressi, velocità e vista si
regolano dalla pagina. Opzioni utili:

```bash
autcell view configs/ga7-migliore.toml --port 9000          # altra porta
autcell view configs/ga7-migliore.toml --host 127.0.0.1     # visibile solo da questo computer
autcell view configs/default.toml --set 'grid.shape=[16,16,16]' --thal-k 0   # altra rete, senza talamo
```

Se da un altro dispositivo la pagina non si carica (resta "in caricamento"), di solito è il
firewall del computer che fa girare il visualizzatore:

- Linux con ufw: `sudo ufw allow from 192.168.0.0/24 to any port 8765 proto tcp`
  (adattare la rete di casa); con NordVPN Meshnet anche
  `sudo ufw allow in on nordlynx from 100.64.0.0/10 to any port 8765 proto tcp`;
- macOS: alla prima esecuzione accettare la richiesta "consentire connessioni in entrata";
- in alternativa, senza toccare il firewall, un tunnel SSH dal dispositivo che guarda:
  `ssh -L 8765:localhost:8765 utente@indirizzo` e poi http://localhost:8765.

Il visualizzatore non ha password: chi è sulla stessa rete può vederlo e cambiarne i
parametri. Dettagli in [`docs/visualizzatore.md`](docs/visualizzatore.md).

### Esperimenti

Ogni cartella di `docs/esperimenti/` ha il suo `README.md` con la sezione "Riproduzione"
(script, argomenti, durata sul Pi 4). Gli script si lanciano dalla loro cartella con il
venv attivo, per esempio:

```bash
cd docs/esperimenti/2026-12-04-scala-talamo
python scala.py scala 4               # cartella dei risultati, numero di processi
python grafici.py > risultati.txt
```

Con zsh (la shell di macOS) le sostituzioni con parentesi quadre vanno tra virgolette.

Ogni run scrive nella sua cartella `results.npz` (serie temporali, istogrammi dei
pesi, elettrodi), `config.json` e `checkpoint.npz`. Il checkpoint si aggiorna
ogni `run.checkpoint_every_s` secondi e con Ctrl-C il run si ferma a fine ciclo
salvando tutto. I risultati si leggono con
`autcell.io.load_results("runs/2002")`, che restituisce un dizionario di array NumPy.

Il capitolo 1 descrive il **modello originale** del 2002; i capitoli 2–5 sono il piano
di riscrittura scritto all'inizio del lavoro (con le note su cosa è cambiato); il
capitolo 7 è lo stato attuale. Il modello nuovo, con le motivazioni di ogni modifica, è
in [`docs/model.md`](docs/model.md); gli esperimenti sono riassunti in
[`docs/esperimenti/README.md`](docs/esperimenti/README.md).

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
| Aritmetica | interi a 16 bit, scale 10000/100 | `float32` (pesi `fp16` previsti solo per un backend GPU) |
| Ritardi nella plasticità | leggono slot fisici del buffer (bug) | stessi ritardi dell'attivazione (`x(t − li)`) |
| Indici Kandel/retrodiffusione | probabilmente scambiati | riformulati da zero (vedi §3.3) |
| Neuroni morti | continuano a emettere vecchi valori | attività 0, sinapsi congelate |
| Soglia | moltiplicativa, bloccata a 0 | moltiplicativa con limite `θ_min` (default), o additiva `θ ← θ + α·y − (θ − θ₀)/pr` |
| Membrana | risposta istantanea | opzionale con memoria (`membrane_alpha`), aggiunta dopo gli esperimenti per avere processi lenti |
| Tassi di Kandel e retrodiffusione | saturano i pesi in pochi cicli | ridotti (0,01 e 0,001) |
| Griglia | cubo `N³`, toro | `Nx×Ny×Nz`, bordi periodici o aperti |
| Retrodiffusione | loop annidati sull'intorno | campo di concentrazione con diffusione (convoluzione 3D) |
| Aggiornamento | sequenziale cella per cella | sincrono, interamente parallelo |
| RNG | `RND` di QuickBASIC | generatore moderno con seme, riproducibile |

Ogni scelta è un parametro di configurazione, così da poterne misurare l'effetto sulla
dinamica. Tabella aggiornata e motivazioni in [`docs/model.md`](docs/model.md) §9–10.

---

## 3. Scalabilità su MacBook Air M1 (16 GB)

**Hardware di riferimento: MacBook Air, Apple M1 base (CPU 8 core, GPU 7/8 core),
16 GB di memoria unificata, raffreddamento passivo (senza ventola).**

L'originale arrivava a 10³ = 1000 neuroni e ~342 000 sinapsi. Il modello si presta
bene alla GPU integrata dell'M1:

- tutti i neuroni si aggiornano **in parallelo**: nessuno legge valori scritti nello
  stesso ciclo, grazie ai ritardi ≥ 1;
- la connettività è **locale e regolare** (stencil 3D): niente matrici sparse, gli
  indici dei vicini si calcolano e non si memorizzano;
- la **memoria unificata** evita le copie CPU↔GPU: analisi e visualizzazione leggono
  direttamente i dati della simulazione.

Vincoli specifici dell'M1:
- dei 16 GB, la GPU può usarne in pratica ~10–11 GB (macOS ne riserva una parte al
  sistema), e bisogna lasciare spazio al resto: **budget realistico ~5–6 GB per i pesi**;
- l'M1 non ha `bf16` nativo: pesi in **`fp16`** (2 byte), stato in `fp32`;
- la banda di memoria è il collo di bottiglia: **~68 GB/s** sull'M1 base;
- **niente ventola**: sotto carico GPU prolungato il chip si scalda e dopo alcuni
  minuti abbassa le frequenze. Le prestazioni vanno quindi misurate *a regime*
  (dopo 10–15 minuti), non nei primi secondi; il calo è da misurare.
- un portatile si sospende, va a batteria, si chiude: i run lunghi devono
  sopravvivere a interruzioni (vedi §3.5).

### 3.1 Dimensioni raggiungibili

`K = (2·lv+1)³ − 1` sinapsi afferenti per neurone (26 / 124 / 342). Memoria dei
soli pesi in `fp16`; lo stato (buffer dei ritardi, soglie, contatori,
concentrazione) è trascurabile rispetto ai pesi.

| Configurazione | Neuroni | Sinapsi | Pesi `fp16` | Uso |
|---|---|---|---|---|
| 10³, lv=3 (originale) | 1 000 | 0,34 M | <1 MB | confronto con il 2002 |
| 64³, lv=2 | 0,26 M | 33 M | 65 MB | sviluppo, test, sweep |
| 128³, lv=2 | 2,1 M | 260 M | 0,5 GB | **esplorazione interattiva** |
| 192³, lv=3 | 7,1 M | 2,4 G | 4,8 GB | massimo con lv=3 |
| 256³, lv=2 | 16,8 M | 2,1 G | 4,2 GB | **massimo consigliato** con lv=2 |
| 384³, lv=1 | 57 M | 1,5 G | 2,9 GB | reti grandi con intorno minimo |
| 448³, lv=1 | 90 M | 2,3 G | 4,7 GB | massimo con lv=1 |

In pratica: **fino a ~2 miliardi di sinapsi**, circa 6000 volte l'originale.

### 3.2 Prestazioni attese (stime da misurare)

A ogni ciclo i pesi si leggono e si riscrivono una volta, quindi conta la banda:

| Configurazione | Traffico/ciclo | Tempo/ciclo (teorico) | 10 000 cicli |
|---|---|---|---|
| 64³, lv=2 | ~0,13 GB | ~2–3 ms | < 1 minuto |
| 128³, lv=2 | ~1 GB | ~15–20 ms (≈50 cicli/s) | ~3–5 minuti |
| 256³, lv=2 | ~8,5 GB | ~0,13 s (≈8 cicli/s) | ~25 minuti |

Sono limiti teorici di banda: in pratica aspettarsi tempi più lunghi, e sull'Air
ancora di più nei run lunghi per il rallentamento termico. 10 000 cicli era la
durata tipica delle prove del 2002.

Per arrivarci:
- **un solo passaggio sui pesi per ciclo**: attivazione, Hebb e aggiornamento in un
  kernel fuso, senza l'array `dt` (raddoppierebbe la memoria);
- **pesi divisi per offset** `w[a]` = K array `[Nz, Ny, Nx]`: accessi contigui e,
  soprattutto, aggiornamento un offset alla volta. In MLX gli array sono immutabili,
  quindi `w + Δw` crea una copia: dividendo in K blocchi il picco di memoria
  extra è 1/K invece del 100%;
- buffer dei ritardi circolare `x[lv+1, Nz, Ny, Nx]` indicizzato a modulo.

### 3.3 Riformulazione delle regole costose

- **Kandel**: nell'originale è O(K²) per neurone con loop annidati. Si riscrive come
  `Δw_a ∝ sgn(w_a)·|x_a|·Σ_b M_ab·|x_b·w_b|`, dove `M_ab = 1/dist²(a,b)` è una matrice
  fissa K×K: per tutta la rete diventa una **moltiplicazione di matrici**
  `(neuroni × K)·(K × K)`. Su M1 (~2,6 TFLOPS) costa ~30 ms a 128³ e ~0,3 s a 256³
  (lv=2), quindi si applica ogni *n* cicli, coerentemente con il suo ruolo di legge lenta.
- **Retrodiffusione**: campo di concentrazione `C` con `C ← (C + y)/der` seguito da
  una **convoluzione 3D** con kernel ∝ 1/r² (diffusione sferica); poi
  `Δw_a ∝ C_post · x_pre · sgn(w_a)`. Costo O(neuroni·K).

### 3.4 Misure e output

A queste dimensioni non si salva lo stato completo a ogni passo. Si calcolano
sulla GPU e si salvano:
- attività globale (l'"EEG") e **potenziali di campo locali** (medie su
  sotto-volumi, gli "elettrodi" moderni);
- istogrammi dei pesi per livello, numero di neuroni vivi, statistiche delle soglie;
- snapshot sotto-campionati o a sezioni per la visualizzazione;
- checkpoint completi periodici (`safetensors`, supportato nativamente da MLX).

Un run a 256³ con checkpoint pesa ~5 GB per checkpoint: su un Air con SSD da
256/512 GB serve una politica di rotazione (es. tenere solo gli ultimi 2).

### 3.5 Run lunghi su un portatile

- **checkpoint e ripresa** automatici (ogni *n* minuti, non ogni *n* cicli): un run
  interrotto riparte dall'ultimo checkpoint con lo stesso risultato;
- esecuzione con `caffeinate -i` per impedire lo stop del sistema, e
  alimentatore collegato;
- log di cicli/s e memoria nel tempo, per vedere il rallentamento termico;
- dimensioni di default prudenti (128³ lv=2): 256³ riservato a run notturni.

### 3.6 PC Intel/AMD senza GPU dedicata (es. Intel i3)

- MLX non funziona; la grafica integrata Intel non conviene: il modello è limitato
  dalla banda di memoria e la GPU integrata usa la stessa RAM del processore.
- La versione NumPy (Fase 1) gira così com'è.
- Per le prestazioni: backend **Numba** (Fase 2, fatto), con kernel compilato e
  multi-thread che passa sui pesi una volta per ciclo, pesi in `float32`. Si è
  rivelato utile su tutte le CPU, anche su ARM (Raspberry Pi 4) e sul Mac M1: misure
  in [`docs/prestazioni.md`](docs/prestazioni.md).
- Banda tipica: ~20–35 GB/s (DDR4 a doppio canale). Stime da misurare:

| Rete | Pesi `float32` | Numba (stima) | Uso |
|---|---|---|---|
| 32³–64³, lv=2 | 16–130 MB | da ~100 a qualche decina di cicli/s | sviluppo, sweep |
| 128³, lv=2 | ~1 GB | ~0,1–0,3 s/ciclo (≈1 h per 10 000 cicli) | run lunghi |
| 256³ | 8 GB | fuori portata in tempi ragionevoli | — |

### 3.7 Oltre il Mac (eventuale, non pianificato ora)

Se in futuro servissero reti più grandi, il core resta portabile: si aggiunge un
backend PyTorch/CUDA da eseguire in cloud, con decomposizione del dominio su più
GPU (scambio di un alone spesso `lv` celle a ogni passo). L'architettura lo
prevede, ma non fa parte del piano attuale.

---

## 4. Scelta del linguaggio

**Raccomandazione: Python 3.12+ con [MLX](https://github.com/ml-explore/mlx)
(il framework di Apple per Apple Silicon), più NumPy come implementazione di
riferimento.**

Perché MLX e non PyTorch su Mac:
- è progettato per la memoria unificata e la GPU Apple, ed è in genere più efficiente
  del backend MPS di PyTorch su questo hardware;
- `mx.compile` fonde automaticamente sequenze di operazioni elementari (meno
  passaggi in memoria, cioè quello che conta qui);
- `mx.fast.metal_kernel` permette di scrivere **kernel Metal personalizzati** da
  Python per il kernel fuso di §3.2 (Triton, l'equivalente per NVIDIA, su Mac non esiste);
- API simile a NumPy: il codice resta vicino alle formule.

Ruolo di NumPy: implementazione **di riferimento** semplice, su CPU, usata dai test
per verificare che le versioni ottimizzate diano gli stessi risultati (entro
tolleranza) su reti piccole. Funziona su qualunque macchina.

Per i PC Intel/AMD (§3.6) si aggiunge un backend **Numba**: compila in codice
macchina funzioni Python scritte a cicli, con parallelismo multi-thread, ed è il
modo più semplice per avvicinarsi alla banda di memoria della CPU.

Ecosistema per analisi e grafica: SciPy, pandas, Jupyter, matplotlib,
PyVista/napari per il 3D (tutti disponibili su macOS ARM).

Alternative scartate: **PyTorch + MPS** (portabile ma kernel custom più scomodi e
prestazioni inferiori su M1); **Swift + Metal** (massime prestazioni ma niente
ecosistema di analisi); **JAX** (supporto Metal sperimentale).

---

## 5. Piano di lavoro

### Fase 0 — Specifica del modello
`docs/model.md`: equazioni in unità reali per attivazione A/F, soglia, apoptosi,
Hebb, Kandel, retrodiffusione; tabella dei parametri con valori di default ricavati
dalle configurazioni "caotiche" documentate; decisioni di §2.

### Fase 1 — Implementazione di riferimento (NumPy, piccola scala)
- NumPy puro, `np.roll` per il vicinato, leggibile e vicina alle formule.
- Configurazione TOML validata, CLI (`autcell run config.toml`), output `.npz`
  (Zarr/HDF5 quando le dimensioni lo richiederanno).
- Test (pytest): topologia, ritardi, simmetria delle sinapsi, ciascuna regola di
  plasticità su casi calcolabili a mano, riproducibilità con seme.
- Verifica qualitativa del concept: con i parametri documentati l'attività globale
  deve risultare irregolare ("caotica") su dimensioni simili all'originale (10³–32³).

### Fase 2 — Backend accelerati
- **MLX** (Mac M1): stessa interfaccia della versione NumPy, pesi divisi per
  offset, `mx.compile`. *Da fare.*
- **Numba** (tutte le CPU): kernel CPU fuso e multi-thread. *Fatto il 3 dicembre
  2026, solo con la legge di Hebb* (`run.backend = "numba"`).
- Test di equivalenza NumPy ↔ MLX e NumPy ↔ Numba su reti piccole.
- Benchmark: cicli/s e banda effettiva a 64³, 128³, 256³ (MLX) e 32³–128³ (Numba).

### Fase 3 — Ottimizzazione M1
- Kernel Metal fuso (attivazione + Hebb + aggiornamento pesi) via `mx.fast.metal_kernel`.
- Pesi `fp16`, Kandel come GEMM ogni *n* cicli, retrodiffusione come convoluzione.
- Controllo della memoria di picco (sotto ~10 GB complessivi) e prestazioni a
  regime termico sull'Air (run di 30–60 minuti).
- Obiettivi: 64³ lv=2 per gli sweep, 128³ lv=2 interattivo (decine di cicli/s),
  256³ lv=2 per run notturni.

### Fase 4 — Analisi scientifica
- Misure di caos: spettro di potenza dell'attività globale e dei potenziali locali,
  esponente di Lyapunov massimo (due copie con perturbazione minima), entropia,
  ricostruzione dell'attrattore.
- **Effetto della scala**: la metastabilità caotica persiste, cambia o scompare
  all'aumentare di `N`? Compaiono onde o strutture spaziali?
- Sweep di parametri in batch: più reti piccole (es. 32³) simulate insieme in un
  unico tensore sulla GPU, per mappare le regioni caotiche, periodiche e "morte"
  (equivalente moderno di AutSeq).

### Fase 5 — Visualizzazione e apprendimento
- Visualizzazione live a sezioni e volumetrica dell'attività (PyVista/napari),
  sfruttando la memoria unificata.
- Stimoli esterni su sotto-volumi (già sperimentati nel porting .NET) e verifica
  della capacità di apprendimento, la domanda rimasta aperta nel 2002.

### Struttura
```
autcell/
  config.py         # parametri e validazione (dataclass + TOML)
  topology.py       # griglia, offset del vicinato, livelli, spostamenti, matrice M
  state.py          # stato della rete e inizializzazione
  dynamics.py       # ritardi, attivazione A/F, soglia, apoptosi
  plasticity/       # hebb.py, kandel.py, retro.py, apply.py
  simulation.py     # ciclo principale (riferimento NumPy)
  numba_backend.py  # ciclo completo in un kernel Numba (run.backend = "numba")
  probes.py         # attività globale, istogrammi, elettrodi
  io.py             # checkpoint e risultati
  cli.py            # comando `autcell`
  analysis/         # classificazione della dinamica, entropia spettrale, Lyapunov
configs/            # autcell2002.toml, default.toml, all_rules.toml
tests/
docs/               # model.md, membrana.md, prestazioni.md, esperimenti/, proposte/
```

---

## 6. Domande aperte

Le due domande iniziali hanno avuto risposta da Daniele il 5 dicembre 2026.

- **Le modalità A e F vanno mantenute entrambe? Sì.** I neuroni reali codificano
  l'informazione soprattutto nella frequenza di scarica, ma anche l'ampiezza (e la forma)
  degli spike può cambiare e modificare il rilascio alla sinapsi: le due modalità
  rappresentano due aspetti dello stesso neurone.
  - Nota: in modalità A l'uscita `y` è già una frequenza media di scarica (la sigmoide fa
    da curva frequenza–corrente, §3.2 di `docs/model.md`); la modalità F aggiunge un segnale
    oscillante la cui frequenza cresce con l'attività.
  - Tutti gli esperimenti 1–19 usano la modalità A; la F non è ancora stata esplorata con
    la membrana. Poiché genera oscillazioni proprie, è una candidata da provare anche per
    la sincronia che manca (baseline 2).
- **Ha senso estendere il cubo omogeneo (connessioni a lungo raggio, più popolazioni o
  strati)? Sì, è fisiologico.** Esempio: la retina pre-elabora (estrae i margini degli
  oggetti) e poi invia al cervello un segnale compresso, in parallelo. Il cubo omogeneo è
  una semplificazione grezza, da superare con le idee di [bRain](docs/proposte/2017-bRain.md)
  (crescita asimmetrica, embriologia, ritardi di conduzione).
  - Il cubo può anche **scolpirsi da sé** man mano che le cellule vanno in apoptosi, come
    nello sviluppo del cervello, dove muore circa metà dei neuroni prodotti.
  - Nota: nella rete di riferimento l'apoptosi oggi non scolpisce nulla (nel
    visualizzatore il 100% dei neuroni resta vivo). Per farla diventare uno strumento di
    forma serve una morte che dipenda da qualcosa di utile. Un'idea fisiologica è il
    fattore trofico (la teoria neurotrofica, NGF di Levi-Montalcini): muore il neurone che
    riceve troppo poco fattore. Nel modello c'è già un fattore che si diffonde, la
    retrodiffusione (§4.3): potrebbe fare da fattore trofico, e con la
    [regola a tre fattori](docs/proposte/2026-12-05-tre-fattori.md) il fattore potrebbe
    dipendere anche dal premio.

---

## 7. Stato

Aggiornato al 3 dicembre 2026.

- **Fase 0 completata**: [`docs/model.md`](docs/model.md).
- **Fase 1 completata**: pacchetto `autcell` in NumPy, CLI, checkpoint/ripresa,
  69 test (quelli di Numba si saltano se Numba non è installato). Prime verifiche:
  la configurazione storica `configs/autcell2002.toml` (6³, solo Hebb) è caotica
  (λ ≈ +0,15 per ciclo, entropia spettrale ≈ 0,83, nessun neurone morto in 10 000
  cicli); con tutte e tre le leggi i pesi restano distribuiti solo dopo aver ridotto
  i tassi di Kandel e retrodiffusione (`docs/model.md` §4.2–4.3).
- **Esperimenti** ([sintesi](docs/esperimenti/README.md)):
  - con il modello originale (sweep a griglia, tre giri di algoritmo genetico, reti
    fino a 48³): reti vive e debolmente caotiche sì, **spettro 1/f come un EEG no**,
    perché nel modello non c'è nessun processo lento. È la baseline (tag
    `baseline-2026-12-03`);
  - per questo è stata aggiunta la **membrana con memoria** (`neuron.membrane_alpha`,
    [`docs/membrana.md`](docs/membrana.md)): con α ≈ 0,3 e un guadagno 3–5 volte più
    alto le reti hanno per la prima volta un **fondo 1/f** (β 1,3–1,8), caos debole e
    stati up/down;
  - la ricetta è però **fragile**: solo 5 run su 20 con semi casuali diversi hanno un
    vero spettro da EEG. Lo si è scoperto correggendo per la terza volta la fitness
    (v4), che ora non scambia più una gobba spettrale per un 1/f.
- **Giro 5, GA robusta a 32³** (branch `claude/ga-robusta`): nessuna rete robusta su 4
  semi. A 32³ la ricetta è troppo caotica, il transitorio dura ~4.000 cicli e la fitness
  v4 premia rampe e derive lente: va corretta (v5) prima del prossimo giro
  ([report](docs/esperimenti/2026-12-03-ga-robusta/README.md)).
- **Fase 2, backend Numba** (`run.backend = "numba"`,
  [`docs/prestazioni.md`](docs/prestazioni.md)): 5–7 volte più veloce di NumPy, solo
  Hebb. Prestazioni in ms/ciclo (ricetta della membrana, `weight_stats_every = 100`,
  Numba con 4 thread):

  | rete | Pi 4 NumPy | Pi 4 Numba | M1 NumPy | M1 Numba |
  |---|---|---|---|---|
  | 16³ | 8,8 | 1,6 | 0,62 | 0,21 |
  | 32³ | 50 | 10 | 6,4 | 1,11 |
  | 48³ | 172 | 33 | 22,8 | 3,6 |
  | 64³ | 472 | 67 | 58,7 | 8,4 |

  Per molte simulazioni in parallelo sull'M1 conviene usare 8 processi con
  `NUMBA_NUM_THREADS=1`.
- **Prossimi passi**: fitness v5 (scarto più lungo, penalità per rampe e derive), poi
  algoritmo genetico valutato su più semi; misura
  della **capacità di apprendere** (memoria degli ingressi, reservoir computing); se la
  fragilità resta, adattamento lento ed eterogeneità tra neuroni
  ([proposta](docs/proposte/2026-12-03-processi-lenti.md)); poi backend MLX per la GPU
  del Mac.

Il codice VB.NET e QB originale è invariato.
