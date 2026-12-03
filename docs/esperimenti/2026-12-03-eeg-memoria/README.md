# Giro evolutivo 6, "EEG + memoria", 3 dicembre 2026 (sera)

Versione: `1038ef5` (branch `claude/notte`), backend Numba, fitness EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`) × cancello largo sul caos × memoria.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba.
Versione e hardware sono salvati anche in ogni riga di `ga6/semi.jsonl`.

> **Stato**: report scritto dopo 8 generazioni (340 run). Il GA è stato fermato dopo la
> generazione 17 per lasciare il posto alla [mappa sistematica](#la-mappa) (stessa
> cartella, `mappa.py`). Numeri e grafici vanno aggiornati con `grafici_ga6.py` sui dati
> finali; le conclusioni qui sotto non dipendono dalle ultime generazioni (la fitness era
> ferma dalla generazione 1).

## Perché

Gli esperimenti [11](../2026-12-03-memoria/README.md) e
[12](../2026-12-03-nonlineare/README.md) hanno trovato che la memoria e la capacità di
calcolo sono massime nelle reti ordinate ma vive (λ ≈ −0,01) e minime nelle reti "da
EEG" del giro 4. Domanda: esiste da qualche parte nello spazio dei parametri una rete che
abbia **entrambe** le proprietà? Un GA che premia il prodotto delle due dovrebbe trovarla,
se c'è.

## Impostazione (`ga6.py`)

- Per ogni individuo e seme (0, 1, 2), una simulazione 16³: 8.000 cicli senza ingresso
  (3.000 scartati) → punteggio EEG v4 e λ (gemelli, 400 cicli); poi, dallo stesso stato,
  5.000 cicli con la corrente esterna (u uniforme, 20% dei neuroni, ampiezza 0,3 ·
  guadagno) → memory capacity MC, capacità quadratica e incrociata, NARMA-10.
- **Fitness del seme = EEG × cancello(λ) × min(1, MC/20)**. Il cancello vale 1 per
  −0,02 ≤ λ ≤ 0,2: più largo di quello dei giri 4–5 (che partiva da 0,02), per non
  escludere a priori le reti appena ordinate, dove la memoria è massima.
- Fitness dell'individuo = media − deviazione standard sui 3 semi (lezione del giro 5).
- Geni di `ga4.py`, inibizione fino a 0,85; Kandel e retrodiffusione spenti (backend
  Numba). Generazione 0: rete A senza membrana con guadagno 3, 4, 6, 8 (le campionesse
  di memoria), la ricetta EEG del giro 4 e varianti, i migliori del giro 4, 3 casuali.
  Poi generazioni da 16: 3 élite, figli dei 5 migliori, 2 immigrati.
- Registrata anche la **deriva** (differenza tra le medie del primo e dell'ultimo terzo
  della finestra, in deviazioni standard del segnale senza trend), non usata nella fitness.
- ~13 minuti per generazione sul Pi.

## Risultati

| generazione | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| miglior fitness | 0,029 | 0,035 | 0,034 | 0,030 | 0,037 | 0,031 | 0,033 | 0,032 |

**La fitness non è mai salita sopra 0,04**: il GA non ha trovato nessuna direzione.

![EEG contro memoria](ga6_eeg_memoria.png)

Su 340 run (95 congelati senza ingresso):

| gruppo | run | l'altra proprietà |
|---|---|---|
| spettro da EEG ≥ 0,8 | 36 | MC al massimo **5,6** (mediana 2,7) |
| MC ≥ 10 | 12 | EEG al massimo **0,01** |
| MC ≥ 15 | 2 | EEG al massimo 0,01 |

1. **Le due proprietà occupano zone separate** (grafico a sinistra): una colonna di reti
   con spettro da EEG e poca memoria (MC 1–6, λ 0,05–0,2), e una riga di reti con molta
   memoria e spettro per niente da EEG (MC 8–17, EEG ≈ 0). In mezzo non c'è nulla: nessun
   run supera la curva "fitness 0,2".
2. **Il quinto imbroglio** (lo stesso del quarto): il "migliore" (fitness 0,037, soglia
   additiva, guadagno 27, α 0,24, inibizione 0,71) è **una rampa liscia** da 0,05 a 0,12
   (`ga6_tracce.png`, primo pannello). Il suo spettro è una retta ripidissima (β ≈ 5) che
   la v4 premia comunque con 0,25 e il cancello largo lascia passare (λ ≈ −0,02). Con il
   cancello del giro 4 (λ ≥ 0,02) sarebbe stato scartato: allargare il cancello ha
   riaperto la porta alle reti quasi ferme che derivano.
3. **La deriva distingue nettamente le rampe**: i run con EEG ≥ 0,8 hanno deriva mediana
   0,1 e massima 3; le rampe con EEG 0,25 tra 47 e 78. Una soglia intorno a 10 è un
   candidato naturale per la fitness v5 (da calibrare su EEG sintetici).
4. La rete con più memoria tra quelle vive (MC 16,7) è la **rete A della baseline**
   (guadagno 6, senza membrana, seme 1): attività globale quasi costante con un picco a
   ~0,15 cicli⁻¹, nessun fondo 1/f.

![tracce](ga6_tracce.png)

## Conclusioni

1. **Risultato negativo, ma netto**: nello spazio esplorato (16³, geni del giro 4) le
   reti con spettro da EEG e quelle con memoria sono **disgiunte**. Non è un problema di
   ottimizzazione: tra le due zone non c'è niente da ottimizzare.
2. Una fitness a prodotto, quando le due zone non si toccano, **non dà gradiente**: il GA
   resta fermo e alla fine trova l'imbroglio (rampe).
3. Le rampe tornano appena il cancello sul caos si allarga: serve la fitness v5 con una
   penalità per la deriva.

## Teorie e idee

### Perché le due proprietà sono in conflitto (ipotesi)

**Sincronia contro diversità.** L'EEG misura la **media** dell'attività di molti neuroni.
Perché la media fluttui molto e lentamente (fondo 1/f, stati up/down) servono tanti
neuroni che si muovono **insieme**: modi collettivi, correlazioni a lungo raggio. La
memoria e il calcolo vogliono il contrario: uno stato **ad alta dimensione**, in cui
neuroni diversi rappresentano cose diverse e un ingresso lascia una traccia distinta che
non viene cancellata.

- La campionessa di memoria (A, guadagno 4) ha λ ≈ 0, nessun neurone fermo, ma
  un'attività globale **quasi costante** (fluttuazione relativa 0,6%): dentro è ricca,
  da fuori è piatta, perché le fluttuazioni dei 4.096 neuroni non sono correlate e la
  media le cancella.
- Le reti "da EEG" hanno grandi fluttuazioni collettive (con la membrana, a 16³, anche
  stati up/down): ogni
  transizione coinvolge quasi tutta la rete e **sovrascrive lo stato**, cancellando la
  traccia degli ingressi.

Se è così, la tensione non è un difetto dei parametri ma una proprietà strutturale di una
rete **omogenea**, in cui tutti i neuroni sono equivalenti e accoppiati allo stesso modo.

### Come fa il cervello (idee da provare)

1. **Eterogeneità delle costanti di tempo.** Una somma di processi con costanti di tempo
   distribuite su molte scale (per esempio log-uniformi) dà uno spettro 1/f **anche
   senza dinamica collettiva** (è la spiegazione classica del rumore 1/f nei
   semiconduttori, McWhorter 1957). Con α diverso per ogni neurone (proposta 3), una
   rete ordinata, con molta memoria, potrebbe avere un'attività globale 1/f
   semplicemente filtrando il proprio ingresso. Il fondo aperiodico dell'EEG viene
   in effetti attribuito soprattutto al filtraggio delle correnti sinaptiche.
2. **Il cervello non è mai senza ingresso.** Misuriamo lo spettro "a riposo" senza alcun
   ingresso, ma la corteccia riceve sempre un bombardamento di attività da talamo e altre
   aree. Una rete ordinata guidata da rumore potrebbe avere uno spettro da EEG. Prova
   semplice: misurare lo spettro dell'attività globale **durante** la stimolazione,
   proprio nelle reti con molta memoria.
3. **Modularità.** Il cervello è fatto di moduli (colonne, aree) molto connessi al loro
   interno e poco tra loro. Ogni modulo può restare ordinato e ricco (memoria), mentre la
   coordinazione lenta e debole tra moduli dà le fluttuazioni collettive lente che l'EEG
   vede. Nel nostro reticolo tutti i neuroni hanno gli stessi vicini: niente moduli.
4. **Scale spaziali diverse.** Un elettrodo EEG vede milioni di neuroni, ma il calcolo
   avviene in codici sparsi e locali. Si potrebbe accettare che la rete che calcola e il
   segnale "da EEG" vivano a scale diverse: misurare lo spettro su sottopopolazioni
   (gli "elettrodi" del modello) invece che sulla media globale.
5. **Criticità di valanga invece del caos.** Il "bordo" rilevante per il cervello
   potrebbe essere quello delle valanghe neuronali (rapporto di ramificazione ≈ 1, Beggs e
   Plenz 2003) più che λ ≈ 0. Le due cose non coincidono sempre; vale la pena misurarlo.
6. **Una fitness a frontiera (Pareto)** invece che a prodotto, se si vuole ancora usare un
   GA: tiene vive le soluzioni migliori per EEG, per memoria e i compromessi, e mostra la
   frontiera invece di restare fermo.

## La mappa

Subito dopo il GA gira `mappa.py`: guadagno (13 valori, 2–33) × α (7 valori, 1–0,1) ×
inibizione (0,35–0,8), 2 semi, 728 run, con le stesse misure e senza fermarsi sulle reti
congelate (per misurare la memoria anche di quelle). Senza una fitness da aggirare,
mostra dove passa il confine tra le due zone. Report a parte quando sarà finita.

## File

- `ga6.py`: il GA; `grafici_ga6.py`: statistiche e grafici (`ga6_eeg_memoria.png`,
  `ga6_tracce.png`).
- `ga6/semi.jsonl` (un run per riga, con versione e hardware), `ga6/individui.jsonl`,
  `ga6/migliori.json`, `ga6/meta.json`; `ga6.log`.
- `mappa.py`: la mappa sistematica.
