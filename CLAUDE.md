# AutCell — note per Claude Code

Questo file viene letto all'avvio da Claude Code, su qualunque macchina. Contiene lo
stato del lavoro, le regole e le trappole note. **Tienilo aggiornato** alla fine di ogni
blocco di lavoro (stato, prossimi passi, nuove lezioni).

Lingua: il proprietario scrive in italiano. Rispondi in italiano; documentazione e
messaggi di commit in italiano.

## Il progetto

AutCell nasce nel 2002 (QuickBASIC, poi VB.NET nel 2015) come simulazione di un
cervello: automa cellulare 3D di neuroni con soglia adattiva, ritardi assonali e
plasticità sinaptica. Il pacchetto Python `autcell/` è la riscrittura di riferimento in
NumPy. Il codice VB.NET e QB originale (in `Legacy/`: `AutCell_*`, `OriginalQB`, `ViewPortOpenGL`) è
storico: **non modificarlo**.

- Presentazione, stato e installazione: `README.md`; piano di riscrittura iniziale e modello originale: `Legacy/README.md`
- Specifica del modello, con le motivazioni di ogni modifica e la cronologia (§10):
  `docs/model.md`. Quando cambi il modello aggiornala, scrivendo sempre il perché.
- Esperimenti (sintesi di tutti, in ordine cronologico, e indice): `docs/esperimenti/README.md`
- Membrana con memoria (motivazione biologica): `docs/membrana.md`
- Backend e prestazioni: `docs/prestazioni.md`
- Letteratura collegata a ogni esperimento: `docs/letteratura.md`; proposte che ne derivano
  in `docs/proposte/2026-12-09-oltre.md`
- Proposte di modifiche non ancora fatte: `docs/proposte/` (quando una proposta entra
  nel modello, spostane la descrizione in `docs/model.md` e segnala lo stato nella proposta)

## Obiettivo attuale

Trovare configurazioni che siano: **vive**; **debolmente caotiche** (λ ≈ 0,02–0,2 per
ciclo), così da poter apprendere; con un'attività globale **simile a un EEG umano a
riposo** (fondo 1/f^β con β 1–2, ritmo con ampiezza che va e viene). Poi verificare che
sappiano **apprendere** (memoria degli ingressi, reservoir computing).

## Stato (aggiornato al 9 dicembre 2026)

- Tag `originale-2015`: codice VB.NET di partenza. Tag `baseline-2026-12-03`: master con
  modello NumPy ed esperimenti prima delle modifiche alla dinamica.
- Tag `baseline-2026-12-05` (**baseline 2**): master dopo gli esperimenti 6–19, con membrana,
  Numba, visualizzatore; prima dei ritardi di conduzione. Riferimento `configs/ga7-migliore.toml`;
  sintesi in `docs/esperimenti/README.md` ("La baseline 2").
- Tag `baseline-2026-12-06` (**baseline 3**): master dopo gli esperimenti 20–22 (batteria
  completa, η e λ della soglia), prima dei ritardi di bRain. Riferimenti
  `configs/baseline3-alfa-eterogeneo.toml` (α 0,1–1: 0,810 sulla batteria a 32³) e
  `configs/baseline3-prestazioni-a091.toml`; sintesi in `docs/esperimenti/README.md`
  ("La baseline 3").
- Tag `baseline-2026-12-07` (**baseline 4**): master dopo gli esperimenti 23–27 (ritardi di
  bRain). Riferimento `configs/baseline4-alfa-j2.toml` (α 0,1–1 con `delay_jitter = 2`:
  0,84 a 16³ su 6 semi, **0,86** a 32³); sintesi in `docs/esperimenti/README.md`
  ("La baseline 4").
- Tag `baseline-2026-12-08` (**baseline 5**): master dopo gli esperimenti 28–33 (GA con i
  ritardi, due popolazioni). Rete di riferimento: **moduli 50/50 a 32³** (lenta = rete lunga
  del GA, veloce = rete breve; **0,894** su 4 semi, batteria v2). La config toml non esprime
  due popolazioni: `configs/baseline5-moduli-lenta.toml` è la sola lenta, la veloce si
  aggiunge con `Mista` di `docs/esperimenti/2026-12-08-due-popolazioni/popolazioni.py`
  (`SPEC = ("moduli", 0.5)`); sintesi in `docs/esperimenti/README.md` ("La baseline 5").
- **Baseline**: reti vive e debolmente caotiche, ma nessuno spettro 1/f (β sempre
  negativo), tetto di fitness 0,55. Causa: nessun processo lento nel modello.
- **Membrana** (in master dal 3 dicembre, PR #2): `neuron.membrane_alpha`,
  potenziale di membrana con perdita `V = (1 − α)·V_prec + α·net`, `y = σ((V − θ)/s)`.
  α = 1 (default) è identico alla baseline bit per bit. Anche `autcell lyapunov` è stato
  corretto (vale per tutto lo stato).
- Risultati con la membrana (`docs/esperimenti/2026-12-03-membrana-test/`,
  `2026-12-03-evolutivo-membrana/`):
  - ricetta: guadagno 18–33, **α 0,29–0,35**, inibizione 65%, refrattario 2,6, pendenza
    ~3,3, solo Hebb, modalità ampiezza, soglia moltiplicativa → β 1,3–2,0, λ 0,07–0,15;
  - **fragile**: con altri semi casuali solo **5 run su 20** hanno un vero spettro da EEG
    (con la fitness v4; la v3 ne contava 13, ma 8 erano gobbe), λ varia da 0,003 a 0,50 e
    circa 1 su 4 si congela lentamente (il seme 4 uccide tutte le reti).
- **Fitness v4** (`docs/esperimenti/2026-12-03-fitness-v4/eegscore4.py`): aggiunge
  β_basso, la pendenza sotto il picco (0,003–0,03 cicli⁻¹), come fattore moltiplicativo;
  azzera le gobbe e lascia invariati gli EEG sintetici. Con la v4 le reti del giro 4 a
  fitness ≥ 0,99 sono 13 su 24, tutte sulla ricetta. Usare la v4 da qui in avanti.

- **Giro 5, "GA robusta"** (in master, PR #4;
  `docs/esperimenti/2026-12-03-ga-robusta/`): 4 semi per individuo, fitness = minimo,
  32³, 10.000 cicli, Numba. **Risultato negativo**: nessuna rete robusta (miglior minimo
  0,31, nessuna con 3 semi buoni su 4). A 32³ la ricetta del giro 4 è troppo caotica
  (λ mediana 0,36) e perde gli stati up/down; il GA alza l'inibizione fino al limite del
  gene (0,75). Soprattutto: **a 32³ il transitorio dura ~4.000 cicli** e la fitness v4
  **premia rampe e derive lente** (quarto imbroglio): il "migliore" era una rete quasi
  ferma che deriva. La verifica con i semi 4–7 non è stata fatta.

- **Velocità** (in master, PR #2): backend
  Numba (`run.backend = "numba"`, `autcell/numba_backend.py`), 5–7× più veloce di NumPy
  con 4 thread, solo Hebb; `run.weight_stats_every`. Dettagli: `docs/prestazioni.md`.
  Backend MLX per la GPU del Mac (`run.backend = "mlx"`, `autcell/mlx_backend.py`,
  in master, PR #24, 6 dicembre): testato contro NumPy sulla CPU del Pi (`mlx[cpu]`,
  ~2× più lento di Numba lì). Sulla GPU dell'M1 (6 dicembre): da solo più lento di Numba
  a 16³ (0,48 contro 0,22 ms/ciclo), pari a 32³, ~20% più veloce da 48³; in parallelo a
  32³ 4 processi MLX ≈ 8 Numba (~1.300 cicli/s), **3 MLX + 5 Numba ~1.930 cicli/s**
  (+50%). Tabelle in `docs/prestazioni.md`. `autcell/mlx_batch.py` (in master, PR #26): `BatchSimulation`, B reti con
  la stessa griglia e parametri diversi avanzate insieme, ingresso sulla GPU, più cicli per
  sincronizzazione (`run(T, U, masks, amps, pick, quiet, chunk)`); test contro NumPy in
  `tests/test_batch.py`. Dal 9 dicembre (esp. 36) MLX supporta anche `gain_map`/`th_rate_map`
  (due popolazioni, baseline 5: 4,6 ms/ciclo a 32³ contro 6,5 di Numba) e il batch i ritardi
  eterogenei e le mappe per neurone: `BatchSimulation.from_simulations(sims)` parte da reti
  costruite a mano (classe `Mista`); l'ampiezza d'ingresso per neurone va messa nelle maschere
  (B × C × N). Dal 9 dicembre lo stesso in JAX (`jax_batch.py`): baseline 4 e 5 su Nvidia;
  notebook `colab_jax.ipynb` pronto anche per Kaggle (due T4), con baseline ed esp. 36. Misure sul Mac (6 dicembre, `efe5d6a`): con chunk 64 una
  rete sola batte Numba anche a 16³ (0,14 contro 0,22 ms/ciclo) e 32³ (0,86 contro 1,11);
  il batch satura a B ≈ 8 (~11.000 reti·cicli/s a 16³, ~1.550 a 32³, +20% su 8 Numba);
  **batch MLX + 5 Numba × 1 thread: ~17.200 a 16³ (×1,9), ~2.240 a 32³ (×1,75)**.
  **JAX su Kaggle** (9 dicembre, 2 GPU T4): a 32³ B 1 chunk 64 **0,150 ms/ciclo**
  (6.650 cicli/s per GPU, ~13.200 con due: ×10 sull'M1, ×110 sul Pi); il batch non aiuta (B 4: 0,208
  ms per rete); chunk 1 costa 2,76 ms. Seconda serie: **4 processi B 1 sulla stessa T4 ~9.170**
  (×1,38); chunk 256 peggio di 64; **a 16³ il batch rende moltissimo** (B 256: ~68.800
  reti·cicli/s, ×6 sull'M1), a 32³ è quasi piatto, a 64³ 1,82 ms/ciclo (×3,7 sull'M1); baseline 4 0,197 ms, baseline 5
  0,240 ms (~8.540 reti·cicli/s con due T4, ×12 sull'M1). Su Nvidia: 16³ batch grande; 32³ B 1 e più
  processi per GPU; 64³ una rete per processo. Tabelle in `docs/prestazioni.md`.
  `autcell/jax_batch.py` (in master, PR #27, 7 dicembre): la stessa `BatchSimulation`
  con JAX per le GPU Nvidia (`lax.scan` per blocco di cicli, stato sempre sulla GPU);
  stessi test, parametrizzati su mlx e jax; le parti comuni (compatibilità, parametri,
  stato impilato) stanno in `autcell/batch_common.py`. Connessioni lontane sì, `delay_jitter` no. Sul Pi resta Numba: JAX è più veloce su un core
  solo (16³ 3,1 contro 4,8 ms/ciclo) ma con 4 processi rende meno (600 contro 740 cicli/s).
  Prova su GPU con `velocita/colab_jax.ipynb` (Colab, T4 gratuita).

- **Stimoli e memoria** (in master, branch `claude/stimoli`): corrente esterna
  `Simulation.ext` (`docs/model.md` §3.5) e memory capacity (`autcell/analysis/memory.py`).
  Primo risultato (`docs/esperimenti/2026-12-03-memoria/`): la memoria lineare **cala con
  il caos**; massima (MC ≈ 25) nelle reti ordinate ma vive (A, guadagno 3–4, λ ≈ −0,01),
  minima nella ricetta EEG (MC 3–5). Spettro da EEG e memoria sembrano in tensione.
- **Compiti non lineari** (branch `claude/notte`, `autcell/analysis/tasks.py`,
  `docs/esperimenti/2026-12-03-nonlineare/`): capacità quadratica e incrociata, XOR
  ritardato, NARMA-10. Anche queste sono massime nelle reti ordinate ma vive (A guadagno
  4: NARMA-10 errore 0,25) e calano con il caos: il massimo non si sposta.
- **Giro 6 "EEG + memoria" e mappa** (branch `claude/notte`,
  `docs/esperimenti/2026-12-03-eeg-memoria/`, Pi 4, notte 3–4 dicembre): GA con fitness
  EEG v4 × cancello largo × MC/20 (18 generazioni) e mappa guadagno × α × inibizione
  (728 run). **Nessuna rete con spettro da EEG e memoria**; il GA ritrova le rampe
  (quinto imbroglio: serve la penalità per la deriva). La memoria convive con un ritmo
  (guadagno 6, α 0,5, inibizione 0,5: MC 11–19, oscillazione a ~0,1 cicli⁻¹) ma non con
  il fondo 1/f. Ipotesi: sincronia contro diversità.
- **EEG sotto carico** (esp. 14, `claude/carico`) e **α eterogeneo** (esp. 15,
  `claude/alfa-eterogeneo`, nuovo parametro `neuron.membrane_alpha_min`): le prestazioni
  le predice |λ| sotto carico, non l'EEG. α eterogeneo dà un fondo quasi 1/f e porta le
  reti al bordo del caos, ma con fluttuazioni minuscole (manca la sincronia). Diario del
  ragionamento in `docs/DIARIO.md`.
- **Talamo** (esp. 16–17, solo negli script degli esperimenti, non nel modello): una
  corrente comune lenta e debole (OU, τ 20, k 0,05) sul 50% dei neuroni dà EEG ≥ 0,7 su
  tutti i semi con prestazione 0,81 e MC 24 (g 4 inh 0,65 α 1), ma il fondo è copiato
  dall'ingresso. Proposta bRain del 2017 in `docs/proposte/2017-bRain.md` (PR #9).
- **GA sulle prestazioni** (esp. 18, `claude/ga-prestazioni`): con il talamo sul 50% il
  massimo è g 3,9 inh 0,62 α 1 (prestazione 0,85, MC 27, λ ≈ 0); l'α eterogeneo non aiuta i
  compiti. Esp. 19 (`claude/ga-prestazioni`): la ricetta regge a 32³ e 48³ e la memoria
  cresce (MC 33–36 a 48³), ma con il talamo l'attività media è per l'88–98% il talamo
  copiato: l'EEG alto misura l'ingresso, non la rete. Senza talamo EEG 0 a ogni dimensione.
- **Compiti lunghi** (esp. 20, `autcell/analysis/long_tasks.py`: accumulo, memoria di lavoro,
  ritmo, contesto): su centinaia di cicli vincono le reti con α eterogeneo (MC 12–18), non la
  ricetta della baseline 2 (MC 29). La memoria lunga sta nella soglia adattiva (regola
  moltiplicativa = quasi un integratore) e nella membrana, non nei pesi. L'EEG non compare.
  I prossimi GA dovrebbero premiare insieme compiti brevi e lunghi.
- **GA sulla batteria completa** (esp. 21, `docs/esperimenti/2026-12-05-ga-batteria/`,
  fitness (brevi + lunghi)/2): il GA non supera la α 0,1–1 della prova 20 (conferma su 4
  semi, run lunghi: 0,766); conflitto breve/lungo duro con i 4 geni attuali. Ricetta
  utile: prestazioni con **α 0,91** (MC 28, memoria di lavoro 0,86 a 400–700 cicli).
- **Soglia come causa** (esp. 22, `docs/esperimenti/2026-12-06-soglia/`, parametri
  `neuron.threshold_rate` η e `neuron.threshold_leak` λ, default identici all'originale):
  la memoria lunga ha **due magazzini ridondanti**, la soglia adattiva e i pesi di Hebb.
  Con la soglia che dimentica (λ 1/20) la tengono i pesi (0,89 a 400–700 cicli nella rete
  del GA); togliendo soglia e Hebb va al caso. Corregge "non nei pesi" della prova 20.
  η 2 → caos; η 0,5 → MC 29 e memoria lunga 0,61 nella rete delle prestazioni.
- **Lettore** dei compiti spiegato in `docs/model.md` §7.2; sigle dei punteggi (S v2, L, MC300, C2,
  memoria di lavoro, ritmo, EEG, picco) nel glossario §7.3. Compiti brevi: 1.000 neuroni
  fra tutti (~20% riceve l'ingresso); compiti lunghi: 500 senza ingresso.
- **Ritardi assonali** (esp. 23, `docs/esperimenti/2026-12-06-ritardi/`): esistono da
  sempre (`docs/model.md` §2, un ciclo per livello); fino al 21 tutti con `grid.levels = 1`.
  Opzione `grid.delays` ('level' o 'unit' = ritardo 1 per tutti). Guadagno da ricalibrare
  g·√(26/K)·c. Senza ritardi un intorno grande dà l'alternanza a periodo 2; con i ritardi
  un ritmo collettivo proprio di periodo 4–5 cicli (χ² 0,94 a 3 livelli, MC 15), regolare,
  non un EEG. Indizio: 2 livelli con ritardi c 2, fondo a raffiche sotto carico (EEG 0,52,
  MC 24) senza talamo. Velocità: 7 / 25 / 73 ms/ciclo a 1 / 2 / 3 livelli (Pi carico).
- **Ritardi e compiti** (esp. 24, `docs/esperimenti/2026-12-06-ritardi-compiti/`): a parità
  di vicini (2 livelli) i ritardi aiutano (MC 21–25 contro 9–14, niente periodo 2), ma
  **1 livello vince sempre** sulla batteria ((S+L)/2 0,71 e 0,78 contro ≤ 0,61): con 124
  vicini si perdono il ritmo nel silenzio e la memoria lunga. Il fondo a raffiche si
  riproduce (EEG 0,52, β ≈ −2, 1%) e costa prestazioni. Poi le sequenze (esp. 25), poi poche connessioni lontane con ritardo sopra l'intorno locale.
- **Sequenze** (esp. 25, `docs/esperimenti/2026-12-06-sequenze/`, compiti
  `sequence_order` e `second_order` in `autcell/analysis/long_tasks.py`): le reti a 1
  livello ricordano l'ordine di 4 simboli sopra il caso (0,44–0,59 contro 0,25) ma con la
  curva a U della posizione seriale (primo e ultimo 0,55–0,90, in mezzo 0,26–0,40), per
  150–300 cicli; classifica come la memoria lunga (α 0,1–1 davanti). Secondo ordine
  A B A C troppo facile (~1). EEG alto solo dal ritmo dei simboli. Prossimo: poche
  connessioni lontane con ritardo, criterio posizioni 2–3 sopra 0,4.
- **Connessioni lontane** (esp. 26, `docs/esperimenti/2026-12-06-lontane/`, opzione
  `grid.long_range`/`long_min`/`long_max`/`long_delays`/`long_seed`, `model.md` §1.1):
  M sinapsi lontane per neurone (distanza 4–7) **peggiorano l'ordine** (posizioni 2–3
  0,40 → 0,33) ma con ritardo = distanza **alzano la MC** (28,8 → 49 nella rete delle
  prestazioni, tetto della misura 51; con ritardo 1 nessun guadagno); cala la memoria
  lunga, (S+L)/2 non migliora.
- **Ritardi eterogenei** (esp. 27, `docs/esperimenti/2026-12-07-ritardi-var/`, opzione
  `grid.delay_jitter`/`delay_seed`, `model.md` §2; non nei batch MLX/JAX): ogni sinapsi ha
  ritardo base + 0–J cicli. α 0,1–1 con J 2: MC 17,6 → 27, memoria lunga 0,87,
  **(S+L)/2 0,84** (con M 4 **0,85**, record, su tutti i semi); nella rete delle
  prestazioni la memoria lunga crolla. Ordine invariato. **Confermata** (semi 3–5: 0,84 contro
  0,74, 6 semi su 6; 32³ semi 0–1: **0,86** contro 0,79, record): ricetta adottata α 0,1–1 J 2
  **senza** M (M 4 J 2 crolla su un seme per un'oscillazione lenta). Prossimo: MC con
  ritardi lunghi (tetto attuale 51).
- **MC lunga** (esp. 28, `docs/esperimenti/2026-12-07-mc-lunga/`): ritardi fino a 300,
  4.000 neuroni letti, 30.000 cicli. Prestazioni J 2 **MC300 64,5** (49 vecchia), baseline 4
  a 32³ **56,2** (39), α M0 16³ 26,5. Memoria a scalino (prestazioni) o a coda lunga (α); il
  limite è la rete (1.000 → 4.000 letti: +4–13%), C2 cresce coi lettori. S della batteria
  (`min(MC/25,1)`) non vede più le differenze: da rivedere.
- **Punteggio breve v2** (`autcell.analysis.tasks.capacity_scores`/`short_score_v2`, dal 7
  dicembre): S v2 = media di min(MC300/60, 1), min(C2/200, 1), 1 − NARMA-10, su 30.000 cicli con
  1.000 neuroni letti. Batteria = (S v2 + L)/2.
- **GA con i ritardi** (esp. 29, `docs/esperimenti/2026-12-07-ga-ritardi/`, `ga9.py`): geni
  guadagno, inibizione, α, rapporto α, η, J, M; 6 generazioni, 496 run. Migliore 0,810 sui semi
  0–1 (α 0,04–0,49, η 0,58, J 4 M 5). Tre famiglie: lunga (J4 M5), breve (prestazioni J4 M2,
  C2 180), equilibrata (J3 M5). **Conferma** (esp. 30, `conferma9.py`, semi 2–5): tutte e tre
  battono la baseline 4 su ogni seme (0,79–0,81 contro 0,74); a 32³ la lunga fa **0,818**
  contro 0,789 (record v2). Le famiglie con M 5 oscillano sul seme 5 (periodo ~40), α M4 J2
  crolla di nuovo sul seme 3: le connessioni lontane portano un rischio di sincronia.
- **Due popolazioni** (esp. 31, fase B, `docs/esperimenti/2026-12-08-due-popolazioni/`,
  `popolazioni.py`): guadagno ed η per neurone (`Simulation.gain_map`/`th_rate_map`, None
  = come prima; NumPy e Numba, MLX li rifiuta). Rete lunga J4 M5 con una parte dei neuroni
  che prende i geni della breve. Ogni miscela batte entrambe le pure su 6 semi: moduli
  50/50 (due metà del cubo) **0,856**, mista 25% 0,847 (L 0,94, S2 0,75), contro 0,80.
  Niente oscillazioni. **Moduli e scala** (esp. 32, `2026-12-08-moduli-scala/scala.py`): a 32³
  moduli 50/50 **0,893** (record; S2 0,86, L 0,93, MC300 64) contro 0,818 della lunga pura; a
  16³ moduli 25 0,864. I moduli battono i neuroni sparsi a ogni quota. **Conferma** (esp. 33,
  `2026-12-08-conferma-moduli/`): moduli 50/50 a 32³ **0,894 su 4 semi** (0,890–0,900), +0,074–0,083
  sulla lunga pura a ogni seme; i moduli 25 a 32³ fanno 0,857 e su un seme oscillano (periodo ~120).
  È la **baseline 5** (tag `baseline-2026-12-08`); la config toml non sa ancora esprimere due popolazioni.
  **Moduli isolati** (esp. 34, `2026-12-08-moduli-isolati/`, lettori per modulo nello stesso run): isolare i moduli
  costa 0,010 (0,883), meno del taglio casuale dello stesso numero di sinapsi (0,878). Da solo il modulo veloce
  ha S2 0,91 e L 0,77, il lento S2 0,75 e L 0,95; il guadagno viene dal lettore che legge entrambi.
  **Moduli piccoli** (esp. 35, `2026-12-09-moduli-piccoli/`): a parità di quota la forma conta poco (4 lastre
  0,889, scacchiere di 8 e 64 cubi 0,883, contro 0,893 delle 2 lastre). Memoria del Pi: a 32³ al massimo 2 processi
  (con 3 il kernel ne ha ucciso uno).
- **Il ritmo è un orologio** (esp. 36, `docs/esperimenti/2026-12-09-ritmo-orologio/`, in master): il "ritmo nel silenzio" (compito ritmo P 60) era un **imbroglio**.
  Nel silenzio la fase dipende solo dal tempo trascorso dall'ultimo battito, e il lettore (che
  normalizza ogni neurone) lo ricava da variazioni di 10⁻⁵ mentre la rete si ferma. Nuovo
  **`long_tasks.score_rhythm_v2`** (rumore di lettura 0,003 − periodo finto 1,37·P o 0,73·P):
  oscillatori sintetici 0,9, orologi 0. Tutte le baseline 3–5 scendono da ~0,99 a 0,00–0,08;
  punteggi (S+L)/2 delle prove 21–35 gonfiati di ~0,16 (`batteria_v2.py`: baseline 5 0,894 → **0,730**, lenta pura 0,652, baseline 4 0,623), ordine invariato.
  **La baseline 5 senza ingresso si congela** a un punto fisso (attività 0,29, Δ ~10⁻⁸), le
  baseline 3–4 no (Δ ~10⁻³). Usare la v2 da qui in avanti.
- **GA sulle due popolazioni** (esp. 37, `docs/esperimenti/2026-12-09-ga-popolazioni/`, branch
  `claude/ga-popolazioni`): primo GA su **Kaggle** (2 × T4, JAX, `GA10_BACKEND=jax`, notebook
  `kaggle_ga10.ipynb`), 672 run a 32³ in 49 minuti. Vincitore `cb5bc76a56` 0,767/0,768 sui semi
  0–1 contro 0,733/0,725 della baseline 5 (batteria con ritmo v2), tutto in memoria breve; lenta
  con guadagno 4,77. **Baseline 6** (provvisoria, conferma `conferma10.py` sui semi 2–5 da fare;
  tag `baseline-2026-12-09` al merge): `configs/baseline6-popolazioni-lenta.toml` (sola lenta) +
  `Mista`, sezione "La baseline 6" in `docs/esperimenti/README.md`.
- **Modello completo M1–M8** (9 dicembre, PR #51, proposta `docs/proposte/2026-12-09-modello-completo.md`):
  tutto spento per default e bit-identico, test di confronto Numba/JAX con NumPy, sezioni in `docs/model.md`
  ("Il modello in breve" e tabella dei backend in §6.1). M1 rumore `neuron.noise_sigma` (hash a contatore,
  `autcell/noise.py`) + misura m (`autcell/analysis/branching.py`, stimatore MR); M2 `[[populations]]`
  (`autcell/populations.py`; **`configs/baseline5.toml` e `baseline6.toml` sono le reti complete**, identiche
  bit per bit a `Mista`); M3 STP `[synapse] stp`; M4 `plasticity.normalize`; M5 `grid.long_mode =
  "per_neuron"`; M6 `plasticity.three_factor` + `Simulation.modulator`; M7 `plasticity.temporal`; M8
  `synapse.nmda`. MLX rifiuta M3, M4, M6–M8 (e M1 nel batch). Convalide: esp. 38 (rumore, Pi 16³), esp. 39
  (una aggiunta alla volta sulla baseline 6, `docs/esperimenti/2026-12-10-varianti/varianti.py`).
- **Rumore intrinseco** (esp. 38, `docs/esperimenti/2026-12-09-rumore/`, branch `claude/modello-m1`,
  Pi 16³): `neuron.noise_sigma` distrugge le capacità della baseline 6 anche a σ 0,01 (0,766 →
  0,431; L per prima), a riposo m ≈ 0,32 (contrattiva), CV piatto, nessun EEG. Senza rumore
  m ≈ 1 è un artefatto della deriva verso il punto fisso. Tenere il rumore spento.
- **Una aggiunta alla volta** (esp. 39, `docs/esperimenti/2026-12-10-varianti/`, Pi 16³): nessuna batte la
  baseline 6 (0,766). STP con i valori della letteratura cambia il guadagno effettivo (efficacia a regime
  0,14 depressione → 0,185; 1,5 facilitazione → 0,147, caotica ma **attiva senza rumore**, Δ 0,10, m 0);
  normalizzazione L 0,62 / MC300 52 (0,752); NMDA MC300 69,6 / wm 0,72 (0,709); lontane per neurone
  +0,005–0,009. Attenzione: tempi della letteratura in ms presi come cicli.
- **Imparare da un premio** (esp. 40, `docs/esperimenti/2026-12-10-premio/`, branch `claude/convalida-m6`, Pi 16³):
  compito A→X, B→Y con premio, sonde d_A−d_B. Nuova `plasticity.three_factor.trace = "noise"` (perturbazione dei
  nodi, e += p·z, richiede noise_sigma). **Nessuna condizione impara.** Diagnosi: soluzione ideale a mano sposta d
  di 0,006; Hebb con oblio la cancella in 500–2.000 cicli; passi casuali svuotano i pesi (zero assorbente, |w|
  0,48 → 0,22). Proposta (da decidere): strato d'uscita plastico fuori dal cubo, tre fattori al posto di Hebb.
- **STP compensata** (esp. 41, `docs/esperimenti/2026-12-10-stp-compensata/`, Pi 16³): guadagno
  ricorrente × k (ingresso ÷ k, in `stp.py`). Facilitazione k 0,55–0,66 → 0,62–0,66, MC300 **74,5**
  (record), wm 0,20–0,42, ferma a riposo; k 0,80 → oscillazione propria quasi periodica (6–10 cicli,
  EEG 0,19) ma batteria 0,30. Depressione 0,18–0,19 per ogni k (u·y·τ_d ≈ 7: trasmette solo i cambiamenti).
- **Combinazioni** (esp. 42, `docs/esperimenti/2026-12-10-combinazioni/`, Pi 16³): normalizzazione + NMDA
  si annullano (wm 0,08, totale 0,497; con ρ 0,1 0,695); NMDA ρ 0,1 da sola 0,744; lontane λ 2 neutre
  ovunque. Nessuna batte la baseline 6; migliore resta lontane λ 2 da sola (0,773). Prossimo: GA sui geni nuovi.
- **Biforcazione** (esp. 43, `docs/esperimenti/2026-12-10-biforcazione/`, Pi 16³): facilitazione k 0,69–0,78;
  biforcazione fra 0,69 e 0,75, **MC300 81,7 a k 0,69** (record), wm già 0,14 e poi 0; totale monotono
  in calo; bistabilità a k 0,72 (riposo fermo, compiti con ciclo periodo 5). Nessun ritmo debole con memoria. Conferma semi 2–5 (43b): baseline 6 0,766; k 0,69 MC300 76,9, totale 0,586.
- **Uscita plastica M6b** (esp. 44, `docs/esperimenti/2026-12-10-uscita/`, branch `claude/m6-uscita`, Pi 16³):
  `autcell/output_layer.py` `RewardOutput` (model.md §4.8): 2 unità fuori dal cubo, perturbazione dei nodi,
  x = y − ȳ, ξ tenuto `hold` cicli, ΔW = η·M·e/(σ²·s), niente bias. **Impara**: 60–100 prove su 4/4 semi; anche
  senza Hebb, premio ritardato 20 (τ_e 30), decisione 30/100 cicli dopo (~230/~540 prove). Inversione 3/4: se sbaglia
  sempre M → 0 e si ferma. Prossimo: esplorazione che cresce con gli errori o limite al margine.
- **Rigidità** (esp. 45, `docs/esperimenti/2026-12-10-rigidita/`, branch `claude/m6-rigidita`, Pi 16³): `RewardOutput`
  ora ha `step(..., scala)` (frustrazione, traccia ξ/σ_c²) e `decay` λ. Due inversioni, 6 semi: frustrazione κ 4/10 inutile
  (passo ∝ 1/σ); **λ 0,01 riprende 12/12** (riferimento 11/12); blocco dalla fase cieca (M ≈ −2, passi casuali). Costo:
  decisione 100 cicli con κ 4 + λ 0,003 0,70 contro 0,98. **45b**: R̄ rapida (τ_R 5) peggiora (7/12: la fase
  cieca è una ricerca casuale utile); λ da solo su decisione 100: 0,003 → 0,87, 0,01 → 0,71. λ per compito o gene GA.
- **Decadimento con cancello** (esp. 46, `docs/esperimenti/2026-12-10-sicurezza/`, branch `claude/m6-sicurezza`, Pi 16³):
  `RewardOutput.reward(M, gate)`; gate = |R̄_s| ≥ 0,9. λ 0,03 con cancello: **12/12 inversioni in 50–75 prove** (migliore);
  λ 0,01 con cancello 10/12. Decisione 100 cicli: sale a 0,92–0,95 poi crolla a 0,62–0,66 quando il cancello si apre
  (decadimento più rapido dell'apprendimento). Prossimo: pesi a due scale di tempo (lenti + rapidi che decadono).
- **Pesi a due scale** (esp. 47, `docs/esperimenti/2026-12-10-due-scale/`, branch `claude/m6-due-scale`, Pi 16³):
  `RewardOutput(rate_lento=)`, `reward(M, gate, gate_lento, consolida)`; uscita = (W + W_lento)·x. **Vince il controllo
  con un solo W: λ 0,03 solo se R̄_s ≤ −0,9 → 12/12 inversioni e 0,98 sulla decisione 100 cicli** (cancello aperto 1%).
  Due scale (η_lento 0,01/0,02) peggio: 11/12, 10/12, memoria lunga 0,68/0,88 (la lenta porta il margine vecchio).
  "Consolida" ≡ controllo per costruzione (somma con la stessa dinamica). Regola consigliata per l'uscita: decadere solo su errore.
- **Ripresa più rapida** (esp. 48, `docs/esperimenti/2026-12-11-ripresa/`, branch `claude/m6-ripresa`, Pi 16³):
  soglia del cancello e λ. **λ 0,1 se R̄_s ≤ −0,8** = regola consigliata: caso bloccato 166 prove (contro 237), altri casi
  identici, decisione 100 cicli 0,98 (cancello mai aperto). 4 inversioni ogni 150 prove: 20/24, ma 19/24 anche senza
  decadimento; limite = latenza di R̄ (τ_R 20: 90–115 prove per accorgersi dell'inversione).
- **GA sui geni nuovi** (esp. 49, `docs/esperimenti/2026-12-11-ga-geni-nuovi/`, branch `claude/ga-geni-nuovi`, Kaggle 2×T4 32³):
  10 geni (k, NMDA ρ/α, norm, lontane/λ, STP U/τ_f/τ_d), 15 gen, 1.530 run in 132 min. Vince **norm + k 1,03**: semi 2–5
  **0,778 (peggiore 0,773) contro baseline 6 0,766 (0,734)**; pari su 3 semi, salva il seme 3; MC300 61 contro 70. STP
  dannosa ovunque (≤ 0,55), lontane/NMDA neutre. Popolazione collassata (copie con geni inerti): deduplicare sul fenotipo.
  Conferma prova 37 fatta: baseline 6 0,766 su semi 2–5 contro baseline 5 0,734. Baseline 7 decisa con la prova 51.
- **Sequenze dal premio** (esp. 50, `docs/esperimenti/2026-12-11-sequenze/`, branch `claude/m6-sequenze`, Pi 16³, baseline 6):
  A/B, pausa, A/B; regole secondo / primo / XOR; R̄ per sequenza; lettore ideale (ridge CV + d′ ridge e differenza delle medie,
  `lettore_ideale`). **Secondo: 60–103 prove; primo: 1 seme su 6 e poi perso; XOR mai** (anche λ 0, pausa 60). Lettore ideale
  separa tutto (acc 1), ma d′ differenza delle medie secondo 28–66, primo 6–8, XOR ~0: l'uscita trova solo la direzione
  dominante e si blocca su "X se il secondo è A/B" o costante. Collo di bottiglia = uscita. Prossimo: ingresso centrato e normalizzato.
- **Mappa di k con la normalizzazione** (esp. 51, `docs/esperimenti/2026-12-11-mappa-k/`, branch `claude/mappa-k`, Kaggle 2×T4 32³):
  norm + k 1,00–1,15, baseline 6, k 1,03 senza norm; semi 2–9, 320 run in 25 min. Con norm il punteggio è **piatto da k 1,03
  a 1,12 (0,772–0,774 contro 0,764)** e la MC300 sale 60 → 69 (baseline 6 70,6); dev. std 0,007–0,012 contro 0,014; acc e
  memoria di lavoro meglio. k 1,03 senza norm peggio (0,755). Senza norm 3–4 semi su 8 oscillano a ~17–18 cicli (peggio);
  la norm lo spegne. **Baseline 7 = baseline 6 + norm, k 1,12** (scelta l'11 dic): `configs/baseline7.toml`, bit-identica alla rete
  della prova 51 (`controllo_baseline7.py`), tag `baseline-2026-12-11`. Attività 0,28 → 0,33; prove 44–50 sono sulla baseline 6.
- **Direzioni deboli** (esp. 52, `docs/esperimenti/2026-12-11-direzioni-deboli/`, branch `claude/uscita-centrata`, Pi 16³, baseline 7):
  **banco**: `registra.py` salva gli stati del cubo (1.500 prove × 80 cicli × 4.096, float16, ~1 GB per seme, non nel repo),
  `banco.py` rigioca `RewardOutput` (8 varianti × 3 regole × 6 = 144 in 1 h), `anello.py` conferma ad anello chiuso (identico
  blocco per blocco). Nuovo `RewardOutput(normalizza=True)`: x/√(v+1e-4), v media mobile di x². **Primo stimolo: baseline 7
  6/6 anche senza rimedi (mediana 319), con normalizza 6/6 in 115–177; baseline 6 0/6 → 4/6 con normalizza.** XOR mai (max 3/4
  sequenze, d′ 0,2–0,7). Normalizza accesa per i compiti nuovi. Prossimo: strato di espansione fisso per lo XOR (prova 53).
- **Espansione** (esp. 53, `docs/esperimenti/2026-12-12-espansione/`, branch `claude/espansione`, Pi 16³, banco della 52):
  nuovo `Espansione(n_in, n_exp, fan_in=32, frazione, tau=1000, eta_soglia=0.01, seed)` in `autcell/output_layer.py`:
  P fissa sparsa ±1/√K, ingresso centrato e normalizzato, h = max(u−θ, 0), θ omeostatica (frazione f accesa). Sopra
  `RewardOutput(normalizza=True)`. **XOR 6/6 stabili con 1.000 unità, f 20% (286 prove) o 30% (243)**; d′ XOR 0,2–0,7 → 5,3;
  n_exp quasi indifferente, fan_in 8 troppo poco, R̄ comune 0/6. Primo/secondo stimolo ancora 6/6 ma ~2× più lenti.
  Stabile = ultime 200 ≥ 0,9. Anello chiuso identico al banco (90% a 271, 108, 154). Prossimo: uscita su cubo + espansione insieme.
- **Sequenze a 32³** (esp. 54, `docs/esperimenti/2026-12-12-sequenze-32/`, branch `claude/sequenze-32`, Kaggle 2 × T4):
  compito della 52 a 32³, 6 cubi; `BatchSimulation` 3 semi per GPU, 18 `RewardOutput` per cubo in parallelo sulla CPU
  (anello chiuso, niente stati salvati), 68 min. **Uguale a 16³**: secondo 12/12 (50), primo normalizza 11/12 (143),
  XOR 0/36; d′ non crescono (XOR 0,17–0,35). La scala non sostituisce l'espansione; memoria a 16³ col banco.
- **Cambio di regola e lettura pesata** (esp. 56, `docs/esperimenti/2026-12-13-cambio-regola/`, branch `claude/cambio-regola`, Pi 16³, banco della 52):
  regola che cambia ogni 500 prove: l'espansione resta flessibile (XOR 6/6 come terza regola, 265 prove); il cubo mai XOR.
  Espansione 500 unità basta (XOR 6/6). **Lettura z = [c·y_norm, h_norm] → RewardOutput(normalizza=False)**: con c = 1 XOR 1/6
  (cubo = 80% di |x|², passo η/s), **c 0,5: primo 125, XOR 240; c 0,25: primo 159, XOR 158** (6/6). Consigliata c 0,25–0,5.
  Bilanciare la potenza degli ingressi affiancati. Esp. 55 (Kaggle, `claude/pausa-lunga`) usa c 0,5 e 0,25.
- **Cambio di regola con la lettura pesata** (esp. 57, `docs/esperimenti/2026-12-13-cambio-pesato/`, branch `claude/cambio-pesato`, Pi 16³, banco della 52):
  cambio della 56 con z = [c·y_norm, h_norm]. **c 0,5: XOR dopo un cambio 1/6 (seconda regola), 0/6 (terza)**; **c 0,25: 3/6 e 6/6
  (375 prove; espansione sola 4/6 e 6/6, 265)**. Regole lineari rapide (secondo dopo un cambio 53–77). Lettura di riferimento
  **cubo ×0,25 + espansione**; più peso al cubo = più rigido verso lo XOR.
- **Peso del cubo adattivo** (esp. 58, `docs/esperimenti/2026-12-13-peso-adattivo/`, branch `claude/peso-adattivo`, Pi 16³, banco della 52):
  c = 0,5 − 0,4·min(1, g/0,05), g = media mobile (τ 50 prove) del cancello del decadimento (R̄ ≤ −0,8). 3 ordini (nuovo XOR → primo → secondo).
  **Adattivo: regole lineari come c 0,5 (primo 125, secondo 51), XOR dopo un cambio 12/12 al 90% (~305)**; ma c risale e XOR ricade
  in 3/6 (primo → XOR). c 0,1 fisso flessibile ma lento. XOR da zero non apre il cancello (= c 0,5, 240). Prossimo: risalita di c lenta.
- **Risalita lenta del peso adattivo** (esp. 59, `docs/esperimenti/2026-12-14-risalita-lenta/`, branch `claude/risalita-lenta`, Pi 16³, banco della 52):
  c ← c* se c* < c, altrimenti c ← c + (c* − c)/τ_su. **τ_su 200: tutti i 36 segmenti al 90%, 35 stabili** (58: 32); primo dopo secondo
  244 invece di 164; τ 500 niente in più. Caso instabile residuo (cubo 1 / uscita 0) perde lo XOR con c già 0,10–0,15.
  **Lettura di riferimento: cubo ×c + espansione, c adattivo, discesa immediata, risalita τ 200.**
- **Scultura dell'espansione** (esp. 60, `docs/esperimenti/2026-12-14-scultura/`, branch `claude/scultura`, Pi 16³, banco della 52):
  ogni 50 prove il 3% delle unità (vita ≥ 200 prove) con |W_X − W_Y| minimo → 32 ingressi nuovi a caso, soglia/pesi/traccia/statistiche
  ripartono (`ricabla`, righe di P csr). Lettura sola espansione. **XOR fisso: velocità uguale (N 250/500/1000: 325/338/292 vs 311/345/286),
  più stabile (N 250 6/6 vs 5/6). Cambio primo → XOR, N 500: XOR 5/5 vs 3/2** (56, N 1000: 4/2). Ricablati solo ~27% dei posti (vivaio).
- **Lettura di riferimento + scultura** (esp. 61, `docs/esperimenti/2026-12-15-combinata/`, branch `claude/combinata`, Pi 16³, banco della 52):
  lettura della 59 (τ_su 200) con espansione fissa o scolpita (regola della 60 sulle colonne n+j, statistiche di `Norma`), 3 ordini.
  **Nessun guadagno: segmenti al 90% 54/54 → 53/54, stabili 51 → 50**; sposta casi nei due sensi (salva cubo 1/uscita 0 XOR 0,72 → 0,93,
  perde altri). Differenze dovute al cancello a soglia che si riapre dopo lo XOR. Riferimento resta 59 con espansione fissa.
- **Scala di difficoltà** (esp. 62, `docs/esperimenti/2026-12-15-difficolta/`, branch `claude/difficolta`, Pi 16³, stati NUOVI con 3 stimoli,
  `registra3.py`, 120 cicli, 8 sequenze; stati fuori repo in `~/dev/AutCell-k62-stati`, 4,4 GB). 8 compiti letti a fine terzo stimolo.
  **Decodificatore ridge ideale (0–999 → 1000–1499): solo cubo 100% su 7/8, parità 0,93 (1,00 con espansione)**; etichette mescolate 0,54;
  XOR 1-2 al 95% con 64 prove. **Lettura a premio (59) stabili/6: terzo, secondo, primo, XOR 2-3 6; XOR 1-3 2; maggioranza, XOR 1-2, parità 0**
  (maggioranza sbaglia AAB/BBA: lo stimolo presente vince sulle tracce vecchie). **Collo di bottiglia = regola d'uscita, non il cubo.**
- **Errore locale** (esp. 63, `docs/esperimenti/2026-12-30-regola-locale/`, branch `claude/regola-locale` da `claude/difficolta`, stati e feature
  della 62; feature in cache `feat_s{c}_u{u}.npy` accanto agli stati). Insegnante da premio e scelta (2 scelte), regola delta NLMS
  `ΔW = η (t − u) zᵀ / (|z|² + 1)` su z mediato nella finestra di decisione, W = 0. **Stabili 47/48 (premio 26/48)**: maggioranza, XOR 1-3,
  XOR 1-2 6/6; parità 0,94 (5/6). 2–5× più veloce sui compiti già riusciti. "Solo errori" quasi uguale, insensibile a η; solo cubo: XOR no.
  Mescolate 0,48–0,53. η 1 (al bordo; NLMS < 2). **Nuova lettura di riferimento: delta + espansione.** Da provare sui cambi di regola.
  Proposta con le idee di Francesco: `docs/proposte/2026-12-30-idee-francesco.md` (PR #72).
- **Rall semplificato** (esp. 64, `docs/esperimenti/2026-12-31-rall/`, branch `claude/rall` da `claude/regola-locale`, Pi 16³, stati nuovi
  fuori repo in `~/dev/AutCell-k64-stati/b{base}`). `synapse.rall_base` (1 = spento, bit-identico), `rall_generations` 3, `rall_seed`:
  generazione del ramo g a caso con p ∝ 2^g, fattore `base^(−g)/E[base^(−g)]` nella dinamica (NumPy e Numba, non in `w`; JAX/MLX rifiutano).
  `docs/model.md` §3.8, `tests/test_rall.py`. Basi 1/1,1/1,3/1,6/2: **ottimo 1,1–1,3**: solo cubo stabili 18→26/48, parità delta 0,94→0,96,
  poche prove 32: 0,85→0,89; controllo rall_seed+100 conferma. Batteria alla pari (0,775 / 0,780, controllo 0,776). Base 2: MC300 62→91,
  mem. lavoro 0,98→0,44, batteria 0,61. Stati più leggibili, non più ricchi. Spento di default.
- **Consolidamento** (esp. 65, `docs/esperimenti/2027-01-01-consolidamento/`, branch `claude/consolidamento` da `claude/rall`, solo lettura,
  feature della 62 e della 64 b1.3). Delta NLMS con plasticità η(1 − c); c ← c + κ s (1 − c) se Ā ≥ 0,9, altrimenti c(1 − ρ); s = |W|/max
  ("saturo", Francesco) o ω/max ("utile", synaptic intelligence). Confronto OWM: ΔW ∝ (t − u)(Pz)ᵀ/(zᵀPz + 1), P = I − Zᵀ(αI + ZZᵀ)⁻¹Z sugli z
  con Ā ≥ 0,9, α in unità |z|². **Domini in sequenza (parità, XOR 1-2 su A.. poi B..): delta 0,01/1,00 (dimentica tutto), per peso al meglio
  0,21/0,99 o 0,65/0,61 (protegge bloccando), proiezione α 0,01–0,1 1,00/1,00**, α 1 0,85/1,00 (b1.3 meglio di b1). Cambio A→B→A: nessuno batte
  delta nel ritorno; proiezione forte rallenta (0,53 contro 0,85). Proiezione non locale. ~1 h per caso sul Pi.
- **Piano approvato** (5 dicembre): `docs/proposte/2026-12-05-piano.md`. Esp. 22 soglia
  (branch `claude/soglia`, parametri `neuron.threshold_rate`/`threshold_leak`), baseline 3,
  esp. 23 bRain ritardi, esp. 24 ritardi e compiti, esp. 25 sequenze, esp. 26 connessioni lontane, esp. 27 ritardi eterogenei, esp. 28 MC lunga, esp. 29–30 GA con i ritardi e conferma, esp. 31 due popolazioni, esp. 32 moduli e scala, esp. 33 conferma dei moduli, esp. 34 moduli isolati, esp. 35 moduli piccoli, esp. 36 il ritmo è un orologio; poi moduli, apoptosi, tre fattori, apprendimento motorio,
  ecologia, multiverso.
- **Showcase**: idee per demo interattive in `docs/showcase/IDEE.md` (la prima: "batti un
  ritmo, la rete lo prosegue"); si costruiscono solo su richiesta.
- **Riferimenti bibliografici** in `docs/model.md` §11 (reservoir computing, ridge,
  memory capacity, NARMA, bordo del caos); scritti a memoria, volumi e pagine da verificare.
- **Visualizzatore 3D** (`autcell view CONFIG`, `autcell/viewer/`, doc in
  `docs/visualizzatore.md`): simulazione in un thread, pagina web servita con la sola libreria
  standard (Server-Sent Events + POST per i comandi), neuroni luminosi secondo l'attività.

## Prossimi passi proposti

- **Subito** (8 dicembre): prove 28–33 fatte (MC lunga, punteggio v2, GA con i ritardi e
  conferma, due popolazioni, moduli e scala, conferma dei moduli). Baseline 5 fissata: moduli 50/50
  a 32³ (0,894 su 4 semi), tag `baseline-2026-12-08`, con rimando allo script; la sezione
  `[popolazioni]` in config è rimandata. Prove 34–35 fatte (9 dicembre): il confine fra i moduli e la loro forma contano
  poco. Poi un GA sui due insiemi di geni più la quota; fibre fra i moduli solo con compiti di coordinazione. La misura delle oscillazioni (quota della riga spettrale più forte) è in
  `2026-12-08-due-popolazioni/grafici.py`.
- **Il piano attuale è `docs/proposte/2026-12-05-piano.md`** (dal 9 dicembre con la fase B2,
  "come andare oltre"; più attuale di tutto quanto
  segue).
- **Dopo l'esp. 19**: serve una sorgente **interna** di
  fluttuazioni lente correlate, perché con un talamo esterno l'EEG copia l'ingresso.
  Candidate: ritardi di conduzione dipendenti dalla distanza (proposta bRain, modifica del
  modello) oppure un anello talamo–corteccia con un punto di lavoro fisso al posto della
  media mobile (quella della prova 17 creava un'oscillazione artificiale).
- **Apprendimento** (strada parallela, proposta del 5 dicembre): regola a tre fattori, cioè
  traccia di eleggibilità hebbiana × premio globale (ruolo della dopamina), per imparare
  per tentativi ed errori senza back-propagation; il GA ottimizza la regola, non i pesi.
  `docs/proposte/2026-12-05-tre-fattori.md`.

1. **Fitness v5**: a 32³ scartare almeno 5.000 cicli (run da 15.000) e penalizzare rampe e
   derive lente, calibrando la penalità su segnali sintetici (un vero 1/f ha medie che
   vagano e non deve perdere punti). Script di partenza: `ga5.py` e `analisi.py` del giro 5.
2. Nuovo GA robusto con la v5: fitness = media − deviazione standard su 4 semi (il minimo
   non dà direzione finché vale quasi 0), inibizione fino a 0,85. In alternativa prima a
   16³, poi riscalare.
3. Apprendimento: memoria lineare e compiti non lineari fatti (calano con il caos);
   EEG e memoria insieme non esistono nello spazio esplorato (giro 6 e mappa). Prove
   proposte: α eterogeneo per neurone partendo dal ritmo con memoria, spettro durante
   l'ingresso, modularità; poi Hebb con pattern.
4. Eventuali: adattamento lento, eterogeneità tra neuroni (`docs/proposte/`).

## Regole di lavoro

- **Ogni fitness viene aggirata**: è successo quattro volte (spettro bianco con caos forte;
  alternanza di periodo 2 con deriva; gobba larga presa per 1/f, corretta nella v4; rampa
  lenta o transitorio presi per 1/f, giro 5, da correggere nella v5). Prima di annunciare un
  vincitore, **guarda la traccia e lo spettro**.
- **Anche i compiti si aggirano** (esp. 36): il lettore normalizza ogni neurone e legge
  differenze di 10⁻⁵. Controlla ogni compito con un rumore di lettura e con un bersaglio finto
  (periodo, ritardo o simbolo che nell'ingresso non c'è).
- Calibra ogni nuova fitness su segnali sintetici noti (EEG sintetico, rumore bianco,
  oscillazione pura, gobba AR(2), ginocchio: vedi `2026-12-03-fitness-v4/sintetici.py`).
- **Dopo ogni run di esperimenti scrivi un report**: il README della cartella
  `docs/esperimenti/AAAA-MM-GG-nome/` (perché, impostazione, risultati, limiti, prossimi
  passi), con script, dati grezzi e grafici, e aggiungilo all'indice in
  `docs/esperimenti/README.md`.
- **Dopo ogni esperimento aggiorna il diario** `docs/DIARIO.md` (richiesta di Daniele, 4
  dicembre): una voce con obiettivo, perché, risultato e conseguenza sugli esperimenti
  successivi; se l'obiettivo cambia, aggiorna anche la tabella "Gli obiettivi e come sono
  cambiati" spiegando perché.
- **Ogni report indica la versione del programma usata**: in testa al README una riga
  `Versione: <commit> (branch <nome>)`, con l'hash del commit del pacchetto `autcell` da
  cui sono partiti i run (`git rev-parse --short HEAD` al lancio). Se al lancio c'erano
  modifiche non committate al pacchetto, committale prima di lanciare. Indica anche il
  backend (`numpy`/`numba`) e la fitness (es. `eegscore4.py`).
- **Ogni report indica anche l'hardware** su cui è stato eseguito: una riga
  `Hardware: <macchina>` che rimanda a una delle macchine elencate sotto ("Macchine"),
  più processi e thread usati (es. "4 processi × 1 thread Numba"). Se la macchina non è
  in elenco, aggiungila (modello, CPU e core, RAM, sistema operativo, versioni di
  Python, NumPy e Numba). Gli script degli esperimenti dovrebbero salvare versione e
  hardware anche nei file di risultati (es. campi `versione` e `hardware` nel JSON).
- Durante run lunghi il proprietario vuole aggiornamenti intermedi.
- Merge in master e tag solo su richiesta esplicita del proprietario.
- Commit su un branch, non direttamente su master.

## Macchine

- **Raspberry Pi 4** ("raspi"): Raspberry Pi 4 Model B rev 1.1, 4 core Cortex-A72 a
  1,5 GHz, 4 GB di RAM (3,7 utilizzabili), Ubuntu 26.04 LTS (kernel 7.0 raspi),
  Python 3.14.4, NumPy 2.5.5, Numba 0.68.1.
- **Mac M1** (laptop del proprietario): Apple M1, 8 core (4 di prestazione e 4 di
  efficienza), GPU a 8 core, 16 GB, macOS, Python 3.13 di Homebrew, NumPy 2.5, Numba 0.68,
  MLX 0.32.5.

## Ambiente e trappole note

- Setup: `python -m venv .venv && .venv/bin/pip install -e '.[dev,fast]' matplotlib`
  (sul Mac `'.[dev,fast,gpu]'` per MLX); test con `.venv/bin/python -m pytest -q` (202
  test; quelli Numba, MLX e JAX si saltano se manca il pacchetto). Serve Python ≥ 3.11: sul Mac il Python di sistema è 3.9, usa
  `/opt/homebrew/bin/python3.13 -m venv .venv`.
- Per run lunghi e sweep: `run.backend = "numba"` e `run.weight_stats_every = 100`; con
  più processi in parallelo `NUMBA_NUM_THREADS=1`. Il backend Numba non è identico bit
  per bit a NumPy (statistiche sì): non mescolare i due backend dentro lo stesso
  confronto.
- Ottimizzando il backend NumPy, verifica l'equivalenza bit per bit con
  `docs/esperimenti/2026-12-03-velocita/ref.py` (save prima, check dopo).
- Gli script degli esperimenti si aspettano il repo in `~/dev/AutCell.NET` (variabile
  `REPO`) e cartelle di output relative: adattali se il percorso è diverso.
- Sostituzioni di configurazione: `autcell.cli._load_config(path, ["neuron.gain=6", …])`.
  Attenzione: `init.excitatory_inhibitory` (in `configs/default.toml`) prevale su
  `init.inhibitory_fraction`; per cambiare l'inibizione usa
  `init.excitatory_inhibitory=[1-inh,inh]`.
- λ con il metodo dei gemelli: rinormalizza tutte le variabili continue (`buf`, `theta`,
  `w`, `conc` e, con la membrana, `v`) e riallinea a ogni ciclo `active_count`,
  `quiet_count` e `alive` della copia. Senza, la stima esplode in modalità frequenza o con
  la retrodiffusione.
- Il caos **cresce con la dimensione della rete** (λ da 0,1 a 16³ a 0,3–0,7 a 48³): i
  parametri vanno tarati alla dimensione finale.
- Con la membrana l'attività sale lentamente: ~1.000 cicli a 16³ (scarta almeno 1.500),
  ma **~4.000 a 32³** in mediana, a volte oltre 10.000: scarta almeno 5.000 cicli e
  controlla le tracce. Le pause quiete non sono morte (criterio di congelamento su
  finestre lunghe).
- Run lunghi sul Mac: lanciali con `caffeinate -is` e rendili riprendibili (cache su disco,
  opzione `--riprendi` come in `ga5.py`); il giro 5 si è interrotto per uno spegnimento.
- `--set` della CLI con parentesi quadre: in zsh vanno tra virgolette (`'grid.shape=[32,32,32]'`).
- Python 3.14: `multiprocessing` usa forkserver, serve la guardia
  `if __name__ == "__main__":`; imposta `OMP_NUM_THREADS=1` con più processi.
- Non usare `pkill -f` con un pattern che compare nella tua stessa riga di comando.
- Prestazioni su Raspberry Pi 4, NumPy: 16³ ~9 ms/ciclo, 32³ ~50 ms, 48³ ~170 ms;
  Numba con 4 thread: 1,6 / 10 / 33 ms (tabella in `docs/prestazioni.md`). NumPy è
  limitato dalla banda di memoria: riscriverlo "in place" non aiuta. Modalità frequenza
  circa 4 volte più lenta in NumPy.
- Prestazioni su Mac Apple M1 (8 core di cui 4 di efficienza, 16 GB, Python 3.13 di
  Homebrew, Numba 0.68; 3 dicembre 2026), ricetta della membrana con
  `weight_stats_every = 100`: NumPy 16³ 0,62 ms/ciclo, 32³ 6,4, 48³ 23, 64³ 59; Numba
  con 4 thread 0,21 / 1,11 / 3,6 / 8,4 ms (8–9 volte il Pi 4, 6–7 volte NumPy). Con 8
  thread non si guadagna nulla. Per il GA: **8 processi × `NUMBA_NUM_THREADS=1`** danno
  ~1.150 cicli/s totali a 32³, contro ~960 con 4 processi e ~900 con 1 processo × 4
  thread. In NumPy la modalità frequenza è circa 2 volte più lenta, la membrana non
  costa nulla, e oltre 4 processi il throughput non cresce. Con MLX (6 dicembre): la
  ricetta migliore per GA e batterie è **una `BatchSimulation` (B 4–8, chunk 64) + 5
  processi Numba × 1 thread**: ~17.200 reti·cicli/s a 16³, ~2.240 a 32³ (×1,75–1,9 sugli
  8 Numba). MLX e Numba non sono identici bit per bit: tieni ogni individuo sullo stesso
  backend, non mescolarli dentro lo stesso confronto.
