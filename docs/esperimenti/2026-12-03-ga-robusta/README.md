# Giro evolutivo 5, "GA robusta": 4 semi per individuo, 32³, 3 dicembre 2026

Versione: `c34727b` (branch `claude/ga-robusta`); ripreso dopo uno spegnimento del Mac con
`17f812f` e seconda fase con `0cfd28d`, che cambiano solo gli script (il pacchetto
`autcell` è lo stesso di `2f00ac5`). Backend Numba, fitness `eegscore4.py`.

Hardware: Mac M1 (vedi "Macchine" in `CLAUDE.md`), 8 processi × 1 thread Numba.

## Perché

Il giro 4 aveva trovato una ricetta con la membrana che dà un fondo 1/f, ma fragile:
con semi casuali diversi solo 5 run su 20 avevano un vero spettro da EEG
([fitness v4](../2026-12-03-fitness-v4/README.md)). Obiettivo: una ricetta che dia uno
spettro da EEG in **almeno 3 semi su 4**, valutando ogni individuo su più semi e
premiando il peggiore. Già a 32³, per non dover ritarare tutto dopo (il caos cresce con
la dimensione).

## Impostazione (`ga5.py`, dal `ga4.py` del giro 4)

- Fitness del seme: EEG v4 × cancello sul caos (λ 0,02–0,2, gemelli con `V`, 400
  cicli). **Fitness dell'individuo = minimo sui 4 semi** (`init.seed` 0–3); salvati
  anche media, media − deviazione standard e i valori per seme.
- Rete 32³, 10.000 cicli, primi 1.500 scartati; congelamento su finestre di 500 cicli
  dal ciclo 1.000, come nel giro 4.
- Backend Numba, `weight_stats_every = 1000`, 8 processi × 1 thread.
- Geni e intervalli di `ga4.py`, tranne Kandel e retrodiffusione, fissati a `false`:
  il backend Numba non li supporta e il giro 4 li aveva comunque scartati.
- Cache per (individuo, seme). 8 generazioni da 12 (2 élite, 8 figli dei 4 migliori,
  2 immigrati). La generazione 0 ha 20 individui: le 12 reti distinte del giro 4 con
  fitness v4 ≥ 0,99, 6 variazioni della ricetta (guadagno 18–33, α 0,28–0,40,
  inibizione 0,60–0,70) e 2 casuali.
- Prima un test breve (1 generazione, 2.000 cicli) per verificare lo script.
- 90 individui, 360 run, ~83 minuti di calcolo. Il Mac si è spento dopo la generazione
  0; il giro è ripreso con `--riprendi`, che ricarica la cache e ripercorre il GA dallo
  stesso seme casuale (stessa popolazione verificata). Il resto è girato sotto
  `caffeinate -is`.

## Risultati del GA

| generazione | miglior minimo | individui con ≥ 3 semi buoni |
|---|---|---|
| 0 | 0,003 | 0/20 |
| 1 | 0,003 | 0/12 |
| 2 | 0,006 | 0/12 |
| 3 | 0,006 | 0/12 |
| 4 | 0,082 | 0/12 |
| 5 | 0,082 | 0/12 |
| 6 | 0,310 | 0/12 |
| 7 | 0,310 | 0/12 |

![evoluzione](evoluzione.png)

- **Nessun individuo raggiunge l'obiettivo.** Nessuno ha 3 semi buoni (fitness del seme
  ≥ 0,8) su 4; solo 8 run su 360 superano 0,8.
- **A 32³ la ricetta del giro 4 è troppo caotica**: λ ha mediana 0,36 e solo il 12% dei
  run cade in 0,02–0,2. Gli spettri spesso sembrano da EEG (punteggio fino a 0,98), ma
  il cancello sul caos li azzera.
- Per 4 generazioni tutti i minimi sono rimasti sotto 0,01: la classifica dipendeva da
  differenze di millesimi, cioè dal rumore. Per questo era stata preparata una seconda
  fase con fitness = media − deviazione standard (`ga5b.py`, riparte dalla cache); è
  stata fermata subito dopo la generazione 0 (nessun run nuovo) per il problema sotto.
- Il GA spinge l'inibizione verso l'alto: il "migliore" ha inibizione **0,75, il limite
  del gene**.

## Il controllo delle tracce: il quarto imbroglio

Guardando tracce e spettri dei migliori su tutti e 4 i semi (`fase1_migliori.png`):

![migliori](fase1_migliori.png)

- **Il "migliore" (`92dd05bd97`, minimo 0,31) non è una rete viva**: è una rampa lenta e
  regolare da 0,04 a 0,08 in 10.000 cicli, quasi senza fluttuazioni. Il caos debole
  "robusto" (λ 0,011–0,020 su tutti i semi) è una rete quasi ferma che deriva. La
  fitness toglie solo il trend lineare: la curvatura della rampa dà uno spettro ripido
  (β 2,3–3,2) e un punteggio di 0,3–0,5. È il **quarto modo di aggirare la fitness**.
- **A 32³ il transitorio dura molto più di 1.500 cicli.** Nella seconda rete
  (`0ed08e4a5c`, 0,89 su un seme) l'attività sale da 0,07 a 0,12 fino a ~4.000 cicli, e
  la parte "1/f" alle basse frequenze dello spettro viene da quella salita.

`analisi.py` misura il problema su tutti i run (`transitorio.png`):

![transitorio](transitorio.png)

- il transitorio (media mobile di 200 cicli che entra entro 1 deviazione standard dal
  livello finale) finisce in mediana a **~4.000 cicli**: oltre 1.500 nel 75% dei run,
  oltre 4.000 nel 50%. Un gruppo di run non si stabilizza mai entro 10.000 cicli;
- la deriva tra inizio (1.500–4.000) e fine (7.000–10.000) della finestra di misura
  supera 2 deviazioni standard in 137 run su 338. Tra i 31 run con punteggio EEG ≥ 0,8,
  **19 hanno una deriva**; tra gli 8 con fitness del seme ≥ 0,8, 6;
- i 2 run buoni senza deriva grande (`5c8d7684d6` e `1b49fa64f4`, seme 1) non sono veri
  1/f nemmeno loro (`run_buoni.png`): il transitorio finisce intorno a 2.500 cicli e la
  sua coda cade nella finestra, poi l'attività è stazionaria, rumore veloce più un ritmo
  a ~0,07 cicli⁻¹, **senza gli stati up/down** che a 16³ davano l'1/f.

![run buoni](run_buoni.png)

Per questo la verifica dei migliori con i semi 4–7 (`verifica.py`, pronto) non è stata
fatta: avrebbe misurato lo stesso artefatto.

## Conclusioni

1. **Risultato negativo**: nessuna rete del giro 5 ha un vero spettro da EEG a 32³,
   tanto meno su 3 semi su 4.
2. **A 32³ la ricetta del giro 4 non funziona**: è troppo caotica e perde gli stati
   up/down. Il GA cerca di frenare il caos con più inibizione e arriva al limite del
   gene (0,75).
3. **La misura va corretta prima di qualsiasi altro giro a 32³**: il transitorio è
   lungo ~4.000 cicli e la fitness v4 premia le rampe e le derive lente (quarto
   imbroglio).
4. La fitness = minimo su 4 semi, finché tutti valgono quasi 0, non dà direzione al
   GA: media − deviazione standard è un'alternativa migliore.

## Limiti

- Un solo giro, 90 individui: lo spazio dei parametri a 32³ è esplorato poco, e la
  generazione 0 era tutta sulla ricetta del giro 4.
- Il limite dell'inibizione (0,30–0,75) viene da `ga4.py` ed è stato raggiunto.
- La misura della durata del transitorio è grezza (soglia di 1 deviazione standard
  sulla parte finale).

## Prossimi passi

1. **Fitness v5**: scartare almeno 5.000 cicli (run da 15.000) e penalizzare rampe e
   derive lente, calibrando la penalità su segnali sintetici: un vero 1/f ha per natura
   medie che vagano e non deve perdere punti (vedi la nota della v3 sulla deriva).
2. Allargare il gene dell'inibizione (fino a 0,85) ed esplorare di più a 32³, con
   fitness = media − deviazione standard.
3. In alternativa, rendere prima robusta la ricetta a 16³ (transitorio breve, run 8
   volte più economici) e poi riscalarla.

## File

- `ga5.py`: il GA (con `--riprendi`); `ga5b.py`: seconda fase con media − deviazione
  standard (fermata); `verifica.py`: verifica con semi nuovi (non usata).
- `analisi.py`: statistiche di transitorio, deriva e geni, e `transitorio.png`;
  `grafici.py`: `evoluzione.png`, `fase1_migliori.png`, `run_buoni.png`.
- `ga5/semi.jsonl` (un run per riga), `ga5/individui.jsonl` (un individuo per riga, con
  i valori per seme), `ga5/migliori.json`, `ga5/meta.json`: tutti con versione e
  hardware. `ga5/tracce.npz`: le 360 tracce di attività (float32, 10,8 MB).
- `ga5.log`, `ga5b.log`: i log dei run.
