# Esperimento 36, "il ritmo è un orologio", 9 dicembre 2026

Versione: `b0fdd98` (branch `claude/ritmo-orologio`), che aggiunge `score_rhythm_v2` e il
supporto MLX per le due popolazioni; modello identico a quello delle prove 31–35. Backend
**MLX** (`BatchSimulation.from_simulations`, chunk 64), una rete per seme, 4 semi per rete in
un unico batch. Misura: compito ritmo P 60 con punteggio v1 (`score_rhythm`) e v2
(`score_rhythm_v2`, calibrato in `sintetici.py`).

Hardware: Mac M1 (vedi "Macchine" in `CLAUDE.md`), MLX 0.32.5, NumPy 2.5.5, 1 processo sulla
GPU. 20 run (5 reti × 4 semi) a 32³ in circa 7 minuti. La verifica iniziale (sotto, "Come è
nata") è stata fatta prima, con il backend Numba, su un seme. Versione e hardware sono in ogni
riga di `rivaluta.jsonl`.

## Come è nata

Guardando la baseline 5 nel visualizzatore, Daniele ha notato che senza il compito l'attività
"si ferma". Misurata a 32³: la rete non muore, **si congela**. L'attività media resta 0,29, ma
la variazione da un ciclo all'altro va a zero: in ~500 cicli senza ingresso, in ~50 cicli
quando l'ingresso viene tolto. Ma la baseline 5 ha un ritmo nel silenzio di 0,98 (prova 33):
come fa a tenere un ritmo una rete ferma?

## Che cosa fa il lettore

Il compito ritmo P 60 (`long_tasks.rhythm`): blocchi di 5 battiti di 2 cicli, uno ogni 60 cicli,
sul 10% dei neuroni, poi 3 periodi (180 cicli) di silenzio senza nessun ingresso. Il lettore è
lineare (ridge 10⁻⁴) su 500 neuroni senza ingresso e deve dare seno e coseno della fase, anche
nel silenzio. Il punteggio è l'aggancio di fase R (1 = perfetto).

Due fatti rendono possibile l'imbroglio:

1. nel silenzio **la fase è una funzione del tempo trascorso dall'ultimo battito**: basta
   sapere quanto tempo è passato, non serve oscillare;
2. `ridge_r2` **normalizza ogni neurone a varianza 1** prima della regressione: una variazione
   di 10⁻⁵ pesa quanto una di 0,1.

Verifica sulla baseline 5 (Numba, seme 0): nel silenzio l'attività dei neuroni letti cambia di
4·10⁻⁵ per ciclo all'inizio e di 3·10⁻⁶ alla fine. La rete si ferma lentamente, e il modo in cui
si ferma è un **orologio** (una clessidra) che dice da quanto è finito l'ultimo battito. Prove:

- **periodi finti**: lo stesso lettore stima la fase di ritmi che non esistono. Periodo 83:
  R 1,00; 137: 0,97; 47: 0,87; 23: 0,44. Un oscillatore a 60 cicli darebbe ~0;
- **rumore**: con un rumore di lettura di 0,0001 sugli stati il ritmo nel silenzio scende a
  0,57, con 0,001 a 0,19; con i battiti resta 0,98.

È il sesto imbroglio di una misura, il primo su un compito invece che sulla fitness EEG.

## Il compito corretto: `score_rhythm_v2`

In `autcell/analysis/long_tasks.py`; `score_rhythm` (v1) resta per riprodurre i vecchi
risultati.

1. **Rumore di lettura** σ = 0,003 (attività in [0, 1]) aggiunto agli stati prima del lettore:
   sotto quella risoluzione non c'è informazione utilizzabile.
2. **Periodi finti**: il lettore stima anche la fase di un ritmo di periodo 1,37·P e
   0,73·P (non presenti nell'ingresso); R_finto è il migliore dei due.
3. **R_off v2 = max(0, R_off − R_finto)**, entrambi con il rumore.

Il rumore da solo non basta: un orologio *grande* lo supera. Il controllo dei periodi finti
da solo nemmeno: un orologio piccolo li segue tutti, ma senza rumore anche un oscillatore ha
R_finto 0,26. Calibrazione (`sintetici.py`, 200 neuroni, `sintetici.json`):

| segnale | v1 R_off | con rumore | R_finto | **v2 R_off** |
|---|---|---|---|---|
| oscillatore, ampiezza 0,05 | 1,00 | 1,00 | 0,09 | **0,91** |
| oscillatore, ampiezza 0,01 | 1,00 | 1,00 | 0,09 | **0,91** |
| oscillatore smorzato (τ 100 cicli) | 1,00 | 0,99 | 0,12 | **0,88** |
| orologio a cellule del tempo, 0,05 | 1,00 | 0,99 | 0,99 | **0** |
| orologio a cellule del tempo, 0,001 | 1,00 | 0,03 | 0,23 | **0** |
| rumore | 0,03 | 0,03 | 0,04 | **0** |

L'orologio a "cellule del tempo" (ogni neurone scatta a un istante diverso dopo l'ultimo
battito) riproduce bene il comportamento della baseline 5. Un orologio fatto di sole
esponenziali, provato prima, non bastava a imitare la rete (v1 0,12): la dinamica vera è più
ricca. Il test `test_rhythm_v2_oscillator_passes_clocks_fail` fissa questa calibrazione.

## Rivalutazione delle baseline (`rivaluta.py`)

Cinque reti a 32³, semi 0–3, stesso compito delle prove 21–33 (13.200 cicli, scarto 2.000;
ampiezza 0,5·guadagno, per neurone con due popolazioni). Poi 3.000 cicli **senza nessun
ingresso**. Medie su 4 semi:

| rete | v1 R_off | **v2 R_off** | con rumore | R_finto | v2 R_on (battiti) | finto senza rumore | Δ nel silenzio tardo | Δ senza ingresso | attività senza ingresso |
|---|---|---|---|---|---|---|---|---|---|
| baseline 3 α 0,1–1 | 0,99 | **0,08** | 0,22 | 0,22 | 0,95 | 0,99 | 9·10⁻⁴ | 9·10⁻⁴ | 0,21 |
| baseline 3 prestazioni α 0,91 | 0,21 | **0,00** | 0,02 | 0,04 | 0,64 | 0,35 | 2·10⁻³ | 2·10⁻³ | 0,27 |
| baseline 4 α J2 | 0,99 | **0,03** | 0,20 | 0,21 | 0,96 | 0,99 | 2·10⁻³ | 2·10⁻³ | 0,21 |
| baseline 5 lenta pura | 0,99 | **0,01** | 0,14 | 0,22 | 0,97 | 0,99 | 4·10⁻⁶ | 1·10⁻⁶ | 0,30 |
| baseline 5 moduli 50/50 | 0,98 | **0,00** | 0,06 | 0,13 | 0,96 | 0,99 | 4·10⁻⁶ | 1·10⁻⁸ | 0,29 |

Δ = variazione media dell'attività dei 500 neuroni letti da un ciclo all'altro; "silenzio
tardo" = 150–240 cicli dopo l'ultimo battito. Valori per seme in `rivaluta.jsonl`.

![v1 e v2](ritmo_v1_v2.png)

![rumore](ritmo_rumore.png)

## La batteria con il ritmo v2 (`batteria_v2.py`)

Per avere i punteggi veri, non stimati, si è rifatto **solo il compito ritmo60** delle tre reti
a 32³, con lo stesso codice delle prove 30–33 (`lunghi.run_task`, `ga9.to_ind`, classe `Mista`,
stessi semi, ingressi e `delay_seed`), backend MLX (versione `d99c847`, 3 processi sulla GPU,
10 run in 4 minuti); base, accumulo e memoria vengono dai run già fatti (Numba). La v1 rifatta
con MLX coincide con quella delle prove 30–33 seme per seme (al centesimo): cambiare backend
non sposta il risultato.

| rete | semi | S v2 | accumulo | mem. lavoro | ritmo v1 | ritmo v2 | L v1 → v2 | (S+L)/2 v1 → **v2** | seme peggiore v2 |
|---|---|---|---|---|---|---|---|---|---|
| baseline 5 moduli 50/50 | 0–3 | 0,86 | 0,91 | 0,91 | 0,98 | 0,00 | 0,93 → 0,61 | 0,894 → **0,730** | 0,725 |
| baseline 5 lenta pura | 0–3 | 0,69 | 0,92 | 0,93 | 0,99 | 0,01 | 0,95 → 0,62 | 0,816 → **0,652** | 0,648 |
| baseline 4 α J2 | 0–1 | 0,67 | 0,79 | 0,92 | 0,99 | 0,00 | 0,90 → 0,57 | 0,789 → **0,623** | 0,610 |

Righe per seme in `batteria_v2.jsonl` e `batteria_v2.txt`. Il vantaggio della baseline 5 resta
intatto (+0,08 sulla lenta pura, +0,11 sulla baseline 4) perché viene dalla memoria breve (S),
non dal ritmo.

## Ripetizione su JAX (Kaggle, due T4)

La rivalutazione (`rivaluta.py`) rifatta da Daniele il 9 dicembre su Kaggle, con il notebook
`colab_jax.ipynb` (master `9ebc51e`, `AUTCELL_BATCH=jax`, una GPU T4, JAX 0.11.1): stesse 5 reti,
stessi 4 semi. Uscita a schermo in `rivaluta_jax.txt`.

| rete (semi 0–3) | v1 MLX → JAX | v2 MLX → JAX |
|---|---|---|
| baseline 3 α 0,1–1 | 0,99 → 0,99 | 0,08 → 0,09 |
| baseline 3 prestazioni α 0,91 | 0,21 → 0,21 | 0,00 → 0,00 |
| baseline 4 α J2 | 0,99 → 0,99 | 0,03 → 0,03 |
| baseline 5 lenta pura | 0,99 → 0,99 | 0,01 → 0,01 |
| baseline 5 moduli 50/50 | 0,98 → 0,98 | 0,00 → 0,00 |

La v1 coincide al centesimo in tutti i 20 run; nella v2 la differenza media è 0,003 e solo 3
run differiscono di più di 0,015 (al massimo 0,04: baseline 3, seme 3, 0,19 → 0,23), come ci
si aspetta da float32 su hardware diverso. Anche il congelamento della baseline 5 senza
ingresso si ripete (Δ ~10⁻⁸). Il risultato non dipende dal backend, e il backend JAX su GPU
Nvidia è verificato sulle baseline nuove (due popolazioni, ritardi eterogenei).

## Che cosa vuol dire

1. **Nessuna baseline tiene un ritmo nel silenzio.** Con la v2 il massimo per seme è 0,19
   (baseline 3, seme 3), la media al massimo 0,08. Il "ritmo nel silenzio" delle prove 20–35
   era in tutte le reti un orologio del tempo trascorso, leggibile solo sotto 0,001.
2. **Le baseline 3 e 4 non si congelano, la 5 sì.** Senza ingresso le reti α 0,1–1 continuano
   a muoversi (Δ ~10⁻³, il livello di quando c'è l'ingresso); le due popolazioni della
   baseline 5 vanno a un punto fisso (Δ 10⁻⁶–10⁻⁸). Anche nelle reti che si muovono, però,
   l'orologio sta in direzioni piccole, sotto il rumore delle fluttuazioni.
3. **Con i battiti il lettore funziona** (v2 R_on 0,95–0,97, tranne la rete delle prestazioni):
   seguire un ritmo presente è facile; continuarlo da sole, nessuna rete lo sa fare.
4. **Effetto sui punteggi**: nei GA 8–9 e nelle prove 30–35 il ritmo vale un terzo di L, cioè
   un sesto di (S+L)/2. Con la v2 al posto della v1 (sezione sopra): moduli 50/50 da 0,894 a 0,730, lenta pura da
   0,816 a 0,652, baseline 4 da 0,789 a 0,623. L'ordine
   fra le reti non cambia; le conclusioni su moduli e due popolazioni (prove 31–35) reggono, ma
   il loro vantaggio sul ritmo (la prova 34 lo attribuiva al modulo lento) era un orologio più
   lento a fermarsi, non un ritmo.
5. Il fatto che una rete lenta si fermi "con memoria" del tempo trascorso è comunque
   un'informazione temporale vera, ma con ampiezze di 10⁻⁵–10⁻⁶ non sopravvivrebbe a nessun
   rumore interno. È un'altra faccia del problema noto: **queste reti non hanno attività
   spontanea propria**.

## Limiti

- Il rumore di lettura (0,003) è una scelta: rappresenta una risoluzione finita, ma il modello
  non ha rumore interno. Un rumore *nella* rete (ingresso di fondo) cambierebbe anche la
  dinamica; non provato.
- La rivalutazione usa i semi 0–3 con `delay_seed` e `long_seed` dei file di configurazione,
  non quelli per seme dei GA (la batteria con la v2, sopra, usa invece quelli dei GA).
- MLX e Numba non sono identici bit per bit: la v1 della baseline 5 con MLX (0,98) coincide con
  quella con Numba della prova 33 (0,98) solo statisticamente.

## Prossimi passi

- Usare **`score_rhythm_v2`** in tutti i prossimi GA e batterie al posto della v1.
- Il compito ora misura qualcosa che nessuna rete sa fare: è un obiettivo vero. Candidati per
  ottenerlo: un ritmo proprio della rete (ritardi con inibizione, prova 23: periodo 4–5 cicli,
  troppo corto), attività spontanea (rumore interno, talamo con punto di lavoro fisso), oppure
  plasticità che impari il periodo.

## File

- `sintetici.py` → `sintetici.json`: calibrazione della v2.
- `rivaluta.py` → `rivaluta.jsonl`: rivalutazione delle baseline (riprende da sola).
- `batteria_v2.py` → `batteria_v2.jsonl`, `batteria_v2.txt`: batteria delle baseline 4 e 5 con il ritmo v2.
- `rivaluta_jax.txt`: la stessa rivalutazione su JAX (Kaggle, T4).
- `grafici.py` → `ritmo_v1_v2.png`, `ritmo_rumore.png`.

```
.venv/bin/python docs/esperimenti/2026-12-09-ritmo-orologio/sintetici.py
caffeinate -is .venv/bin/python docs/esperimenti/2026-12-09-ritmo-orologio/rivaluta.py   # ~7 minuti su M1
.venv/bin/python docs/esperimenti/2026-12-09-ritmo-orologio/grafici.py
```
