# AutCell — automa cellulare 3D di neuroni

AutCell simula una rete di neuroni disposti su un reticolo 3D, come un automa cellulare:
ogni neurone riceve dai vicini con un ritardo proporzionale alla distanza, ha una soglia
che si adatta, una membrana con memoria, può morire (apoptosi) e le sue sinapsi cambiano
con l'esperienza (Hebb, facilitazione eterosinaptica, un fattore "ormonale" che si diffonde).
Il progetto è nato in QuickBASIC (1990–2002) ed è stato riscritto da zero in Python
(NumPy, backend Numba) nel dicembre 2026; il codice storico è in [`Legacy/`](Legacy/README.md).

**Obiettivo**: una rete che sappia **eseguire compiti e imparare**, e verificare se la sua
attività globale **somiglia a quella di un cervello reale** (un EEG). L'EEG è una
conseguenza da controllare, non l'obiettivo da ottimizzare.

## Dove siamo (5 dicembre 2026)

- **La rete sa calcolare** al bordo del caos: con guadagno ≈ 3,9, inibizione ≈ 0,62 e
  membrana veloce ricorda gli ingressi degli ultimi ~25–35 cicli (memory capacity 27 a 16³,
  ~35 a 48³) ed esegue compiti non lineari. Configurazione:
  [`configs/ga7-migliore.toml`](configs/ga7-migliore.toml).
- **Non genera da sola un EEG mentre calcola**: senza un ingresso comune l'attività media è
  piatta; con un "talamo" esterno lento l'EEG è realistico ma è l'ingresso copiato. Manca un
  meccanismo interno di sincronia.
- **Sui tempi lunghi** (centinaia di cicli: accumulo di evidenze, memoria di lavoro, ritmo,
  contesto) vincono invece le reti con α diverso per ogni neurone: la memoria lunga sta
  nelle variabili lente dei singoli neuroni (soglia adattiva, membrana), non nei pesi.
  Neanche qui l'EEG compare come conseguenza.
- **Breve e lungo insieme non si ottengono** con i parametri attuali: un algoritmo genetico
  che premia entrambi non trova niente di meglio delle reti già note. Un buon compromesso è
  la ricetta del primo punto con una membrana appena più lenta (α 0,91).
- **Prossimi passi** ([piano](docs/proposte/2026-12-05-piano.md)): verificare che la soglia
  sia la causa della memoria lunga, poi i ritardi di conduzione
  ([bRain](docs/proposte/2017-bRain.md)) e l'apprendimento per tentativi ed errori senza
  back-propagation ([regola a tre fattori](docs/proposte/2026-12-05-tre-fattori.md)).

Tutti gli esperimenti, con dati, script e grafici, sono in
[`docs/esperimenti/`](docs/esperimenti/README.md) (sintesi e "baseline 2"); il filo del
ragionamento è nel [diario](docs/DIARIO.md); il modello, con le motivazioni di ogni
modifica, è in [`docs/model.md`](docs/model.md).

## Contenuto del repository

| Cartella | Contenuto |
|---|---|
| `autcell/` | il modello in Python: simulazione, plasticità, analisi, visualizzatore |
| `configs/` | configurazioni (TOML), tra cui la rete di riferimento `ga7-migliore.toml` |
| `tests/` | test (pytest) |
| `docs/model.md` | specifica del modello: equazioni, parametri, motivazioni, differenze dall'originale |
| `docs/membrana.md` | la membrana con memoria: perché, paralleli biologici, risultati |
| `docs/esperimenti/` | gli esperimenti: [sintesi](docs/esperimenti/README.md) e un report per cartella |
| `docs/DIARIO.md` | il diario degli esperimenti: obiettivo, perché, risultato, conseguenza |
| `docs/proposte/` | modifiche al modello proposte e non ancora fatte |
| `docs/prestazioni.md` | backend e misure di velocità (Raspberry Pi 4, Mac M1) |
| `docs/visualizzatore.md` | il visualizzatore 3D in tempo reale |
| `Legacy/` | codice storico (QuickBASIC, VB.NET, C#) e piano di riscrittura iniziale |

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

Sui Mac Apple Silicon c'è anche il backend `mlx`, sulla GPU (`pip install -e '.[gpu]'`,
poi `--set run.backend=mlx`): conviene per le reti grandi, vedi `docs/prestazioni.md`.
Per far girare molte reti insieme c'è `BatchSimulation`, con MLX (`autcell/mlx_batch.py`)
o con JAX sulle GPU Nvidia (`autcell/jax_batch.py`, `pip install 'jax[cuda12]'`; prova su
Colab con `docs/esperimenti/2026-12-03-velocita/colab_jax.ipynb`).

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

## Struttura del codice

```
autcell/
  config.py         # parametri e validazione (dataclass + TOML)
  topology.py       # griglia, offset del vicinato, livelli, spostamenti
  state.py          # stato della rete e inizializzazione
  dynamics.py       # ritardi, attivazione (ampiezza o frequenza), membrana, soglia, apoptosi
  plasticity/       # hebb.py, kandel.py, retro.py, apply.py
  simulation.py     # ciclo principale (riferimento NumPy)
  numba_backend.py  # ciclo completo in un kernel Numba (run.backend = "numba")
  mlx_backend.py    # ciclo sulla GPU dei Mac con MLX (run.backend = "mlx")
  mlx_batch.py      # più reti insieme sulla GPU (BatchSimulation)
  jax_batch.py      # la stessa BatchSimulation con JAX (GPU Nvidia)
  batch_common.py   # parti comuni ai backend a batch
  probes.py         # attività globale, istogrammi, elettrodi
  io.py             # checkpoint e risultati
  cli.py            # comando `autcell`
  analysis/         # dinamica e Lyapunov, memory capacity, compiti non lineari e di tempi lunghi
  viewer/           # visualizzatore 3D (server HTTP + pagina web)
```

---

## Scelte di fondo

Le due domande aperte del piano di riscrittura, con le risposte di Daniele (5 dicembre 2026).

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

## Storia

- 1990–2002: AutCell in QuickBASIC; 2015: porting in VB.NET con visualizzatore OpenGL
  (tag `originale-2015`). Tutto in [`Legacy/`](Legacy/README.md), con il modello
  originale descritto per esteso e il piano della riscrittura scritto all'inizio del lavoro.
- 2–3 dicembre 2026: riscrittura in Python e primi esperimenti sul modello originale: reti
  vive e debolmente caotiche, nessuno spettro 1/f (tag `baseline-2026-12-03`).
- 3–5 dicembre 2026: membrana con memoria, backend Numba, compiti di memoria e calcolo,
  talamo esterno, GA sulle prestazioni, visualizzatore (tag `baseline-2026-12-05`).
