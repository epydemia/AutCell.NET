# Esperimento 37, "GA sulle due popolazioni" (bRain, fase B, giro 10), 9 dicembre 2026

Versione: `2a4a700` (branch `claude/ga-popolazioni`) per il GA. Modello delle prove 31–36 e
ritmo v2 della prova 36. Backend **JAX** (`BatchSimulation`, B 1, chunk 64).

Hardware: Kaggle, 2 × Tesla T4, JAX 0.11.1, un processo per GPU. 672 run a 32³ in **49
minuti**. Sul Pi lo stesso giro a 16³ avrebbe richiesto circa 16 ore. Versione e hardware
sono in ogni riga di `ga10v2/run.jsonl`.

Un primo giro era partito sul Pi a 16³ con il ritmo v1 (cartella `ga10/`, non nel repository).
È stato fermato alla generazione 1, quando la prova 36 ha mostrato che il ritmo v1 è un
orologio, e i suoi run non sono stati riusati.

## Perché

La baseline 5 mette nello stesso cubo due lastre: una con i geni della rete "breve" del GA
della prova 29, una con quelli della "lunga". Le prove 34–35 mostrano che contano le due
popolazioni lette insieme, non il confine né la forma. I due insiemi di geni però erano
stati evoluti ciascuno per lavorare da solo. Qui il GA li evolve **insieme**, con la quota
di neuroni veloci.

## Impostazione

- **Geni** (14):
  - per ciascuna popolazione (veloce e lenta): guadagno [2, 24], inibizione [0,4, 0,85],
    α_max [0,1, 1] (log), rapporto α_min/α_max [0,01, 1] (log), η della soglia [0,3, 1]
    (log), connessioni lontane M [0, 8], con M veloce ≤ M lenta;
  - jitter dei ritardi J [0, 6], comune;
  - quota di neuroni veloci [0,25, 0,75], arrotondata a piani interi.

  Costruzione `popolazioni.Mista` a 2 lastre, come le prove 31–36.
- **Rete** 32³, semi 0–1.
- **Batteria**: (S v2 + L)/2 come le prove 29–35, ma con il **ritmo v2** (`score_rhythm_v2`)
  in L. Le sigle sono nel [glossario](../../model.md#73-punteggi-glossario-delle-tabelle).
- **Fitness**: media − deviazione standard sui 2 semi.
- **GA**: popolazione 14, 4 élite, torneo 3, 8 generazioni.
- **Generazione 0**: 5 varianti della baseline 5 (quota 0,5, 0,25 e 0,75; veloce con tutte
  le 5 connessioni lontane; stessa η con quota 3/8) e 9 reti casuali.
- **Percorso JAX** (`jax_base`, `jax_task` in `ga10.py`): stessi ingressi, maschere e
  lettori di `ga9.run_base` e `lunghi.run_task`. La rete si costruisce come sempre e si copia
  sulla GPU con `from_simulations`. Sul Pi (JAX su CPU contro Numba, baseline 5 a 16³,
  compiti accorciati) i punteggi coincidono fino alla quarta o quinta cifra.

## Risultati del GA

![sintesi](ga10_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt).

| rete | seme 0 | seme 1 | S v2 | L | accumulo | mem. lavoro | ritmo v2 (v1) | MC300 | C2 | picco |
|---|---|---|---|---|---|---|---|---|---|---|
| **vincitore** (gen 2) | **0,767** | **0,768** | **0,92** | 0,61 | 0,87 | 0,97 | 0,00 (0,67) | 74,3 | 186 | 0,03 |
| secondo | 0,748 | 0,754 | 0,91 | 0,59 | 0,85 | 0,93 | 0,00 (0,79) | 74,5 | 180 | 0,04 |
| terzo | 0,744 | 0,746 | 0,88 | 0,61 | 0,88 | 0,96 | 0,00 (0,83) | 66,7 | 165 | 0,05 |
| quarto | 0,742 | 0,742 | 0,88 | 0,60 | 0,87 | 0,93 | 0,00 (0,92) | 69,3 | 170 | 0,04 |
| baseline 5 (controllo) | 0,733 | 0,725 | 0,86 | 0,60 | 0,88 | 0,91 | 0,00 (0,99) | 64,0 | 156 | 0,06 |

| rete | veloce | lenta | J | quota |
|---|---|---|---|---|
| vincitore | g 3,88, inh 0,58, **α 0,67–0,98**, η 0,64, M 3 | **g 4,77**, inh 0,55, α 0,042–0,52, η 0,58, M 5 | 3 | 0,50 |
| secondo | g 3,88, inh 0,58, α 0,58–1, η 0,70, M 2 | g 5,13, inh 0,50, α 0,053–0,42, η 0,57, M 6 | 4 | 0,44 |
| terzo | g 3,88, inh 0,55, α 0,36–1, η 0,66, M 2 | g 5,65, inh 0,50, α 0,027–0,42, η 0,57, M 5 | 4 | 0,50 |
| quarto | g 3,88, inh 0,49, α 0,30–1, η 0,72, M 5 | g 5,69, inh 0,53, α 0,049–0,35, η 0,58, M 7 | 3 | 0,47 |
| baseline 5 | g 3,88, inh 0,58, α 0,36–1, η 0,64, M 2 | g 6,43, inh 0,50, α 0,039–0,49, η 0,58, M 5 | 4 | 0,50 |

"Picco" è la quota massima della potenza in una riga spettrale, sulle tracce di tutti i
compiti.

**Controllo.** La baseline 5 fa 0,733 e 0,725, gli stessi valori della prova 36 con il
backend MLX (0,733 e 0,725). Il percorso JAX riproduce quindi la batteria.

**1. Il vincitore guadagna +0,034, tutto in memoria breve.** S v2 passa da 0,86 a 0,92,
MC300 da 64 a 74, C2 da 156 a 186. L resta 0,61. Il vincitore compare alla generazione 2 e
nelle cinque generazioni seguenti nessuna rete lo batte. La mediana della popolazione sale
invece fino a 0,728, quindi il GA converge, e vicino alla baseline 5 lo spazio è piatto.

**2. Direzione comune.** Le quattro reti migliori hanno tutte:
- la popolazione **lenta con guadagno più basso** (4,8–5,7 invece di 6,4);
- la veloce con lo stesso guadagno 3,88, che nessuna mutazione ha migliorato;
- la quota intorno a 0,5 (0,44–0,50).

Il vincitore ha anche la popolazione veloce più veloce e più uniforme (α 0,67–0,98 invece
di 0,36–1). Il secondo va nella stessa direzione, con α 0,58–1.

**3. Il tetto di L.** Il ritmo v2 vale 0 in tutte le reti buone, quindi L non può superare
2/3. Il GA ha spinto quello che poteva spingere: la memoria breve. Con la v1 il vincitore
avrebbe avuto ritmo 0,67 e la baseline 5 0,99. Il GA con la v1 avrebbe quindi pesato anche
l'orologio, e probabilmente scelto altre reti.

**4. Tracce.** Le prime quattro sono pulite: picco ≤ 0,05, nessuna deriva, nessun neurone
fermo o morto, EEG 0. La quinta (0,741) e la settima (0,736) **oscillano sul seme 1**, con
una riga spettrale al 91% e al 57% della potenza. È la lezione della prova 30: il seme
peggiore mostra le oscillazioni.

**5. Note minori.**
- Alcune reti peggiori, con la popolazione lenta a guadagno alto (8,5) e memoria lunga
  rovinata, hanno un ritmo v2 di 0,12–0,23. Da verificare: potrebbe essere un'attività
  propria irregolare, non un ritmo.
- EEG: massimo 0,62, su reti scadenti (fitness ≤ 0,51).

## Baseline 6

Il vincitore è la **baseline 6** (sezione "La baseline 6" in
[`docs/esperimenti/README.md`](../README.md#la-baseline-6-9-dicembre-2026)), confermata sui semi
nuovi (sotto, 11 dicembre). La popolazione lenta è in
[`configs/baseline6-popolazioni-lenta.toml`](../../../configs/baseline6-popolazioni-lenta.toml);
la veloce si aggiunge con `Mista`, come per la baseline 5.

## Conferma su semi nuovi

`conferma10.py`: vincitore, secondo, terzo, quarto e baseline 5 sui semi 2–5, 32³, stessa
batteria. Sui semi 2–3 la baseline 5 deve ridare 0,736 e 0,728 (prova 36).

Fatta l'11 dicembre su Kaggle (2 × T4, JAX, 80 run in ~6 minuti; nel notebook della
[prova 49](../2026-12-11-ga-geni-nuovi/kaggle_ga11.ipynb)). Il controllo passa: la baseline 5
ridà 0,736 e 0,728 sui semi 2–3. Dati in `conferma10/`, tabella e tracce in
[`risultati.txt`](risultati.txt).

| rete | (S v2 + L)/2 | seme peggiore | S v2 | L | MC300 | C2 | per seme (2 / 3 / 4 / 5) |
|---|---|---|---|---|---|---|---|
| **vincitore (baseline 6)** | **0,766** | 0,734 | 0,90 | 0,63 | 69,8 | 179 | 0,775 / 0,734 / 0,774 / 0,780 |
| secondo | 0,757 | 0,746 | 0,90 | 0,61 | 74,5 | 177 | 0,746 / 0,753 / 0,762 / 0,768 |
| quarto | 0,754 | 0,744 | 0,88 | 0,63 | 70,0 | 170 | 0,763 / 0,753 / 0,744 / 0,758 |
| terzo | 0,748 | 0,739 | 0,87 | 0,63 | 66,3 | 162 | 0,739 / 0,747 / 0,743 / 0,764 |
| baseline 5 | 0,734 | 0,728 | 0,85 | 0,62 | 63,9 | 153 | 0,736 / 0,728 / 0,735 / 0,738 |

- Il vincitore ridà sui semi nuovi il punteggio del GA (0,766 contro 0,767): nessun adattamento
  ai semi 0–1. Batte la baseline 5 su tutti e quattro i semi, di +0,032 in media.
- Il guadagno resta tutto nella memoria breve (S v2 0,90 contro 0,85, MC300 69,8 contro 63,9,
  C2 179 contro 153); L, accumulo e memoria di lavoro sono pari.
- Il seme 3 è il punto debole del vincitore (0,734): il vantaggio non è uniforme. Gli altri tre
  candidati non lo superano.
- Il ritmo v1 scende a 0,63 (contro 0,98): la fitness usa il v2, che è 0 per tutti.
- Tracce: tutti vivi, nessun neurone congelato, deriva ≤ 0,07.

La baseline 6 è confermata.

## Rigenerare

```
# Kaggle, 2 × T4: kaggle_ga10.ipynb (celle 1–3 a mano, poi Save & Run All; cella 7 per la conferma)
GA10_BACKEND=jax GA10_LATO=32 python ga10.py ga10v2 2 8       # GA, ~50 minuti su 2 T4
GA10_BACKEND=jax GA10_LATO=32 python conferma10.py 2           # conferma, ~6 minuti
python grafici.py > risultati.txt
```

`GA10_BACKEND` accetta anche `mlx` (Mac) e `numba` (Pi, default).
