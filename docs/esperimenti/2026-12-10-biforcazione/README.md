# Esperimento 43, "biforcazione" (STP che facilita, k fra 0,69 e 0,78), 10 dicembre 2026

Versione: `77af670` (branch `claude/modello-m2`, PR #51). Il codice del modello è quello delle prove
39–42; cambia solo lo script. Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 40 run a 16³ in 1 ora e 8 minuti. Versione e hardware sono in ogni riga di
`bif16/run.jsonl`.

## Perché

Nella prova 41 la rete con la STP che facilita, e con il guadagno ricorrente compensato di un
fattore k, cambia regime fra k 0,66 e k 0,80. Con k 0,66 a riposo è ferma e ha la memoria breve più
alta vista finora (MC300 74,5). Con k 0,80 oscilla da sola, senza rumore, ma ignora l'ingresso. Due
domande:
1. dove cade esattamente il passaggio?
2. appena sopra c'è una zona con un ritmo proprio debole e la memoria ancora intatta? Sarebbe
   quello che cerchiamo: una rete che genera attività da sola e intanto calcola.

Non c'è un meccanismo nuovo: è la compensazione della prova 41 (`stp.py`, guadagno ricorrente × k,
ingresso dei compiti ÷ k; spiegazione completa nel [README della 41](../2026-12-10-stp-compensata/README.md)),
con quattro valori di k in più: 0,69, 0,72, 0,75 e 0,78.

## Impostazione

- **Rete**: baseline 6 (`cb5bc76a56`), 16³, semi 0–1, STP che facilita (U 0,1, τ_f 150, τ_d 20).
- **Compiti**: batteria v2 più 15.000 cicli di riposo, come le prove 39–42.
- Nel grafico e nella tabella per k ci sono anche i k 0,55, 0,66 e 0,80 della prova 41.

## Risultati

![sintesi](biforcazione_sintesi.png)

Tabelle complete e riga spettrale di ogni traccia in [`risultati.txt`](risultati.txt).

| k | (S v2 + L)/2 | S v2 | L | MC300 | accumulo | mem. lavoro | a riposo |
|---|---|---|---|---|---|---|---|
| 0,55 (41) | 0,659 | 0,93 | 0,39 | 55,5 | 0,73 | 0,42 | ferma |
| 0,66 (41) | 0,617 | 0,94 | 0,29 | 74,5 | 0,66 | 0,20 | ferma |
| **0,69** | 0,583 | 0,92 | 0,25 | **81,7** | 0,61 | 0,14 | ferma |
| 0,72 | 0,484 | 0,83 | 0,14 | 78,9 | 0,37 | 0,04 | seme 0 oscilla (periodo 4,5), seme 1 ferma |
| 0,75 | 0,409 | 0,73 | 0,09 | 76,8 | 0,25 | 0,01 | oscilla (periodo 2,6 e 5) |
| 0,78 | 0,341 | 0,64 | 0,04 | 68,7 | 0,12 | 0,01 | oscilla (periodo 2,6 e 10,1), EEG 0,09 |
| 0,80 (41) | 0,298 | 0,57 | 0,02 | 59,9 | 0,06 | 0,01 | oscilla (periodo 6,3 e 10,1), EEG 0,19 |

(baseline 6: 0,766, MC300 61,1, memoria di lavoro 0,92)

**1. La biforcazione cade fra k 0,69 e 0,75, e il punto esatto dipende dal seme.** A k 0,72 il
seme 0 a riposo oscilla già (ampiezza 5·10⁻⁴), il seme 1 è ancora fermo. Oltre la soglia
l'ampiezza cresce di colpo, poi lentamente (pannello a destra). È il segno di un ciclo che nasce
con ampiezza finita, non da zero.

**2. La memoria breve ha il massimo proprio prima della biforcazione: MC300 81,7 a k 0,69**, contro
61,1 della baseline 6 e 74,5 della prova 41. È il nuovo record. È il risultato classico del
"bordo del caos": una rete ricorda di più quando è appena sotto l'instabilità, perché le
perturbazioni si spengono lentamente (Bertschinger e Natschläger 2004; Legenstein e Maass 2007;
model.md §11). Oltre la biforcazione MC300 scende di nuovo, perché l'oscillazione propria copre
l'eco dell'ingresso.

**3. Non c'è una finestra con ritmo debole e memoria intatta.** La memoria di lavoro scende già
prima della biforcazione (0,42 → 0,14 da k 0,55 a 0,69) e dopo è praticamente zero (≤ 0,06), anche
dove l'oscillazione è ancora piccolissima (k 0,72, seme 0: dev. std 5·10⁻⁴ su un'attività di 0,27).
Il punteggio totale scende in modo monotono con k. La risposta alla domanda 2 è no, almeno con
questa STP e questi tempi.

**4. Anche quando la rete a riposo è ferma, l'ingresso può accendere l'oscillazione.** A k 0,72 il
seme 1 a riposo è fermo, ma nelle tracce dei compiti c'è una riga netta con periodo 5 cicli (fino
a 0,62 della potenza nel ritmo). Il punto fisso e il ciclo convivono (**bistabilità**): lo stimolo
porta la rete sul ciclo e il riposo, che parte da condizioni diverse, resta sul punto fisso. Questo
spiega perché la memoria di lavoro crolla già lì.

**5. Il periodo cambia con k e con il seme** (2,5; 4,5; 5; 6,4; 10,1 cicli), con salti netti più
che con una variazione continua. Il seme 1 passa da 5 a 10,1 cicli fra k 0,75 e 0,78: potrebbe
essere un raddoppio di periodo, ma due punti non bastano a dirlo.

**6. Tracce.** Sotto la biforcazione le tracce di riposo hanno solo la solita deriva (frequenza
1/15.000, ampiezza ~10⁻⁷). Sopra, le righe vere sono quelle descritte ai punti 1, 4 e 5.

## Conclusione

- La facilitazione regolata da k è una **manopola che sposta la rete verso il bordo
  dell'instabilità**. Appena sotto dà il record di memoria breve (MC300 81,7), appena sopra
  un'oscillazione propria senza rumore. Ma in tutto l'intervallo scambia memoria di lavoro con
  memoria breve, e la batteria (S v2 + L)/2 non supera mai la baseline 6.
- L'oscillazione propria che nasce qui è **forte e indifferente all'ingresso**. Non è il ritmo di
  fondo debole che serve per l'EEG. Per averlo servirà probabilmente un meccanismo che la tenga
  piccola, cioè una retroazione negativa lenta, oppure la STP solo su una parte delle sinapsi (per
  esempio solo verso gli inibitori, come nella corteccia).
- Per il GA: k e U della STP sono geni utili se l'obiettivo pesa la memoria breve. Il punteggio
  attuale invece pesa allo stesso modo S e L, quindi il GA probabilmente spegnerebbe la STP.

## Conferma sui semi 2–5 (prova 43b)

Versione `55e0a7e` (cambia solo lo script `conferma.py`), stesso hardware; 32 run, baseline 6 e
k 0,69 sui semi 2–5 con la batteria v2 (senza riposo). La sessione si è interrotta a 29 run su 32;
lo script riprende da solo e gli ultimi 3 sono stati completati la mattina dopo.

| variante | (S v2 + L)/2 | semi 2 / 3 / 4 / 5 | S v2 | L | MC300 | accumulo | mem. lavoro |
|---|---|---|---|---|---|---|---|
| baseline 6 | **0,766** | 0,767 / 0,755 / 0,771 / 0,773 | 0,92 | 0,61 | 62,3 | 0,92 | 0,90 |
| facilita ×0,69 | 0,586 | 0,536 / 0,647 / 0,594 / 0,566 | 0,88 | 0,29 | **76,9** | 0,75 | 0,11 |

- **La baseline 6 è confermata**: 0,766 sui semi nuovi come sui semi 0–1.
- **Il vantaggio di memoria breve della facilitazione regge, ma è più piccolo**: MC300 82,1 / 77,0 /
  74,3 / 74,0 (media 76,9 contro 62,3). L'81,7 dei semi 0–1 era il lato alto.
- **Il costo in memoria di lavoro è confermato** (0,11 contro 0,90), e il totale resta molto sotto.
- Nei semi 2 e 4 le tracce dei compiti hanno già una riga netta (periodo 2,5 e 4 cicli, fino a 0,36
  della potenza). A k 0,69 alcune reti sono già nella zona bistabile: lo stimolo accende il ciclo.
  La posizione della biforcazione varia da rete a rete. Per usare la facilitazione bisognerebbe
  regolare k per ogni rete, per esempio con un'omeostasi lenta del guadagno.

## Rigenerare

```
# Pi 4, ~1 ora e 10 minuti
PYTHONPATH=../../.. GA10_LATO=16 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python biforcazione.py bif16 3
PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
# conferma (43b), ~1 ora
PYTHONPATH=../../.. GA10_LATO=16 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python conferma.py conferma16 3
```
