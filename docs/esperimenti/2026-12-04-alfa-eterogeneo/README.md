# α eterogeneo: un fondo 1/f senza sincronia? 4 dicembre 2026

Versione: `6ae80f4` (branch `claude/alfa-eterogeneo`), backend Numba, fitness EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba,
139 minuti. Versione e hardware sono salvati in ogni riga di `alfa/alfa.jsonl`.

## Perché

L'esperimento [13](../2026-12-03-eeg-memoria/README.md) ha proposto l'ipotesi "sincronia
contro diversità": il fondo 1/f del modello nasce solo da grandi fluttuazioni collettive,
che cancellano la memoria. Il [14](../2026-12-04-carico/README.md) ha trovato che le reti
migliori nei compiti stanno al bordo del caos **sotto carico** e hanno uno spettro piatto.
Idea (McWhorter 1957): una somma di filtri con **costanti di tempo distribuite
log-uniformemente** su più scale dà uno spettro 1/f anche senza nessuna sincronia. Se
ogni neurone ha un suo α, le reti che lavorano bene potrebbero acquistare un fondo 1/f
senza perdere prestazioni.

## Il modello

Nuovo parametro `neuron.membrane_alpha_min` (commit `6ae80f4`): se è tra 0 e
`membrane_alpha`, ogni neurone ha un α estratto log-uniforme in
[`membrane_alpha_min`, `membrane_alpha`] (costante di tempo 1/α da 1 a 1/α_min cicli).
L'estrazione è deterministica dato `init.seed`, con un generatore separato (lo stato
iniziale non cambia), ed è implementata nei backend NumPy e Numba (test di equivalenza in
`tests/test_numba_backend.py`, altri test in `tests/test_alpha_het.py`). Con 0 (default)
il modello è identico a prima: il controllo omogeneo ripete esattamente la prova 14 (MC
28,08 sulla rete migliore).

## Impostazione (`alfa.py`)

Rete A, 16³, guadagno 2, 3, 4, 5, 6, 8 × inibizione 0,5, 0,65 (la zona delle reti
migliori della prova 14) × due serie:
- α_max = 1, α_min = 1 (controllo), 0,3, 0,1, 0,03, 0,01, 0,003;
- α_max = 0,5, α_min = 0,5 (controllo), 0,1, 0,03, 0,01;

× 2 semi = **240 run**. Per ogni run le misure a riposo (8.000 cicli) e sotto carico
(come la prova 14: compiti, EEG dei neuroni senza ingresso e λ con ingresso bianco; EEG
con ingresso rosa).

Oltre all'EEG v4 si calcola un **"EEG forma"**: lo stesso punteggio sul segnale riportato a
una fluttuazione relativa (CV) di 0,05. Lo spettro non cambia; si salta solo la soglia
CV < 0,005 con cui la v4 scarta le reti ferme. Misura quindi solo la **forma** dello spettro.

## Risultati

| α_max | α_min | prestazione (mediana / max) | MC mediana | λ sotto carico | β sotto carico | CV | EEG v4 max | EEG forma max |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 (omogeneo) | 0,56 / 0,89 | 16,7 | +0,044 | −1,25 | 0,025 | 0,06 | 0,06 |
| 1 | 0,3 | 0,57 / 0,81 | 15,8 | −0,007 | −0,54 | 0,004 | 0,38 | 0,54 |
| 1 | 0,1 | 0,56 / 0,84 | 15,2 | −0,011 | −0,42 | 0,0009 | 0 | 0,79 |
| 1 | 0,03 | 0,53 / 0,78 | 14,2 | −0,010 | −0,01 | 0,0005 | 0 | 0,80 |
| 1 | 0,01 | 0,51 / 0,79 | 13,1 | −0,010 | +0,25 | 0,0004 | 0 | 0,78 |
| 1 | 0,003 | 0,47 / 0,75 | 12,3 | −0,010 | +0,31 | 0,0003 | 0 | 0,49 |
| 0,5 | 0,5 (omogeneo) | 0,48 / 0,73 | 14,0 | −0,009 | +0,11 | 0,001 | 0,49 | 0,49 |
| 0,5 | 0,1 | 0,38 / 0,63 | 10,8 | −0,012 | +0,86 | 0,0004 | 0 | 0,95 |
| 0,5 | 0,03 | 0,34 / 0,63 | 9,7 | −0,013 | +1,04 | 0,0003 | 0 | 0,93 |
| 0,5 | 0,01 | 0,31 / 0,56 | 9,2 | −0,012 | +1,08 | 0,0002 | 0 | 0,94 |

![sintesi](alfa_sintesi.png)

1. **L'eterogeneità inclina lo spettro verso 1/f, come previsto.** Il β sotto carico
   sale con continuità al diminuire di α_min: da −1,25 a +0,3 con α_max 1, fino a ≈ 1
   (dentro la banda 1/f) con α_max 0,5 (grafico al centro).
2. **E porta le reti al bordo del caos.** Con α omogeneo e guadagno alto molte reti sono
   caotiche sotto carico (λ mediano +0,044); con α eterogeneo il λ mediano è −0,01 in
   tutti i gruppi. Per esempio guadagno 8, inibizione 0,65: omogeneo λ +0,18–0,25,
   prestazione 0,23–0,47; con α 0,1–1, λ −0,007/+0,004, prestazione 0,63–0,69. Le
   costanti di tempo lunghe smorzano il caos.
3. **Il prezzo è la memoria, ma piccolo con α_max = 1**: prestazione mediana da 0,56 a
   0,51 con α_min 0,01; più forte con α_max 0,5 (da 0,48 a 0,31). Correlazione tra
   prestazione e β sotto carico −0,46: più l'1/f è ripido, meno la rete rende.
4. **Le fluttuazioni sono minuscole.** Il CV dell'attività media scende da 0,025 a
   0,0002–0,001: sotto la soglia di 0,005 della v4, che quindi dà 0 a quasi tutti i run
   eterogenei. È esattamente il segno dell'ipotesi: un fondo 1/f **senza sincronia** è
   la somma di fluttuazioni indipendenti, che nella media si cancellano quasi del tutto.
   (Non è rumore numerico: la deviazione standard minima è ~1e-5, mille volte sopra la
   risoluzione float32, e le tracce hanno struttura.)
5. **La forma da EEG c'è, ma raramente insieme alle prestazioni.** Con α_max 0,5 la forma
   arriva a 0,93–0,95 (β 1,4–1,9), ma con prestazione ~0,3 (MC 8–10). Il miglior
   compromesso è **guadagno 8, inibizione 0,65, α 0,1–1, seme 1**: forma 0,79 (β 0,83),
   prestazione 0,63, MC 17, λ −0,007. Con il seme 0 la stessa configurazione ha forma
   0,37 e prestazione 0,69: **di nuovo fragile sul seme**. Spesso la forma perde punti
   per un fondo che si appiattisce alle frequenze più basse (un "ginocchio"), che la v4
   penalizza.
6. Correlazione di Spearman tra prestazione ed EEG forma: **−0,31**; con l'EEG v4 +0,05.
   Ancora nessuna correlazione positiva tra spettro da EEG e capacità di calcolo.

![tracce](alfa_tracce.png)

Nelle tracce: il miglior compromesso (primo pannello) ha un'attività quasi costante
(0,208–0,210) con fluttuazioni lente e irregolari e uno spettro che scende da ~0,02
cicli⁻¹ in su; il suo controllo omogeneo (secondo) è caotico, con un picco e potenza
alle alte frequenze. Il terzo pannello (α_max 0,5) ha lo spettro più vicino a 1/f^1,5, ma
fluttua di 1e-5 su 0,336.

## Conclusioni

1. **L'idea di McWhorter funziona nel modello**: costanti di tempo eterogenee danno un
   fondo che si avvicina a 1/f senza sincronia, e in più portano le reti al bordo del caos
   sotto carico, dove calcolano bene.
2. **Ma il segnale "da elettrodo" diventa minuscolo**: senza sincronia la media cancella
   le fluttuazioni. In un EEG vero l'ampiezza è dovuta proprio alla sincronia di grandi
   popolazioni: una rete del tutto asincrona non sarebbe visibile da un elettrodo sul
   cranio. La tensione "sincronia contro diversità" si sposta ma non sparisce: ora la
   forma c'è, manca l'ampiezza.
3. Spettro 1/f e prestazioni restano debolmente **in conflitto** (−0,31 / −0,46): più
   costanti di tempo lunghe = più 1/f e meno memoria veloce. Il compromesso migliore
   (α 0,1–1) è fragile sul seme.

## Idee per il seguito

- **Ampiezza**: decidere se è un requisito. Se sì, serve un po' di sincronia **lenta e
  debole** sopra una dinamica asincrona: per esempio la modularità (moduli asincroni
  dentro, accoppiati debolmente tra loro), o un ingresso comune lento a tutta la rete
  (come il talamo).
- **GA sulle prestazioni** con i geni α_min e α_max (più guadagno, inibizione), registrando
  EEG forma, β e CV sotto carico: l'eterogeneità aiuta le prestazioni nelle reti a
  guadagno alto (punto 2), quindi il GA potrebbe sceglierla da sé, e vedremo con che
  spettro.
- La v4 penalizza il "ginocchio" alle basse frequenze; negli EEG veri un ginocchio
  esiste (fondo aperiodico con knee). Da riconsiderare se diventa il limite principale.

## File

- `alfa.py`: l'esperimento; `grafici.py`: statistiche e grafici (`alfa_sintesi.png`,
  `alfa_tracce.png`).
- `alfa/alfa.jsonl` (un run per riga), `alfa/tracce.npz` (attività a riposo, sotto
  carico bianco e rosa); `alfa.log` (locale, escluso da git).
