# AutCell — piano di riscrittura moderna

Questo repository contiene:

| Cartella | Contenuto |
|---|---|
| `OriginalQB/AUTC6.BAS` | **Sorgente originale** in QuickBASIC 4.5 (≈1400 righe, codepage CP437) |
| `OriginalQB/INFO_AUTCELL2.TXT/.DOC` | Documentazione originale (2002): descrizione del modello, commento al listato, configurazioni "caotiche" note |
| `AutCell_Lib`, `AutCell_CLI`, `AutCell_GUI` | Porting VB.NET (libreria, console, WinForms) |
| `ViewPortOpenGL` | Visualizzatore 3D C# (OpenTK) usato dalla GUI |

L'obiettivo del nuovo lavoro è **ricostruire con precisione l'algoritmo originale** e
ripartire da lì con un'implementazione attuale, verificabile e misurabile.
Il porting .NET resta come riferimento secondario: la *fonte di verità* è `AUTC6.BAS`.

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

### 1.2 Stato (aritmetica a virgola fissa, `INTEGER` a 16 bit)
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

### 1.7 I/O su disco
`<data><ora>.UC3` (parametri) + `.A01` attività globale, `.A02` attività,
`.A03` pesi degli elettrodi, `.A04` distribuzione pesi, `.A05` parametri di
sequenza (AutSeq), `.A06` coordinate elettrodi, `.A07` checkpoint completo,
`.A08` soglie. `filincor` e `imposta` gestiscono la ripresa automatica.
Tutto è binario QB (INTEGER LE 16 bit, SINGLE in formato **MBF** o IEEE a
seconda delle opzioni di compilazione — da verificare).

---

## 2. Punti critici emersi dall'analisi

Da trattare esplicitamente: nella versione "fedele" vanno **riprodotti**, in quella
moderna vanno **corretti e resi opzionali** (flag di compatibilità).

1. **Tipi QB**: in `COMMON SHARED a, b, c AS INTEGER` solo l'ultima variabile è
   `INTEGER`; le altre sono `SINGLE`. Le variabili locali delle `SUB` ripartono da 0
   a ogni chiamata. L'assegnazione a `INTEGER` arrotonda (round-half-even) → la
   quantizzazione a 16 bit fa parte della dinamica.
2. **Hebb, Kandel e retrodiffusione leggono `sp(li, …)` e `sp(0, …)`** invece di
   `sp(t(li), …)`: correlano gli slot fisici del buffer, quindi il ritardo effettivo
   ruota ciclicamente. Probabile bug.
3. **Kandel**: `li = wl(a)` è applicato al neurone del loop esterno ma `a` è l'indice
   del loop interno (indici scambiati?).
4. **Retrodiffusione, seconda parte**: l'indice `a = ab + ac·le + ad·le²` sembra avere
   gli assi invertiti rispetto all'enumerazione di `w` (x è il più significativo), e
   `GOTO rit3` sul neurone centrale esce da tutti e tre i loop interni.
5. **Neuroni morti**: vengono saltati ma il loro slot `sp(t(0))` non viene azzerato,
   quindi continuano a "emettere" le ultime `lv+1` attività in modo periodico.
6. **`datelettr`**: `LOOP UNTIL p = nr − 1` non controlla l'ultimo elettrodo e con
   `nr = 1` non termina.
7. **Soglia**: l'aggiornamento è moltiplicativo, una soglia arrivata a 0 resta 0.
8. **`wlw`** è identico per tutti i neuroni (basta `wl`).
9. **RNG**: per una riproduzione bit-exact serve emulare `RND`/`RANDOMIZE` di QB
   (LCG a 24 bit) e l'ordine esatto delle chiamate.

---

## 3. Scelta del linguaggio

**Raccomandazione: Python 3.12+ con NumPy, accelerato con Numba dove serve.**

- Il modello è *stencil* su un toro 3D: con `np.roll` (o una convoluzione) attivazione
  e Hebb diventano poche righe vettorizzate e leggibili, vicine alle formule.
- L'obiettivo è **scientifico** (verificare se lo stato caotico persiste e se la
  rete apprende): servono analisi spettrale, esponenti di Lyapunov, entropia,
  sweep di parametri, notebook → l'ecosistema Python (SciPy, pandas, Jupyter,
  matplotlib/PyVista per il 3D) è il più adatto.
- Le parti non vettorizzabili (Kandel O(nci²), versione legacy cella-per-cella)
  si compilano con **Numba**; un domani si passa a GPU con CuPy/JAX quasi senza
  modifiche.
- Dimensioni del problema (≤ 1000 neuroni × ≤ 342 sinapsi) piccole: le
  prestazioni non impongono C++/Rust.

Alternative valutate: **C#/.NET 8** (continuità con il porting esistente, buono per
app desktop, ecosistema scientifico povero); **Julia** (ottimo per simulazioni, meno
diffuso); **Rust** (prestazioni e sicurezza, ma sviluppo più lento per un progetto
esplorativo). Se in futuro servisse una GUI interattiva, il core Python può essere
esposto a un frontend web (es. Panel/Dash o un viewer three.js).

---

## 4. Piano di lavoro

### Fase 0 — Specifica (archeologia del codice)
- `docs/spec.md`: formule esatte di ogni `SUB`, tabella variabili QB → nomi
  moderni, ordine delle operazioni, convenzioni di indicizzazione, elenco delle
  anomalie (§2) con decisione presa per ciascuna.
- Conversione di `AUTC6.BAS` e `INFO_AUTCELL2.TXT` in UTF-8 per la lettura.

### Fase 1 — Riferimento "golden"
- Eseguire l'originale con **QB64** (compila QuickBASIC quasi senza modifiche) o
  QuickBASIC 4.5 in **DOSBox**, sostituendo gli `INPUT` con parametri fissi.
- Salvare per un insieme di configurazioni (incluse quelle "caotiche" documentate)
  le tracce di riferimento: attività globale, attività/soglie per neurone, pesi
  degli elettrodi, per i primi N cicli.
- Lettori Python dei file `.UC3/.A0x` per riusare eventuali dati storici.

### Fase 2 — Port fedele (`legacy`)
- Implementazione cella-per-cella (Numba) che riproduce aritmetica a 16 bit,
  arrotondamenti, RNG QB e anomalie.
- Test di regressione contro le tracce golden: prima i primi cicli bit-exact, poi
  confronto statistico sul lungo periodo (il sistema è caotico: le traiettorie
  divergono comunque al minimo scarto).

### Fase 3 — Core moderno (`modern`)
- Stato in `float32`, kernel vettorizzati, RNG `numpy.random.Generator` con seme.
- Ritardi corretti (`t(li)`), indici corretti, neuroni morti silenziati;
  ogni correzione attivabile/disattivabile tramite flag per misurarne l'effetto.
- Configurazione dichiarativa (TOML/YAML validata con pydantic), CLI (`autcell run
  config.toml`), output in **HDF5/Zarr** con metadati e checkpoint/resume.
- Test unitari (pytest) per topologia, buffer dei ritardi, ogni regola di
  plasticità; test di proprietà (simmetria `w(vicino, nci−a)`, conservazione
  del numero di sinapsi nell'istogramma, ecc.).

### Fase 4 — Analisi
- Notebook/strumenti per: spettro di potenza dell'attività globale, esponente di
  Lyapunov massimo, entropia, attrattori (spazio delle fasi, come la finestra 3D
  del porting .NET), statistiche dei pesi per livello, conteggio apoptosi.
- Sweep di parametri parallelo (equivalente moderno di **AutSeq**, i parametri
  `*i/*f/inter*`) con mappa delle regioni caotiche / periodiche / morte.

### Fase 5 — Visualizzazione ed estensioni
- Viewer 3D dell'attività (PyVista o web), grafici live.
- Stimoli esterni (già sperimentati nel porting .NET), verifica della capacità di
  apprendimento, eventuale backend GPU.

### Struttura prevista
```
autcell/            # pacchetto Python
  topology.py       # toro 3D, vicinato, livelli, indici
  state.py          # stato e buffer dei ritardi
  dynamics.py       # attivazione A/F, soglia, apoptosi
  plasticity/       # hebb.py, kandel.py, retro.py
  legacy/           # port fedele + RNG QB + lettori file .UC3/.A0x
  io.py, config.py, cli.py
  analysis/         # spettri, Lyapunov, entropia, sweep
tests/              # unit + regressione contro tracce golden
reference/          # harness QB64 e tracce golden
docs/spec.md
```

---

## 5. Stato

Solo pianificazione: nessun codice nuovo ancora scritto. Il codice VB.NET e QB
originale è invariato.
