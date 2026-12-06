# Esperimento 21, "GA sulla batteria completa" (giro 8), 5 dicembre 2026

Versione: `db21221`, poi `2b4f315` dopo la correzione del campo EEG (branch
`claude/ga-batteria`); conferma con `6f08680`. Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. GA con 3 processi, 6 generazioni in 5 ore e 5 minuti (le ultime due più lente
perché il Pi montava anche il video dello showcase). Conferma con 2 processi, 56 run in circa
2 ore. Versione e hardware sono in ogni riga di `ga8/run.jsonl` e `conferma/lunghi.jsonl`.

## Perché

Nella prova 20 la classifica delle reti si ribalta passando dai compiti brevi (memoria di
~50 cicli) a quelli di centinaia di cicli, e il GA della prova 18, che guardava solo i brevi,
aveva eliminato l'α eterogeneo, il migliore sui lunghi. Qui il GA premia insieme brevi e
lunghi; l'EEG si misura soltanto, come conseguenza (la posizione di Daniele del 5 dicembre).

## Impostazione

- GA (`ga8.py`): rete 16³, nessun talamo. Geni guadagno [2, 24], inibizione [0,4, 0,85],
  α_max [0,1, 1] (log), rapporto α_min/α_max [0,01, 1] (log). Popolazione 14: generazione 0
  con le 5 reti della prova 20 più 9 casuali, poi 4 élite e figli per torneo.
- Punteggio di un seme: (S + L) / 2.
  - S = la prestazione composta di sempre (MC, QC, XC, NARMA-10);
  - L = media di: accumulo r² su 400 cicli, memoria di lavoro a 200–700 cicli riscalata
    (caso 0,25 → 0), ritmo nel silenzio a P 60.
  - Fitness = media − deviazione standard su 2 semi. Run accorciati rispetto alla prova 20
    (accumulo 20.000, memoria 40.000, ritmo 13.200 cicli).
- Conferma (`conferma.py`): le due reti nuove misurate esattamente come le cinque della prova
  20: tutta la batteria, 4 semi, run lunghi.

**Due errori miei durante il run**, senza effetto sui risultati:
- alla fine della generazione 0 lo script si è fermato perché i metadati sovrascrivevano il
  campo "eeg" con una stringa; corretto, i valori si ricostruiscono dal campo "bianco";
- al riavvio la generazione 0 non aveva un seme fisso, quindi le 9 reti casuali sono state
  ritirate a sorte (circa 45 minuti in più; i run della prima estrazione restano nella
  cache, inutilizzati).

## Risultati

![sintesi](ga8_sintesi.png)

Tabelle in [`risultati.txt`](risultati.txt).

**Il GA** (a sinistra): la rete tipica passa da 0,41 a 0,70 in 6 generazioni, ma la migliore
resta quasi ferma (0,768 → 0,771). La rete di partenza α 0,1–1 della prova 20 è già quasi il
meglio che questi 4 geni permettono. L'unico figlio che la supera (alla generazione 4) è
g 8,17, inibizione 0,59, α 0,074–1: meno inibizione, più memoria breve (MC 22,7 contro 18,3),
poco meno sul lungo.

**Breve contro lungo** (al centro): fra le 64 reti valutate S e L sono correlati
positivamente (+0,48), perché le reti cattive sono cattive in tutto. Il conflitto della
prova 20 è solo **in cima**: non c'è una rete che stia in alto a destra. Le reti con α_min
molto piccolo (viola) hanno L buono e S basso; le omogenee (giallo) il contrario.

**La conferma** (a destra, 4 semi, run lunghi):

| rete | S | MC | L | memoria di lavoro 200–400 / 400–700 | ritmo nel silenzio P 20 / 60 / 200 | (S+L)/2 | EEG |
|---|---|---|---|---|---|---|---|
| prestazioni (α 1) | 0,88 | 29,1 | 0,55 | 0,86 / 0,59 | 0,40 / 0,18 / 0,05 | 0,711 | 0,02 |
| **prestazioni α 0,91** | 0,86 | 27,9 | 0,65 | **0,99 / 0,86** | 0,48 / 0,19 / 0,05 | 0,757 | 0,02 |
| GA8 migliore | 0,65 | 20,5 | 0,84 | 0,95 / 0,74 | 0,87 / 0,85 / 0,30 | 0,748 | 0,14 |
| **α 0,1–1** | 0,63 | 18,0 | 0,90 | 1,00 / 0,92 | 0,84 / 0,86 / 0,40 | **0,766** | 0,14 |

1. **Il vincitore del GA non si conferma.** Su 4 semi e run lunghi la rete del GA (0,748) è
   dietro alla α 0,1–1 (0,766): il suo vantaggio di 0,003 su 2 semi era rumore. Ha MC più
   alta (20,5 contro 18,0) ma perde memoria di lavoro a 400–700 cicli (0,74 contro 0,92), e
   un seme ha MC 16,7. Resta la α 0,1–1 come riferimento per la batteria completa.
2. **La sorpresa: la rete delle prestazioni con α 0,91.** Basta un filo di memoria nella
   membrana (costante di tempo ~1,1 cicli invece di 1) per portare la memoria di lavoro a
   400–700 cicli da 0,59 a 0,86, perdendo quasi niente sui compiti brevi (MC 27,9 contro
   29,1). È la ricetta migliore per chi vuole i compiti brevi senza rinunciare alla memoria
   lunga. Le manca solo il ritmo nel silenzio, che resta delle reti eterogenee.
3. **Il conflitto è duro**: nessuna rete con questi geni ha insieme S ≥ 0,8 e L ≥ 0,8.
   Fra i tre esiti previsti è il secondo.
4. **L'EEG come conseguenza: ancora no.** Fra le reti del GA la correlazione fra punteggio
   ed EEG è −0,09; nessuna delle migliori supera 0,14 di EEG medio. Il controllo del caso è
   pulito (memoria di lavoro sugli stati spostati 0,24–0,26, atteso 0,25).

![tracce](ga8_tracce.png)

Le tracce (attività media dei neuroni senza ingresso durante la memoria di lavoro, seme 0)
non mostrano imbrogli: niente rampe, niente reti ferme, fluttuazioni rapide di ampiezza
piccola (0,5–1% dell'attività). La rete del GA ha un'oscillazione regolare di periodo circa
25 cicli, più visibile delle altre: un ritmo proprio, ma debole.

## Conclusioni

- Con questi 4 geni (guadagno, inibizione, α_max, α_min) la frontiera breve/lungo è già
  raggiunta dalle reti della prova 20: il GA ha riempito la zona intermedia ma non ha
  spostato il bordo. Per andare oltre servono **ingredienti nuovi**, non una ricerca
  migliore: è il motivo per il passo successivo (la soglia come memoria, prova 22) e per i
  ritardi di bRain (prova 23).
- Due reti di riferimento per la batteria completa: **α 0,1–1** (la migliore in media, e
  l'unica che tiene il ritmo) e **prestazioni α 0,91** (quasi tutta la memoria breve, e
  molta memoria lunga).
- L'EEG non emerge nemmeno premiando i compiti lunghi.

## Riproduzione

```
python ga8.py ga8 3 6                 # ~5 ore sul Pi 4 (riprende da sola)
python conferma.py conferma 2         # ~2 ore
python grafici.py > risultati.txt
```
