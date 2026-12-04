# Giro evolutivo 6, "EEG + memoria", 3 dicembre 2026 (sera)

Versione: GA `1038ef5`, mappa `ffa227e` (branch `claude/notte`), backend Numba, fitness
EEG v4 (`../2026-12-03-fitness-v4/eegscore4.py`) × cancello largo sul caos × memoria.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba.
Versione e hardware sono salvati anche in ogni riga di `ga6/semi.jsonl` e `mappa/mappa.jsonl`.

> **Stato**: finito. Il GA è stato fermato dopo 18 generazioni (711 run) per lasciare il
> posto alla [mappa sistematica](#la-mappa) (728 run, 7 ore). La mappa conferma il
> risultato del GA e lo precisa: la memoria convive con un **ritmo**, non con un fondo 1/f.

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

| generazione | 0 | 2 | 4 | 6 | 8 | 10 | 12 | 14 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|
| miglior fitness | 0,029 | 0,034 | 0,037 | 0,033 | 0,050 | 0,075 | 0,094 | 0,107 | 0,113 | 0,115 |

**Per 8 generazioni la fitness è rimasta ferma sotto 0,04; poi è salita fino a 0,115, ma
solo perfezionando l'imbroglio** (punto 2): tutti gli individui sopra 0,05 delle ultime
generazioni sono rampe lisce (EEG 0,25, deriva mediana 45) a cui il GA ha aggiunto
memoria (MC da 5 a 9).

![EEG contro memoria](ga6_eeg_memoria.png)

Su 711 run (144 congelati senza ingresso):

| gruppo | run | l'altra proprietà |
|---|---|---|
| spettro da EEG ≥ 0,8 | 49 | MC al massimo **6,5** (mediana 2,3) |
| MC ≥ 10 | 23 | EEG al massimo **0,01** |
| MC ≥ 15 | 2 | EEG al massimo 0,01 |

1. **Le due proprietà occupano zone separate** (grafico a sinistra): una colonna di reti
   con spettro da EEG e poca memoria (MC 1–6, λ 0,05–0,2), e una riga di reti con molta
   memoria e spettro per niente da EEG (MC 8–17, EEG ≈ 0). In mezzo non c'è nulla: nessun
   run supera la curva "fitness 0,2".
2. **Il quinto imbroglio** (lo stesso del quarto): il "migliore" (fitness 0,115, soglia
   additiva, guadagno 20, α 0,54, inibizione 0,68, MC 9) è **una rampa liscia** da 0,05 a
   0,13 (`ga6_tracce.png`, primo pannello), come il migliore delle prime generazioni. Il
   suo spettro è una retta ripidissima (β ≈ 5) che la v4 premia comunque con 0,25 e il
   cancello largo lascia passare (λ ≈ −0,008). Con il
   cancello del giro 4 (λ ≥ 0,02) sarebbe stato scartato: allargare il cancello ha
   riaperto la porta alle reti quasi ferme che derivano.
3. **La deriva distingue le rampe**: i run con EEG ≥ 0,8 hanno deriva mediana 0,1 e
   massima 10,5; le rampe delle ultime generazioni tra 6 e 78 (mediana 45). La
   separazione non è perfetta: per la fitness v5 conviene una penalità morbida (per
   esempio da 10 a 25) calibrata su EEG sintetici, oppure un controllo diretto della
   pendenza (β > 3 non è un EEG).
4. La rete con più memoria tra quelle vive (MC 16,7) è la **rete A della baseline**
   (guadagno 6, senza membrana, seme 1): attività globale quasi costante con un picco a
   ~0,15 cicli⁻¹, nessun fondo 1/f.

![tracce](ga6_tracce.png)

## Conclusioni

1. **Risultato negativo, ma netto**: nello spazio esplorato (16³, geni del giro 4) le
   reti con spettro da EEG e quelle con memoria sono **disgiunte**. Non è un problema di
   ottimizzazione: tra le due zone non c'è niente da ottimizzare.
2. Una fitness a prodotto, quando le due zone non si toccano, **non dà gradiente**: il GA
   resta fermo e poi trova l'imbroglio (rampe), che per 10 generazioni perfeziona.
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

Dopo il GA, `mappa.py` ha misurato una griglia regolare senza nessuna fitness da aggirare:
rete A della baseline, guadagno (13 valori, 2–33) × α (7 valori, 1–0,1) × inibizione
(0,35, 0,5, 0,65, 0,8), 2 semi, **728 run**. Stesse misure del GA, ma senza fermarsi sulle
reti congelate, per misurare la memoria anche di quelle.

![mappe](mappa_griglie.png)

Le quattro righe sono, per ogni inibizione (colonne), il punteggio EEG, la pendenza β
dello spettro, la memoria MC e λ, in funzione del guadagno (orizzontale) e di α
(verticale). Il puntino bianco indica le reti congelate senza ingresso.

1. **Le reti con lo spettro da EEG stanno in un angolo solo**: inibizione 0,65, guadagno
   22–33, α 0,25–0,35 (λ 0,04–0,18, stati up/down come nel giro 4). Lì la MC è 1–3,5.
   Solo 5 run su 728 superano EEG 0,8, **tutti con il seme 0**: l'angolo è fragile.
2. **La memoria sta sul bordo opposto**: guadagno basso (2–6), α alto, λ ≈ 0. Massimo
   MC 27 (guadagno 4, α 1, inibizione 0,65): **una rete congelata** (punto fisso, nessuna
   attività spontanea) che con l'ingresso si comporta da filtro lineare ricco. Le reti
   congelate senza ingresso hanno MC mediana 8,4; quelle vive con λ < 0,02 10,5; con
   0,02 ≤ λ < 0,2 6,7; quelle caotiche (λ ≥ 0,2) 0,8. Con inibizione 0,8 quasi tutto è
   congelato (162 run su 182).
3. **I "compromessi" sono un ritmo, non un EEG.** Il punto migliore per la fitness del
   giro 6 (guadagno 6, α 0,5, inibizione 0,5: EEG 0,35–0,54, MC 11–19, λ 0,07; fitness
   0,34 contro lo 0,115 del GA) **non è un'altra rampa**, ma non è nemmeno un EEG: è
   un'**oscillazione regolare a ~0,1 cicli⁻¹** con inviluppo che varia, su un fondo
   **piatto o in salita** (β da −0,3 a −1). Lo stesso vale per tutti i punti sopra
   fitness 0,2. La v4 dà circa 0,3–0,5 a un ritmo con burst anche senza fondo 1/f
   (picco, entropia e burst pesano il 55%), per questo prende punteggi intermedi. Il GA
   non lo aveva trovato perché il guadagno 6 con α 0,5 e inibizione 0,5 stava fuori dalle
   zone che esplorava.
4. **Fondo 1/f e memoria non si incontrano mai.** Tra le reti vive, 56 hanno β tra 1 e 2
   e alcune hanno MC fino a 20. Ma le tracce mostrano che sono falsi positivi della
   pendenza: alternanze ciclo per ciclo (periodo 2, penalizzate dalla v4), o un picco
   ritmico senza fondo che sale alle basse frequenze (penalità "fondo basso"). Nessuna
   rete ha insieme un vero fondo 1/f e MC > 6,5.

![EEG contro memoria](mappa_eeg_memoria.png)

![tracce](mappa_tracce.png)

### Che cosa cambia nelle conclusioni

- Il risultato negativo resta, ed è più preciso: **la memoria convive con un ritmo** (una
  rete al bordo del caos che oscilla a ~0,1 cicli⁻¹ ricorda bene, MC 11–19) **ma non con
  il fondo aperiodico 1/f** e gli stati up/down, che in questo modello vengono solo da
  grandi fluttuazioni collettive di reti caotiche (vedi "Sincronia contro diversità").
- Il ritmo è già una mezza buona notizia: l'EEG vero è un ritmo (α, β) **sopra** un fondo
  1/f. Manca il fondo. L'idea delle costanti di tempo eterogenee (idea 1 sopra) serve proprio a
  produrre un fondo 1/f senza sincronia: la prova naturale è partire da questo punto
  (guadagno 6, α 0,5, inibizione 0,5) e dare a ogni neurone un α diverso.
- La v4 premia un ritmo senza fondo con 0,3–0,5: è corretto per come è calibrata (un
  ritmo con inviluppo variabile è "mezzo EEG"), ma va ricordato quando si legge un
  punteggio intermedio.

## File

- `ga6.py`: il GA; `grafici_ga6.py`: statistiche e grafici (`ga6_eeg_memoria.png`,
  `ga6_tracce.png`).
- `ga6/semi.jsonl` (un run per riga, con versione e hardware), `ga6/individui.jsonl`,
  `ga6/migliori.json`, `ga6/meta.json`, `ga6/tracce.npz` (attività globale di ogni run);
  `ga6.log`.
- `mappa.py`: la mappa sistematica; `grafici_mappa.py`: statistiche e grafici
  (`mappa_griglie.png`, `mappa_eeg_memoria.png`, `mappa_tracce.png`).
- `mappa/mappa.jsonl` (un run per riga), `mappa/tracce.npz`; `mappa.log`. Per un errore
  dello script di avvio la mappa è girata in due copie in parallelo per 6 ore (stessi
  risultati, run deterministici): le righe doppie sono state tolte, e il tempo per run
  nel log è circa il doppio del normale.
