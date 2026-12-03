# Compiti non lineari: il massimo si sposta verso il caos? 3 dicembre 2026

Versione: `648ebf1` (branch `claude/notte`), backend Numba, metriche in
`autcell/analysis/tasks.py`.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba.
Versione e hardware sono salvati anche in ogni riga di `risultati.jsonl`.

## Perché

L'[esperimento sulla memoria](../2026-12-03-memoria/README.md) ha trovato che la memoria
**lineare** è massima nelle reti ordinate ma vive (λ ≈ −0,01) e cala con il caos. Nel
reservoir computing si osserva spesso che i compiti **non lineari** spostano il massimo
più vicino al bordo del caos, o oltre, perché richiedono di mescolare ingressi diversi.
Se fosse così, le reti debolmente caotiche "da EEG" avrebbero un vantaggio che la memory
capacity non vede.

## Impostazione

Stesse 12 reti, stessi 3 semi, stesse 2 ampiezze d'ingresso (c = 0,3 e 1 × guadagno) e
stesso schema dell'esperimento sulla memoria (corrente esterna su un 20% dei neuroni,
1.500 cicli senza ingresso, 6.000 con l'ingresso di cui 500 scartati, readout ridge da
1.000 neuroni, test sull'ultimo 30%). λ è quello misurato nell'esperimento sulla
memoria: il modello è lo stesso (tra `920830f` e `648ebf1` cambia solo l'analisi) e la
MC ricalcolata qui coincide esattamente con quella di allora.

Due simulazioni per rete:
- **ingresso uniforme** u ∈ [−1, 1]:
  - MC, la memoria lineare (ritardi 1–50);
  - **QC**, capacità quadratica: Σ r² per P₂(u(t − k)) = (3u² − 1)/2, ritardi 0–20
    (polinomio di Legendre, ortogonale agli ingressi lineari);
  - **XC**, capacità incrociata: Σ r² per u(t − k)·u(t − k − 1), ritardi 0–20;
  - **NARMA-10** guidato da s = (u + 1)/4, errore NRMSE (0 perfetto, 1 come la media);
- **ingresso binario** u ∈ {−1, +1}: **XOR ritardato** b(t − k) XOR b(t − k − 1), Σ r²
  sui ritardi 0–10. L'accuratezza con soglia è salvata ma non usata: arriva a 0,75 anche
  senza alcuna non linearità (una soglia lineare classifica bene 3 casi XOR su 4).

Le metriche sono verificate su segnali sintetici in `tests/test_tasks.py` (stati che
contengono solo ingressi ritardati: QC, XC e XOR ≈ 0; stati con i prodotti: QC e XC
pari al numero di ritardi, XOR perfetto).

Script: `nonlineare.py` (riusa reti e configurazioni di `../2026-12-03-memoria/memoria.py`),
`grafici.py`; dati `risultati.jsonl`; `log.txt`. 72 run, ~25 minuti.

## Risultati

![compiti non lineari](nonlineare.png)

Media ± deviazione standard su 3 semi, c = 0,3 (c = 1 nella tabella completa sotto):

| rete | λ | MC | QC | XC | XOR | NARMA-10 (NRMSE) |
|---|---|---|---|---|---|---|
| B, guadagno 3,6 (baseline) | −0,013 | 11,2 | 7,3 | 7,1 | 7,8 | 0,66 |
| A, guadagno 3 | −0,013 | 20,2 | 11,2 | 10,2 | 9,9 | 0,33 |
| **A, guadagno 4** | −0,012 | **25,5** | **12,5** | **11,6** | **10,3** | **0,25** |
| A, guadagno 6, α 0,2 (congelata) | −0,012 | 8,3 | 1,9 | 1,8 | 3,5 | 0,76 |
| A, guadagno 6 (baseline) | +0,060 | 13,7 | 5,4 | 4,6 | 6,0 | 0,54 |
| A, guadagno 12, α 0,5 | +0,111 | 8,0 | 4,4 | 4,0 | 4,8 | 0,60 |
| **A, guadagno 18, α 0,35 (ricetta EEG)** | +0,143 | 5,1 | 2,7 | 2,3 | 3,1 | 0,77 |
| A, guadagno 30, α 0,3 | +0,153 | 3,2 | 1,9 | 1,4 | 2,1 | 0,82 |
| A, guadagno 8 | +0,185 | 8,1 | 3,4 | 2,6 | 3,9 | 0,84 |
| A, guadagno 24, α 0,5 | +0,219 | 6,6 | 4,6 | 4,4 | 5,2 | 0,64 |
| B, guadagno 14,3, α 0,5 (caotica) | +0,349 | 1,8 | 0,1 | 0,1 | 0,5 | 1,01 |
| A, guadagno 12 | +0,366 | 4,8 | 1,9 | 1,1 | 2,5 | 0,98 |

1. **Il massimo non si sposta.** Anche nei compiti non lineari vincono le reti A
   ordinate ma vive (guadagno 3–4, λ ≈ −0,01): capacità quadratica e incrociata 10–12,
   XOR ritardato ~10 (ricordano lo XOR di due ingressi fino a ~8 cicli prima, r² ≈ 0,9),
   NARMA-10 con errore 0,25–0,33, un valore buono per un reservoir di questa taglia.
   Tutte le capacità calano con il caos con lo stesso andamento della memoria lineare.
2. **La ricetta EEG è tra le peggiori**: QC 2–3, XOR 3, NARMA 0,77–0,79. Con il caos
   forte (λ 0,35) la rete non fa meglio della media (NARMA ≈ 1).
3. Le reti ordinate sono anche le più **non lineari**: il rapporto QC/MC è circa 0,5
   per le A con guadagno 3–4 e 0,6–0,7 per la B, mentre la rete "congelata" (α 0,2), che
   risponde all'ingresso in modo quasi lineare, ha QC/MC ≈ 0,25. Non serve il caos per
   avere non linearità: basta la sigmoide lavorata nella sua parte curva.
4. Con la membrana (rosso nel grafico), a parità di λ, le capacità sono simili o un po'
   più basse che senza.
5. Un ingresso più forte (c = 1) aiuta le reti caotiche (le "trascina" e ne riduce il
   caos: A guadagno 12 passa da MC 4,8 a 7,4, NARMA da 0,98 a 0,85) e penalizza un po'
   quelle ordinate.

## Interpretazione e cautele

- La "information processing capacity" della rete (lineare + non lineare) è massima
  appena dal lato ordinato del bordo del caos, come la memoria lineare: è il risultato
  di Dambre et al. (2012) per reti a tempo discreto con ingresso indipendente. Non si
  vede un secondo massimo nel caos debole.
- La tensione tra **spettro da EEG** (che richiede caos debole e guadagno alto) e
  **capacità di calcolo** resta, e ora vale anche per i compiti non lineari. Il giro
  evolutivo 6 (`2026-12-03-eeg-memoria`, lanciato subito dopo) cerca se esistono reti
  con entrambe le proprietà.
- λ è misurato senza ingresso; con l'ingresso le reti caotiche lo sono meno.
- 16³, 3 semi, un solo tipo di ingresso (indipendente da ciclo a ciclo) e di readout
  (lineare da 1.000 neuroni). Compiti con segnali lenti o strutturati (come quelli
  reali) potrebbero premiare dinamiche più lente.

## Tabella completa

| rete | λ | c | MC | QC | XC | XOR | NARMA-10 |
|---|---|---|---|---|---|---|---|
| B_g3.6 (baseline) | -0.013 | 0.3 | 11.2 ± 0.1 | 7.3 ± 0.1 | 7.1 ± 0.1 | 7.8 ± 0.1 | 0.66 ± 0.00 |
| B_g3.6 (baseline) | -0.013 | 1.0 | 10.1 ± 0.1 | 7.8 ± 0.0 | 7.6 ± 0.1 | 8.0 ± 0.1 | 0.71 ± 0.00 |
| A_g3 | -0.013 | 0.3 | 20.2 ± 1.4 | 11.2 ± 0.3 | 10.2 ± 0.4 | 9.9 ± 0.3 | 0.33 ± 0.03 |
| A_g3 | -0.013 | 1.0 | 17.6 ± 1.0 | 12.1 ± 0.4 | 10.9 ± 0.4 | 10.1 ± 0.2 | 0.29 ± 0.03 |
| A_g4 | -0.012 | 0.3 | 25.5 ± 1.1 | 12.5 ± 0.8 | 11.6 ± 0.9 | 10.3 ± 0.2 | 0.25 ± 0.03 |
| A_g4 | -0.012 | 1.0 | 20.8 ± 1.2 | 12.4 ± 0.5 | 11.4 ± 0.2 | 9.9 ± 0.2 | 0.25 ± 0.01 |
| A_g6_a0.2 (congelata) | -0.012 | 0.3 | 8.3 ± 0.6 | 1.9 ± 0.4 | 1.8 ± 0.6 | 3.5 ± 0.3 | 0.76 ± 0.21 |
| A_g6_a0.2 (congelata) | -0.012 | 1.0 | 7.3 ± 0.6 | 2.6 ± 0.4 | 2.3 ± 0.3 | 3.1 ± 0.2 | 0.65 ± 0.02 |
| A_g6 (baseline) | +0.060 | 0.3 | 13.7 ± 2.6 | 5.4 ± 1.9 | 4.6 ± 1.9 | 6.0 ± 1.6 | 0.54 ± 0.12 |
| A_g6 (baseline) | +0.060 | 1.0 | 14.3 ± 0.2 | 7.2 ± 1.1 | 6.2 ± 0.9 | 7.4 ± 0.5 | 0.49 ± 0.02 |
| A_g12_a0.5 | +0.111 | 0.3 | 8.0 ± 1.2 | 4.4 ± 1.3 | 4.0 ± 1.3 | 4.8 ± 1.0 | 0.60 ± 0.04 |
| A_g12_a0.5 | +0.111 | 1.0 | 6.5 ± 0.6 | 4.7 ± 0.8 | 4.3 ± 0.8 | 5.3 ± 0.5 | 0.64 ± 0.02 |
| A_g18_a0.35 (ricetta EEG) | +0.143 | 0.3 | 5.1 ± 1.3 | 2.7 ± 0.9 | 2.3 ± 0.7 | 3.1 ± 1.0 | 0.77 ± 0.14 |
| A_g18_a0.35 (ricetta EEG) | +0.143 | 1.0 | 3.4 ± 0.6 | 2.7 ± 0.4 | 2.1 ± 0.5 | 3.5 ± 0.3 | 0.79 ± 0.05 |
| A_g30_a0.3 | +0.153 | 0.3 | 3.2 ± 0.5 | 1.9 ± 0.3 | 1.4 ± 0.2 | 2.1 ± 0.5 | 0.82 ± 0.06 |
| A_g30_a0.3 | +0.153 | 1.0 | 2.2 ± 0.1 | 1.8 ± 0.1 | 1.2 ± 0.1 | 2.9 ± 0.2 | 0.92 ± 0.01 |
| A_g8 | +0.185 | 0.3 | 8.1 ± 2.4 | 3.4 ± 1.7 | 2.6 ± 1.7 | 3.9 ± 1.4 | 0.84 ± 0.22 |
| A_g8 | +0.185 | 1.0 | 9.9 ± 0.3 | 5.1 ± 0.5 | 4.2 ± 0.5 | 5.8 ± 0.6 | 0.73 ± 0.04 |
| A_g24_a0.5 | +0.219 | 0.3 | 6.6 ± 0.2 | 4.6 ± 0.5 | 4.4 ± 0.5 | 5.2 ± 0.3 | 0.64 ± 0.02 |
| A_g24_a0.5 | +0.219 | 1.0 | 4.4 ± 0.7 | 3.7 ± 0.6 | 3.2 ± 0.6 | 5.1 ± 0.4 | 0.78 ± 0.10 |
| B_g14_a0.5 (caotica) | +0.349 | 0.3 | 1.8 ± 0.2 | 0.1 ± 0.1 | 0.1 ± 0.0 | 0.5 ± 0.2 | 1.01 ± 0.04 |
| B_g14_a0.5 (caotica) | +0.349 | 1.0 | 3.4 ± 0.3 | 1.1 ± 0.2 | 0.7 ± 0.2 | 1.8 ± 0.2 | 0.90 ± 0.02 |
| A_g12 | +0.366 | 0.3 | 4.8 ± 1.0 | 1.9 ± 0.9 | 1.1 ± 0.8 | 2.5 ± 1.1 | 0.98 ± 0.05 |
| A_g12 | +0.366 | 1.0 | 7.4 ± 0.4 | 3.9 ± 0.6 | 2.8 ± 0.6 | 4.3 ± 0.5 | 0.85 ± 0.02 |
