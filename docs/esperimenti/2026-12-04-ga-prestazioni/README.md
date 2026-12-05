# Esperimento 18, GA sulle prestazioni (giro 7), 4 dicembre 2026

Versione: `63ce280` (branch `claude/ga-prestazioni`), backend Numba, EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba,
15 generazioni, 882 run in 255 minuti. Versione e hardware sono in ogni riga di
`ga7/run.jsonl`.

## Perché

Era il passo concordato dopo la prova 14: premiare le reti che **eseguono meglio i
compiti** e poi guardare il loro EEG sotto carico. Le prove 16–17 hanno fissato
l'ambiente: un talamo esterno lento e debole sul 50% dei neuroni (il miglior compromesso
tra EEG e memoria). Domande: il GA trova reti migliori della rete di riferimento? Le reti
più brave hanno anche un EEG migliore, o peggiore?

## Impostazione (`ga7.py`)

- Ambiente: ingresso del compito u bianco nel 20% dei neuroni (ampiezza 0,3 · guadagno) e
  talamo k 0,05 · guadagno · s(t), con s un rumore di Ornstein-Uhlenbeck (τ 20), sul 50%
  dei neuroni. Rete 16³, 10.000 cicli. Misure come nella prova 17.
- Geni: guadagno [2, 12], inibizione [0,4, 0,85], α_max [0,1, 1] (log), rapporto
  α_min/α_max [0,01, 1] (log; sopra 0,9 la rete è omogenea).
- Fitness: media − deviazione standard della prestazione composta su 3 semi. **L'EEG non
  entra nella fitness.**
- Popolazione 24, 4 élite, torneo a 3, incrocio e mutazione. La generazione 0 contiene le 3
  reti di riferimento della prova 17 (g 4 inh 0,65 α 1; g 8 α 0,1–1; g 6 α 0,03–1) più
  21 reti casuali.

## Risultati

![sintesi](ga7_sintesi.png)

Tabelle complete in [`risultati.txt`](risultati.txt).

**Il GA converge sulla rete di riferimento, leggermente ritoccata.** Per 6 generazioni
nessuna rete batte g 4 inh 0,65 α 1 (fitness 0,775); poi arrivano le sue vicine. La
migliore finale è **g 3,88 inh 0,62 α 1**: fitness 0,840, prestazione 0,84–0,85 sui 3
semi, MC 27,3, λ sotto carico ≈ 0. Le prime 12 hanno tutte guadagno 3,6–4,0, inibizione
0,61–0,64 e α omogeneo 1.

| individuo | fitness | prestazione | MC | EEG medio (minimo sui semi) | β |
|---|---|---|---|---|---|
| g 3,88 inh 0,62 α 1 (migliore) | 0,840 | 0,85 | 27,3 | 0,65 (0,62) | +0,57 |
| g 3,96 inh 0,63 α 1 | 0,836 | 0,84 | 26,7 | 0,83 (0,76) | +0,80 |
| g 3,88 inh 0,63 α 1 | 0,829 | 0,84 | 26,5 | 0,85 (0,80) | +0,84 |
| g 3,63 inh 0,61 α 1 | 0,828 | 0,84 | 26,6 | 0,55 (0,04) | +0,94 |
| g 4,00 inh 0,65 α 1 (riferimento) | 0,775 | 0,81 | 24,1 | 0,82 (0,73) | — |
| g 3,82 inh 0,62 α 0,87–1 (migliore eterogenea) | 0,795 | 0,82 | 25,7 | 0,90 (0,86) | — |

- **L'α eterogeneo sparisce**: nella generazione 0 era in 22 reti su 24, alla fine in 6–8,
  e solo in forma lieve (α_min ≥ 0,74). Per la sola prestazione l'α omogeneo vince.
  Spearman tra prestazione e log(α_min/α_max): +0,48.
- **La prestazione la predice ancora |λ| sotto carico** (Spearman −0,66), come nella prova
  14; il guadagno alto penalizza (−0,43).
- **EEG e prestazione**:
  - su tutti i run la correlazione è positiva (+0,33): le reti peggiori sono caotiche o
    congelate, con EEG 0 (colonna a sinistra del grafico centrale);
  - **tra le reti buone (prestazione ≥ 0,75, 207 run) è negativa (−0,29)**: a parità di
    zona, la rete che rende un po' di più ha un EEG un po' più basso (β più piatto; Spearman
    prestazione – β su tutti i run −0,48);
  - comunque 163 di quei 207 run hanno EEG ≥ 0,7: con questo talamo **la maggior parte
    delle reti brave ha anche un EEG alto**, ma il GA non lo cerca e nella zona migliore
    l'EEG varia molto tra vicini (0,55–0,85 con guadagno che cambia di 0,3).
- Le tracce dei migliori (sotto) sono pulite: nessuna rampa o deriva. Lo spettro è il
  fondo del talamo più uno o due picchi stretti di risonanza della rete (0,13 e 0,22
  cicli⁻¹). La "copia del talamo" non è calcolata qui; con lo stesso talamo, nella prova 17
  era 0,73.

![tracce](ga7_tracce.png)

## Conclusioni

1. Nello spazio guadagno × inibizione × α, con questo ambiente, **il massimo delle
   prestazioni è una zona stretta intorno a g 3,9, inh 0,62, α 1**: prestazione 0,85,
   MC 27, quasi esattamente al bordo del caos (λ ≈ 0).
2. L'α eterogeneo, utile per la forma dello spettro (prova 15), non aiuta i compiti.
3. Con il talamo sul 50% dei neuroni la maggior parte delle reti brave ha EEG ≥ 0,7, ma
   tra le reti buone c'è un leggero conflitto tra prestazione ed EEG (−0,29). L'EEG
   resta in buona parte un effetto dell'ambiente (il talamo), non della rete.

## Riproduzione

```
python ga7.py ga7 4 15        # ~4 ore e 15 minuti sul Pi 4 (riprende da solo)
python grafici.py > risultati.txt
```

Le tracce del talamo non sono salvate (si ricostruiscono dal seme). Alla fine il log
mostra errori `FileNotFoundError` del `resource_tracker` di multiprocessing: vengono dalla
pulizia dei semafori alla chiusura e non toccano i risultati (882 run salvati).
