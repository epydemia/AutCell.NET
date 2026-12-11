# Esperimento 49, "GA sui geni nuovi", 11 dicembre 2026

Versione: `3867f23` (branch `claude/ga-geni-nuovi`). Backend **JAX**, `BatchSimulation` B 1 chunk 64.

Hardware: Kaggle, 2 × Tesla T4, JAX 0.11.1, un processo per GPU. GA: 15 generazioni, 1.530 run
a 32³ in 132 minuti; conferma: 100 run. Tutto il notebook (con la conferma della prova 37) in
8.879 s. Versione e hardware sono in ogni riga di `ga11/run.jsonl`. Notebook:
[`kaggle_ga11.ipynb`](kaggle_ga11.ipynb).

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

![sintesi](ga11_sintesi.png)

Tabelle complete, famiglie, riposo e controllo delle tracce in [`risultati.txt`](risultati.txt).
In `ga11/tracce/` ci sono solo le tracce dei riferimenti e delle reti della conferma; le altre
(42 MB) sono nell'output del notebook su Kaggle.

**Conferma sui semi 2–5** (mai visti dal GA):

| rete | (S v2 + L)/2 | seme peggiore | S v2 | L | MC300 | acc | mem. lavoro | per seme (2 / 3 / 4 / 5) |
|---|---|---|---|---|---|---|---|---|
| **k 1,03 + normalizzazione** | **0,778** | **0,773** | 0,92 | 0,64 | 60,8 | 0,95 | 0,98 | 0,779 / 0,773 / 0,778 / 0,783 |
| baseline 6 | 0,766 | 0,734 | 0,90 | 0,63 | 69,8 | 0,92 | 0,96 | 0,775 / 0,734 / 0,774 / 0,780 |

**1. Il GA tiene una sola aggiunta: la normalizzazione, con il guadagno ricorrente un po' più
alto (k 1,03).** Il vincitore compare alla generazione 1 e non viene più superato. Nel GA vale
0,770 contro 0,767 della baseline 6 (+0,003, dentro il rumore); sui semi nuovi 0,778 contro 0,766.

**2. Il guadagno sui semi nuovi è robustezza, non un picco più alto.** Sui semi 2, 4 e 5 le due
reti sono pari (+0,003–0,004). Tutta la differenza viene dal seme 3, dove la baseline 6 scende a
0,734 (era già il suo seme debole nella conferma della prova 37) e il vincitore resta a 0,773. La
normalizzazione toglie il seme cattivo: dev. std fra i semi 0,004 contro 0,018.

**3. Lo scambio è memoria breve contro stabilità.** Con la normalizzazione la MC300 scende da
~70 a ~61, mentre S v2 (0,92), accumulo (0,95 contro 0,92) e memoria di lavoro (0,98 contro
0,96) salgono un po'. È lo stesso segno della prova 39 a 16³ (normalizzazione: L sale, la memoria
breve scende); qui k 1,03 compensa quasi tutto il costo su S v2. La normalizzazione fissa anche
l'attività media del cubo a 0,333 in ogni compito (dev. std ~2·10⁻⁴).

**4. Le altre aggiunte non servono a questa fitness.**
- **STP**: le 6 reti con la STP sono tutte pessime (0,19–0,55; L 0,00–0,31). Sparisce dalla
  popolazione alla generazione 2. Conferma la prova 39: con l'attività della rete le sinapsi
  vanno a regime e cambiano il guadagno effettivo.
- **Connessioni lontane per neurone**: la migliore vale 0,764 (λ 2, come nella prova 39), mediana
  0,739; spariscono alla generazione 4.
- **NMDA**: resta solo con ρ 0,02–0,03, cioè quasi spenta, ed è neutra (0,769 contro 0,770).

**5. La popolazione è collassata.** Dalla generazione 5 tutte le 14 reti hanno k > 1 e la
normalizzazione. 45 dei 153 genomi valutati sono la stessa rete ("k 1,03, norm") con valori
diversi solo nei geni inerti (λ delle lontane con le lontane spente, τ_f con la STP spenta). Per
questo le "prime quattro" della conferma sono quattro copie della stessa rete, con numeri
identici. È la lezione 10 (confermare una rete per famiglia) che si ripresenta: `ga11.py` deve
deduplicare sul fenotipo, non sul genoma.

**6. Riposo ed EEG: niente di nuovo.** A riposo tutte le reti buone sono "congelate o quasi"
(cv dell'attività 10⁻⁷–10⁻³). La m vale ~1 quando l'attività è costante, e 0 in due semi della
baseline 6 (stima che fallisce, non un risultato): su reti ferme non significa nulla. EEG massimo
0,64 su 1.530 run, su reti scadenti; ritmo v2 > 0,1 in nessuna.

**7. Tracce.** Tutte le reti della conferma vive, al massimo l'1% dei neuroni congelati (3,8%
la baseline 6 a riposo), deriva ≤ 0,07 nei compiti. La "deriva 1,3" in `risultati.txt` è nelle
tracce di riposo, dove la dev. std è 10⁻⁷: è rumore numerico, non una deriva.

## Conclusione

- Candidata **baseline 7**: baseline 6 con la normalizzazione e k 1,03. Media 0,778 sui semi
  2–5 contro 0,766, e nessun seme cattivo; costa ~9 di MC300. Da decidere con Daniele.
- STP, lontane per neurone e NMDA non aiutano la batteria v2 sulla baseline 6. La STP con i
  valori della letteratura è dannosa in tutte le combinazioni provate.
- Prima di un altro GA: deduplicare sul fenotipo (geni inerti) e tenere più diversità
  (élite per famiglia o MAP-Elites, voce 6 della fase B2).

## Rigenerare

```
# Kaggle, 2 × T4: kaggle_ga11.ipynb (celle 1–3 a mano, poi Save & Run All)
OMP_NUM_THREADS=2 GA10_BACKEND=jax GA10_LATO=32 python ga11.py ga11 2 15
OMP_NUM_THREADS=2 GA10_BACKEND=jax GA10_LATO=32 python ga11.py ga11 --conferma 2
```
