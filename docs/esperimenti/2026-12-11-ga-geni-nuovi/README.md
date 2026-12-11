# Esperimento 49, "GA sui geni nuovi", 11 dicembre 2026 (pronto, da lanciare su Kaggle)

Versione: branch `claude/ga-geni-nuovi`; il commit esatto è scritto in ogni riga di
`ga11/run.jsonl`, insieme all'hardware. Backend **JAX** su Kaggle (2 × T4), un processo per GPU,
`BatchSimulation` B 1 chunk 64. Notebook: [`kaggle_ga11.ipynb`](kaggle_ga11.ipynb).

Il notebook fa anche la **conferma della prova 37** (le prime quattro reti del GA 37 e la baseline
5 sui semi 2–5, `conferma10.py`), che era rimasta da fare.

## Perché

Le prove 39–43 hanno provato le aggiunte del modello completo (M2–M5) sulla baseline 6, una alla
volta e in coppia, con i valori tipici della letteratura. Nessuna batte la baseline 6, ma quasi
tutte cambiano qualcosa di preciso:

| aggiunta | cosa fa (prove 39–43) |
|---|---|
| NMDA (ρ 0,2, α_s 0,05) | memoria breve più lunga (MC300 69,6), memoria di lavoro più bassa |
| NMDA ρ 0,1 | 0,744: meglio di ρ 0,2 |
| normalizzazione | memoria lunga al massimo (L 0,62, memoria di lavoro 0,99), MC300 più basso |
| lontane per neurone λ 2 | 0,773 contro 0,766: un piccolo guadagno |
| STP che facilita, guadagno ricorrente × k 0,69 | MC300 76,9 (con k 0,72 si arriva al record 81,7), memoria di lavoro bassa |
| STP che deprime | dannosa per ogni k provato |

Insieme, con i valori fissi, si danneggiano: normalizzazione e NMDA fanno crollare la memoria di
lavoro (prova 42). I valori della letteratura sono un punto solo in uno spazio grande. Un GA può
trovare intensità intermedie (per esempio un NMDA debole che allunga la memoria breve senza
togliere quella di lavoro) e combinazioni che a mano non sono state provate.

## Come funziona

`ga11.py` tiene **fissi i geni della baseline 6** (le due popolazioni, la quota, i ritardi) e fa
evolvere 10 geni nuovi:

| gene | intervallo | cosa fa |
|---|---|---|
| k | 0,5–1,5 (log) | moltiplica il guadagno solo ricorrente; la corrente d'ingresso dei compiti resta quella della baseline 6 (come nella prova 41). Serve alla STP, che cambia il guadagno effettivo delle sinapsi; senza STP è una correzione fine del guadagno |
| nmda | 0–0,3 | frazione ρ della corrente NMDA; sotto 0,02 NMDA è spenta |
| nmda_a | 0,01–0,3 (log) | α_s, la velocità della componente lenta NMDA |
| norm | 0–1 | normalizzazione dei pesi accesa sopra 0,5 |
| lont | 0–1 | connessioni lontane per neurone sopra 0,5 (sennò condivise, come la baseline 6) |
| lont_l | 0–4 | λ della distanza delle lontane (0 uniforme) |
| stp | 0–1 | plasticità a breve termine accesa sopra 0,5 |
| U | 0,05–0,6 (log) | probabilità di rilascio di base |
| τ_f | 10–300 (log) | tempo di facilitazione, in cicli |
| τ_d | 5–100 (log) | tempo di recupero dalla depressione, in cicli |

**Perché gli interruttori sono geni continui con una soglia.** Così incrocio e mutazione li
trattano come gli altri geni. Quando un'aggiunta è spenta, i suoi parametri restano nel genoma
(latenti): se una mutazione la riaccende, ritrova i valori che aveva, come i geni silenziati.

**Fitness** come la prova 37: media − deviazione standard sui semi 0 e 1 di (S v2 + L)/2, con il
ritmo v2, a 32³. Ogni rete fa anche il compito **"riposo"** della prova 38: nessun ingresso, 5.000
cicli scartati e 15.000 misurati (m, congelamento, EEG). È solo una misura e non entra nella
fitness: le capacità sono l'obiettivo principale, l'EEG il secondario. Se una rete diventa
spontaneamente attiva senza perdere capacità, lo si vede lì.

**GA**: popolazione 14, 4 élite, torneo 3, incrocio e mutazione della prova 29, fino a 15
generazioni (il notebook si ferma da solo dopo 9 ore e mezza). La generazione 0 contiene la
baseline 6, le cinque varianti più utili delle prove 39–43 (lontane λ 2; NMDA ρ 0,1;
normalizzazione; STP che facilita con k 0,69; lontane λ 2 + NMDA ρ 0,1) e 8 reti casuali.
Alla fine `ga11.py --conferma` rifà le prime quattro reti e la baseline 6 sui semi 2–5.

**Controlli prima del lancio** (Pi 4, 16³, compiti accorciati): una rete con tutte le aggiunte
accese dà gli stessi numeri con Numba e con JAX su CPU fino alla sesta cifra (S2 0,868885, MC300
54,614, m a riposo 0,97557). Un GA in miniatura (2 reti, 1 seme, 2 generazioni) e la conferma
girano fino in fondo.

## Risultati

Da fare: il notebook va lanciato su Kaggle.

## Rigenerare

```
# Kaggle, 2 × T4: kaggle_ga11.ipynb (celle 1–3 a mano, poi Save & Run All)
OMP_NUM_THREADS=2 GA10_BACKEND=jax GA10_LATO=32 python ga11.py ga11 2 15
OMP_NUM_THREADS=2 GA10_BACKEND=jax GA10_LATO=32 python ga11.py ga11 --conferma 2
```
