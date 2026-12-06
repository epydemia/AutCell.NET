# Esperimento 22, "soglia": la soglia adattiva è la causa della memoria lunga? (5–6 dicembre 2026)

Versione: `991879d` (branch `claude/soglia`), con i due parametri nuovi della soglia;
controllo Hebb con la stessa versione. Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. Prova: 3 processi, 168 run in 2 ore e 1 minuto. Tracce e controllo: 2 processi
(in parallelo con l'esperimento 23), circa 1 ora. Versione e hardware sono in ogni riga di
`soglia/soglia.jsonl`.

## Perché

La prova 20 aveva mostrato che la soglia θ **contiene** la memoria lunga: un lettore sulla
sola θ ne sa quanto uno sull'attività, e con i pesi congelati la memoria resta. Non aveva
mostrato che ne sia la **causa**. La regola della soglia, `θ ← θ·(1 + y/0,9 − 1/pr)`, in
logaritmo è quasi un integratore senza perdita: se la memoria sta lì, dando alla soglia una
perdita la memoria su centinaia di cicli deve crollare.

## Impostazione

Due parametri nuovi del modello (`docs/model.md` §3.3, test in `tests/test_threshold_leak.py`),
con default che lasciano tutto identico bit per bit:
- `neuron.threshold_rate` η: `θ ← θ·(1 + η·(y/0,9 − 1/pr))`, la velocità dell'integratore;
- `neuron.threshold_leak` λ: `log θ ← log θ − λ·(log θ − log θ0)`, una perdita che fa
  dimenticare la soglia in circa 1/λ cicli.

Reti 16³ senza talamo: "prestazioni" (g 3,88, inh 0,62, α 1) e la migliore della prova 21
(g 8,17, inh 0,59, α 0,074–1). Condizioni: originale; λ = 1/2000, 1/500, 1/100, 1/20; η 0,5
e 2. Per ognuna, 4 semi e tre compiti: "base" (MC, QC, XC, NARMA-10, λ di Lyapunov sotto
carico), "memoria" (4 simboli ogni 300–700 cicli, 40.000 cicli, lettore sull'attività e
lettore sulla sola log θ degli stessi 500 neuroni senza ingresso, controllo del caso) e
"accumulo" (20.000 cicli).

## Risultati

![sintesi](soglia_sintesi.png)

Tabelle complete in [`risultati.txt`](risultati.txt). Medie su 4 semi:

| rete | condizione | MC | λ Lyapunov | memoria 400–700 (attività) | (sola θ) | accumulo W 400 |
|---|---|---|---|---|---|---|
| prestazioni | originale | 29,1 | 0,00 | 0,54 | 0,63 | 0,76 |
| | λ 1/2000 | 29,4 | 0,00 | 0,48 | 0,65 | 0,74 |
| | λ 1/500 | 29,0 | +0,01 | 0,40 | 0,74 | 0,71 |
| | λ 1/100 | 24,7 | +0,02 | **0,32** | 0,45 | 0,45 |
| | λ 1/20 | 21,8 | +0,01 | 0,47 | 0,85 | 0,58 |
| | η 0,5 | 28,9 | 0,00 | **0,61** | 0,81 | 0,69 |
| | η 2 | 22,7 | +0,09 | 0,27 | 0,32 | 0,54 |
| GA8 migliore | originale | 20,5 | +0,03 | 0,67 | 0,32 | 0,81 |
| | λ 1/2000 | 17,8 | +0,03 | 0,70 | 0,40 | 0,81 |
| | λ 1/500 | 19,9 | +0,03 | 0,63 | 0,38 | 0,80 |
| | λ 1/100 | 19,7 | +0,04 | 0,61 | 0,36 | 0,76 |
| | λ 1/20 | 17,4 | +0,12 | **0,89** | 0,93 | 0,76 |
| | η 0,5 | 16,2 | +0,02 | 0,54 | 0,38 | 0,81 |
| | η 2 | 9,9 | +0,45 | 0,30 | 0,26 | 0,55 |

Il controllo del caso è pulito in tutte le condizioni (0,22–0,28, atteso 0,25); nessun
neurone congelato.

**1. La previsione non regge così com'era.** Nella rete delle prestazioni la perdita fa
calare la memoria lunga fino a λ 1/100 (0,54 → 0,32, quasi il caso), come previsto. Ma con
λ 1/20, una soglia che dimentica in 20 cicli, la memoria **torna** (0,47), e nella rete del
GA addirittura **sale** (0,67 → 0,89, tutti e 4 i semi tra 0,81 e 0,99). Una soglia che
dimentica in 20 cicli non può tenere un simbolo per 700: deve esserci un altro magazzino.

**2. Le tracce** (seme 0, sotto) lo confermano: il profilo della soglia dei 500 neuroni
somiglia a quello del simbolo giusto per tutto l'intervallo, senza decadere, anche con
λ 1/20. È una memoria **persistente** fino al simbolo successivo, non una traccia che
svanisce. Dalla singola attività di un ciclo la separazione è minuscola (l'attività è
rumorosa); la soglia, che ne è una media mobile, la rende leggibile.

![tracce](soglia_tracce.png)

**3. Il controllo decisivo: spegnere anche Hebb** (`controllo_hebb.py`; semi 0 e 1; pesi
fermi dall'inizio oppure dopo 5.000 cicli di riscaldamento; verificato che i pesi non
cambino: variazione massima 0). Memoria di lavoro a 400–700 cicli dall'attività, seme 0 / 1:

| rete | soglia | Hebb acceso | pesi fermi da 0 | pesi fermi dopo 5.000 |
|---|---|---|---|---|
| prestazioni | originale | 0,45 / 0,71 | 0,59 / 0,50 | 0,45 / 0,55 |
| prestazioni | λ 1/20 | 0,34 / 0,67 | **0,26 / 0,20** | **0,26 / 0,25** |
| GA8 migliore | originale | 0,86 / 0,75 | 0,82 / 0,80 | 0,83 / 0,58 |
| GA8 migliore | λ 1/20 | 0,85 / 0,99 | **0,24 / 0,20** | **0,21 / 0,27** |

**La memoria lunga ha due magazzini, e ne basta uno.**
- Con la soglia originale e i pesi fermi la memoria resta: la tiene la soglia (era il
  risultato della prova 20).
- Con la soglia che dimentica e Hebb acceso la memoria resta: la tengono i **pesi**.
- Togliendo entrambi la memoria va **esattamente al caso**, in tutte e 8 le prove.

Quindi la prova 20 aveva ragione a metà: "la memoria non sta nei pesi" era vero solo perché
c'era la soglia a tenerla. È **ridondanza**: i due meccanismi si coprono a vicenda.
Nella rete del GA, il cui α lento (0,074, ~13 cicli) è comunque troppo corto per 700 cicli,
il magazzino dei pesi funziona meglio di quello della soglia (0,89 contro 0,67).

**4. Il regime conta.** η 2 (integratore due volte più veloce) rende le reti caotiche (λ di
Lyapunov +0,45 nella rete del GA) e toglie tutto: memoria breve (MC 29 → 23 e 20 → 10) e
lunga (al caso). η 0,5 (integratore lento) invece è il miglior compromesso nella rete delle
prestazioni: MC invariata (28,9) e memoria lunga 0,54 → 0,61 (dalla sola θ 0,81). Il calo a
λ 1/100 e la risalita a λ 1/20 si spiegano probabilmente così: a 1/100 la soglia non regge
più la memoria, ma resta abbastanza lenta da "rubare" la parte dell'attività che Hebb
userebbe; a 1/20 la soglia si limita a seguire l'attività e lascia lavorare i pesi. È
un'ipotesi da verificare, non un risultato.

**5. EEG**: invariato, 0–0,24 in tutte le condizioni.

## Conclusioni

- **La causalità è confermata, ma la memoria lunga non sta solo nella soglia**: soglia
  adattiva e plasticità di Hebb sono due magazzini ridondanti. Toglierli entrambi la
  annulla; uno solo basta.
- **Correzione della scoperta 8** del diario (prova 20): la memoria lunga sta nelle
  variabili lente dei singoli neuroni **oppure** nei pesi; il controllo della prova 20
  (pesi congelati, soglia intatta) non poteva vederlo.
- **Geni nuovi per i GA**: η e λ cambiano molto le capacità. Due ricette da tenere:
  prestazioni con η 0,5 (MC 29, memoria lunga 0,61) e la rete del GA con λ 1/20 (memoria
  lunga 0,89, MC 17). Vanno provati sulla batteria completa, ritmo compreso.
- **Per bRain**: la memoria in Hebb è distribuita sulla rete (sui pesi), non neurone per
  neurone come nella soglia: è il tipo di memoria che può interagire con i ritardi e la
  coordinazione tra parti lontane.

## Riproduzione

```
python soglia.py soglia 3               # ~2 ore sul Pi 4 (riprende da sola)
python tracce.py 2                      # ~20 minuti, tracce del seme 0 in tracce/ (432 MB, non nel repo)
python controllo_hebb.py 2              # ~1 ora
python grafici.py > risultati.txt
```
