# Esperimento 39, "una aggiunta alla volta" (passi M3–M5 e M8 sulla baseline 6), 9 dicembre 2026

Versione: `969e5d3` (branch `claude/modello-m2`, PR #51), il modello completo M1–M8
([model.md](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 70 run a 16³ in 2 ore e 17 minuti. Versione e hardware sono in ogni riga di
`varianti16/run.jsonl`.

## Perché

Le aggiunte M2–M8 portano nel modello meccanismi noti in letteratura, ognuno spento per default.
Prima di farle evolvere da un GA serve un primo sguardo: che cosa fa ciascuna, **da sola e con i
valori tipici della letteratura**, alla baseline 6? In particolare:

1. la rete smette di congelarsi a riposo (prove 36 e 38)?
2. che cosa costa o regala alla batteria?

M6 (tre fattori) e M7 (Hebb temporale) richiedono compiti con premio e sequenze: sono in prove a
parte (la 40 per M6). M2 (popolazioni nel nucleo) è già la baseline 6 stessa (`configs/baseline6.toml`).

## Impostazione

- **Rete**: baseline 6 (`cb5bc76a56`), 16³, semi 0–1.
- **Varianti** (una per volta, il resto invariato):

  | variante | che cosa | valori | da dove |
  |---|---|---|---|
  | STP deprime | plasticità a breve termine, depressione (§4.4) | U 0,5, τ_f 20, τ_d 50 cicli | Tsodyks e Markram 1997 |
  | STP facilita | idem, facilitazione | U 0,1, τ_f 150, τ_d 20 | Mongillo e colleghi 2008 |
  | normalizzazione | somma delle afferenze E e I riportata al valore iniziale (§4.5) | obiettivi automatici | Turrigiano 2008 |
  | lontane per neurone | connessioni lontane scelte per ogni neurone invece che condivise (§1.1) | uniformi | — |
  | lontane per neurone λ 2 | idem, probabilità ∝ e^(−d/2) | λ 2 | — |
  | NMDA | corrente lenta che si apre con la depolarizzazione (§3.7) | ρ 0,2, α_s 0,05 | Wang 2001 |

  I tempi della letteratura sono in millisecondi; qui sono stati presi come cicli, senza
  ottimizzarli. È una scelta voluta per un primo sguardo, e il punto 1 dei risultati mostra che è
  la causa principale di quello che succede.
- **Compiti**: la batteria della prova 37 più il riposo della prova 38 (15.000 cicli senza
  ingresso dopo 5.000 di riscaldamento).

## Risultati

![sintesi](varianti_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt).

| variante | (S v2 + L)/2 | semi | S v2 | L | MC300 | accumulo | mem. lavoro | riposo: Δ | m |
|---|---|---|---|---|---|---|---|---|---|
| **baseline 6** | **0,766** | 0,761 / 0,771 | 0,94 | 0,59 | 61,1 | 0,83 | 0,92 | 3·10⁻⁹ | (1,00) |
| STP deprime | 0,185 | 0,185 / 0,185 | 0,36 | 0,01 | 21,4 | 0,00 | 0,01 | 0 | (1,00) |
| STP facilita | 0,147 | 0,151 / 0,142 | 0,29 | 0,00 | 21,0 | 0,00 | 0,00 | **0,10** | 0 |
| normalizzazione | 0,752 | 0,751 / 0,752 | 0,88 | **0,62** | 52,5 | **0,88** | **0,99** | 4·10⁻⁹ | (1,00) |
| lontane per neurone | 0,771 | 0,764 / 0,779 | 0,95 | 0,59 | 62,1 | 0,83 | 0,94 | 3·10⁻⁹ | (1,00) |
| lontane per neurone λ 2 | **0,773** | 0,770 / 0,776 | 0,95 | 0,60 | 62,3 | 0,84 | 0,96 | 3·10⁻⁹ | (1,00) |
| NMDA | 0,709 | 0,702 / 0,716 | 0,89 | 0,53 | **69,6** | 0,86 | 0,72 | 4·10⁻⁹ | (1,00) |

Δ è la variazione media per ciclo dei neuroni a riposo; m tra parentesi è l'artefatto della deriva
verso il punto fisso descritto nella prova 38. EEG 0 ovunque.

**1. Le due STP distruggono la batteria, per un motivo semplice.** I valori della letteratura sono
pensati per neuroni che sparano pochi impulsi al secondo; qui un neurone ha attività ~0,27 a ogni
ciclo. A quel ritmo le sinapsi arrivano subito a regime, e l'efficacia a regime (r/(U·y), calcolata
dalle equazioni di §4.4 con y 0,27) è:
- **0,14 con la depressione**: è come dividere il guadagno per 7. La rete resta accesa ma rigida
  (Δ 0 a riposo), MC300 61 → 21, memoria lunga zero;
- **1,5 con la facilitazione**: è come moltiplicare il guadagno per 1,5. La rete diventa caotica.

**2. La facilitazione dà la prima attività spontanea senza rumore.** A riposo i neuroni cambiano di
0,10 per ciclo (contro 10⁻⁹ della baseline), l'attività media fluttua dell'1,5% senza righe
spettrali (picco ≤ 0,05), e m = 0: lo stimatore non trova correlazione fra un ciclo e il seguente.
È un regime **asincrono e irregolare**, quello che la prova 38 non era riuscita a ottenere con il
rumore. Ma è caos: probabilmente la rete dimentica subito gli ingressi (proprietà dell'eco persa), e la batteria
crolla. Nessun EEG, perché l'attività media non oscilla.

**3. La normalizzazione scambia memoria breve con memoria lunga.** L sale a 0,62 (il massimo finora
con il ritmo v2), con memoria di lavoro 0,99 e accumulo 0,88; ma MC300 scende da 61 a 52 e il
totale resta sotto (0,752). L'attività a riposo sale da 0,28 a 0,33.

**4. Le connessioni lontane per neurone aiutano poco ma su entrambi i semi.** +0,005 e +0,007; con
λ 2 (lontane più vicine) +0,009 e +0,005. È nel rumore di due semi, ma va nella stessa direzione.

**5. NMDA allunga la memoria breve e accorcia quella di lavoro.** MC300 69,6 (+8,5, il valore più
alto della prova), ma memoria di lavoro 0,92 → 0,72 e L 0,53.

**6. Tracce.** Nessuna riga spettrale nei compiti. Le tracce di riposo con "picco" 0,3–0,7 sono
tutte alla frequenza 1/15.000 con ampiezza ~10⁻⁷: la deriva verso il punto fisso, come nella prova
38. Nessun neurone morto.

## Conclusione

Nessuna aggiunta, con i valori presi così come sono, batte la baseline 6 in modo netto. Tre però
cambiano qualcosa di preciso, ed è materiale per un GA:
- la **normalizzazione** porta la memoria lunga al massimo finora;
- **NMDA** porta la memoria breve al massimo della prova;
- la **STP che facilita** è l'unica via trovata finora per un'attività spontanea senza rumore,
  ma va compensata: a parità di efficacia (guadagno ÷ 1,5) potrebbe restare viva senza essere
  caotica. È la prossima prova da fare, insieme alla depressione compensata (guadagno ÷ 0,14).

Le connessioni lontane per neurone si possono adottare: costano poco e non peggiorano niente.

## Rigenerare

```
# Pi 4, ~2 ore e 20 minuti
PYTHONPATH=../../.. GA10_LATO=16 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python varianti.py varianti16 3
PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
```
