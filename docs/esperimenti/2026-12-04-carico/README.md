# Prova pilota "EEG sotto carico", 4 dicembre 2026

Versione: `22f3672` (branch `claude/carico`), backend Numba, fitness EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba,
142 minuti. Versione e hardware sono anche nella prima riga di `carico.log`.

## Perché

Sei giri evolutivi sullo spettro "a riposo" hanno trovato cinque imbrogli, e l'esperimento
[13](../2026-12-03-eeg-memoria/README.md) ha mostrato che spettro da EEG e memoria
occupano zone separate. Cambio di approccio proposto da Daniele: premiare le reti che
**eseguono meglio i compiti** (più difficili da imbrogliare) e verificare l'EEG **sotto
carico**, come in un cervello, che non è mai senza ingresso. Prima del GA, questa prova
risponde alla domanda grezza: sotto carico, le reti che lavorano meglio hanno uno spettro
più da EEG?

## Impostazione (`carico.py`)

Stessa griglia della mappa dell'esperimento 13 (rete A, guadagno 2–33 × α 1–0,1 ×
inibizione 0,35–0,8), seme 0, **364 run**. Per ogni run, da una rete appena creata:

1. **Ingresso bianco** (u uniforme in [−1, 1], ampiezza 0,3 · guadagno sul 20% dei
   neuroni, come per la memoria), 10.000 cicli:
   - compiti sugli ultimi 7.000: MC, capacità quadratica (QC) e incrociata (XC), NARMA-10;
   - **EEG v4 sotto carico** sugli ultimi 5.000 cicli dell'attività media dei neuroni
     **che non ricevono l'ingresso** (l'"elettrodo" non vede direttamente lo stimolo; la
     media su tutta la rete dà gli stessi risultati);
   - **λ sotto carico**: gemelli che ricevono lo stesso ingresso, 400 cicli.
2. **Ingresso 1/f** (rumore rosa, stessa deviazione standard), 6.000 cicli, EEG sugli
   ultimi 5.000. Il rumore rosa da solo prende 0,80: qui conta come la rete lo trasforma.

**Prestazione composta** (0–1) = media di min(MC/25, 1), min(QC/12, 1), min(XC/12, 1),
1 − NRMSE di NARMA-10. Le misure a riposo dello stesso punto (seme 0) vengono dalla mappa.

## Risultati

![prestazioni](carico_prestazioni.png)

Correlazione di Spearman con la prestazione composta (364 run):

| misura | correlazione |
|---|---|
| EEG sotto carico (ingresso bianco) | −0,10 |
| EEG con ingresso rosa | +0,04 |
| EEG a riposo | −0,09 |
| β sotto carico | −0,07 |
| λ a riposo | −0,61 |
| λ sotto carico | −0,57 |
| **\|λ\| sotto carico** | **−0,76** |
| CV dell'attività sotto carico | −0,45 |

1. **Nessuna correlazione tra EEG e prestazioni**, né a riposo né sotto carico né con
   ingresso rosa. Le 13 reti con EEG sotto carico ≥ 0,5 hanno prestazione al massimo
   0,22 (MC ≤ 5,4); le reti con prestazione ≥ 0,6 hanno tutte EEG sotto carico ≤ 0,07.
2. **Il predittore delle prestazioni è la distanza dal bordo del caos sotto carico**:
   |λ| sotto carico, −0,76. Le 8 reti migliori hanno tutte λ sotto carico tra −0,011 e
   +0,006 (salvo una a +0,06). Grafico a destra: sopra λ ≈ 0,02 la prestazione crolla.
3. **La migliore** (guadagno 4, α 1, inibizione 0,65: prestazione 0,89, MC 28, QC 10,5,
   NARMA 0,19) è **congelata a riposo**: senza ingresso va a un punto fisso, con
   l'ingresso si porta a λ ≈ 0. Cinque delle otto migliori sono congelate a riposo. Sotto
   carico la loro attività media è quasi costante con una risonanza stretta a ~0,22
   cicli⁻¹ e uno spettro piatto o in salita (β tra −0,9 e 0): **niente fondo 1/f**.
4. **Sotto carico compaiono spettri da EEG nuovi**: con inibizione 0,8, a riposo tutto
   congelato, l'ingresso bianco produce EEG 0,6–0,8 con β 1,8–2,3 (guadagno 27–33, α
   0,1–0,15). L'ingresso è piatto, quindi il fondo 1/f lo genera la rete. Restano però reti
   con poca memoria (MC ~4–5). Il massimo sotto carico (EEG 0,97, guadagno 22, α 0,35,
   inibizione 0,65) è la stessa zona "up/down" di stanotte, con tracce irregolari e
   intermittenti (non una rampa).
5. **Il carico non sposta il confine del caos**: la mappa di λ sotto carico è quasi uguale
   a quella a riposo (ultima riga del grafico sotto). L'ingresso non "addomestica" le
   reti caotiche.
6. **Ingresso rosa**: la risposta ha β mediano 1,36 (l'ingresso 1,01): in genere la rete
   rende lo spettro più ripido (filtro passa-basso). 24 run superano EEG 0,7, ma la
   correlazione con le prestazioni resta nulla (+0,04).

![griglie](carico_griglie.png)

![tracce](carico_tracce.png)

(Il terzo e il quarto pannello delle tracce sono la stessa rete: il miglior compromesso
min(EEG, prestazione) è proprio il punto "ritmo + memoria" dell'esperimento 13, guadagno 6,
α 0,5, inibizione 0,5: prestazione 0,32, MC 13, EEG 0,49, ritmo a 0,1 cicli⁻¹ su fondo
piatto anche sotto carico.)

## Conclusioni

1. **L'idea regge come strategia di ricerca**: i compiti hanno un predittore netto e
   misurabile (|λ| sotto carico) e una variazione continua, quindi un GA sulle
   prestazioni avrà un gradiente vero. Non ci sono imbrogli in vista: le reti migliori
   ricordano davvero (test su dati non visti).
2. **Ma non c'è correlazione tra spettro da EEG e prestazioni** in questa famiglia di reti
   (16³, rete A, geni guadagno/α/inibizione): le reti migliori sono al bordo del caos
   **sotto carico** e lì lo spettro è piatto; il fondo 1/f viene da fluttuazioni collettive
   lente che le reti brave non hanno. È lo stesso risultato dell'esperimento 13, ora anche
   con l'ingresso acceso.
3. Un GA sulle prestazioni, con questi geni, troverà quasi certamente le reti al bordo
   sotto carico (guadagno 2–5, α alto) e non dirà molto sull'EEG. Per rendere interessante
   la verifica dell'EEG servono **geni nuovi** che possano produrre un fondo 1/f senza
   sincronia: α diverso per ogni neurone (somma di costanti di tempo), modularità. Con
   quelli, il GA sulle prestazioni + EEG sotto carico diventa la prova giusta: se il
   fondo 1/f nasce "gratis" nelle reti brave, la correlazione comparirà.

## File

- `carico.py`: la prova; `grafici.py`: statistiche e grafici.
- `carico/carico.jsonl` (un run per riga), `carico/tracce.npz` (attività media dei
  neuroni senza ingresso, ultimi 5.000 cicli, ingresso bianco e rosa); `carico.log`
  (locale, escluso da git).
