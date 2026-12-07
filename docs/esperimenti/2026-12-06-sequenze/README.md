# Esperimento 25, "sequenze" (bRain, terzo passo), 6 dicembre 2026

Versione: `c337846` (branch `claude/brain-sequenze`, il motore della prova 24 con i due
compiti nuovi in `autcell/analysis/long_tasks.py`). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 88 run in 4 ore e 5 minuti (15:05–19:10; per circa
un'ora in parallelo con i test dei backend MLX e JAX). Versione e hardware sono in ogni
riga di `sequenze/sequenze.jsonl`.

## Perché

Il punto 5 della proposta bRain (2017) chiedeva ritardi di conduzione per **riconoscere e
riprodurre sequenze**. Le prove 23–24 hanno mostrato che la strada è un intorno di 1 livello
più poche connessioni lontane con ritardo. Prima di aggiungerle serve il riferimento: che
cosa sanno fare oggi, sulle sequenze, le reti a 1 livello della baseline 3? Finora la
batteria misurava solo **quale** simbolo è arrivato (memoria di lavoro), mai **in che
ordine**.

## Impostazione

Due compiti nuovi, con lo stesso schema della memoria di lavoro della prova 20 (rumore
bianco come distrattore sul 20% dei neuroni, un canale per simbolo sul 5%, lettore lineare
su 500 neuroni senza ingresso, controllo con gli stati spostati di T/2). Test con lettori
ideali e con rumore in `tests/test_long_tasks.py`.

- **Ordine** (`ordine10`, `ordine40`): A, B, C, D arrivano **tutti e quattro** in ordine
  casuale, uno ogni 10 o 40 cicli, poi una pausa di 150–300 cicli. Nella pausa il lettore
  deve dire quale simbolo era in ogni posizione. Poiché i simboli sono sempre gli stessi,
  conta solo l'ordine: il caso è 0,25.
- **Secondo ordine** (`secondo30`, `secondo100`): la sequenza A B A C si ripete, un simbolo
  ogni 30 ± 10 o 100 ± 33 cicli. Il lettore prevede il simbolo successivo; dopo una A deve
  dire B o C, cioè ricordare che cosa c'era prima della A (caso 0,5).

Reti 16³ a 1 livello, senza talamo, quelle della baseline 3: prestazioni, prestazioni
α 0,91, prestazioni η 0,5, GA8 migliore, α 0,1–1 (4 semi), più α 0,1–1 a 32³ (2 semi).
60.000 cicli per run, i primi 5.000 scartati.

## Risultati

![sintesi](sequenze_sintesi.png)

Tabella completa (con i valori per seme) in [`risultati.txt`](risultati.txt).

| rete | ordine 10: acc | pos 1 / 2 / 3 / 4 | ordine 40: acc | pos 1 / 2 / 3 / 4 | 2° ordine 30 / 100 |
|---|---|---|---|---|---|
| prestazioni | 0,44 | 0,55 / 0,27 / 0,27 / 0,65 | 0,49 | 0,57 / 0,34 / 0,32 / 0,72 | 0,999 / 0,973 |
| prestazioni α 0,91 | 0,49 | 0,65 / 0,28 / 0,29 / 0,75 | 0,57 | 0,72 / 0,35 / 0,34 / 0,88 | 1,000 / 0,997 |
| prestazioni η 0,5 | 0,49 | 0,65 / 0,26 / 0,30 / 0,76 | **0,58** | 0,74 / 0,35 / 0,35 / 0,87 | 0,999 / 0,995 |
| GA8 migliore | 0,50 | 0,62 / 0,32 / 0,35 / 0,69 | 0,55 | 0,68 / 0,31 / 0,36 / 0,84 | 1,000 / 0,994 |
| α 0,1–1 | 0,56 | 0,72 / 0,36 / 0,39 / 0,79 | **0,58** | 0,76 / 0,34 / 0,34 / 0,90 | 1,000 / 0,998 |
| α 0,1–1 32³ | **0,59** | 0,76 / 0,38 / 0,40 / 0,82 | 0,57 | 0,74 / 0,36 / 0,33 / 0,86 | 1,000 / 0,997 |

Controlli: ordine 0,24–0,26 (atteso 0,25), secondo ordine 0,47–0,53 (atteso 0,5), in tutte
le reti. Nessun neurone letto fermo, nessun neurone morto.

![tracce](sequenze_tracce.png)

Le tracce (seme 0, ultimi 5.000 cicli) sono pulite: media identica nelle due metà di ogni
run, nessuna deriva. Nelle reti α si vedono le risposte ai simboli (cali brevi
dell'attività dei neuroni senza ingresso); nell'ordine a passo 10 arrivano a gruppi di
quattro, uno ogni 200–340 cicli.

**1. Le reti ricordano l'ordine, ma solo agli estremi.** Tutte sono sopra il caso
(0,44–0,59 contro 0,25), e la curva per posizione ha la forma a U della **posizione
seriale**: il primo simbolo (0,55–0,76) e soprattutto l'ultimo (0,65–0,90) si ricordano
bene, i due in mezzo poco (0,26–0,40, a passo 10 nella rete delle prestazioni quasi al
caso). È la stessa curva di primacy e recency della memoria umana. Che l'ultimo sia il più
facile è naturale (è la traccia più fresca). Il primo probabilmente si distingue perché
arriva su neuroni riposati, prima che le soglie si alzino con i simboli seguenti: è
un'ipotesi, non verificata. Per i simboli in mezzo servirebbe distinguere tracce di età
vicine, e le variabili lente dei singoli neuroni non bastano.

**2. Il ricordo dell'ordine svanisce in poche centinaia di cicli.** Da 0,62–0,72 nei primi
50 cicli dopo la sequenza a 0,29–0,52 dopo 150–300. Con i simboli più distanziati (passo
40) l'ordine si ricorda meglio in quasi tutte le reti (fino a 0,58): tracce di età più
diverse sono più facili da distinguere.

**3. La classifica è quella della memoria lunga.** α 0,1–1 (0,56 / 0,58), η 0,5 e α 0,91
davanti, la rete delle prestazioni ultima (0,44 / 0,49): come nella baseline 3, conta la
memoria lunga (L), non la memoria breve (MC). La rete a 32³ non fa meglio di quella a 16³
(0,59 / 0,57 contro 0,56 / 0,58).

**4. Il secondo ordine così è troppo facile.** Tutte le reti sono a ~1, anche con 100
cicli tra un simbolo e l'altro, e il controllo è al caso: il compito funziona, ma non
distingue le reti. Dopo una A basta ricordare l'ultimo simbolo diverso da A (B o C),
cioè la memoria di lavoro che queste reti hanno già (0,86–1 a 200–400 cicli nella baseline
3). Per misurare una vera dipendenza dal contesto servono sequenze in cui il simbolo da
ricordare è più lontano o mascherato da più simboli intermedi.

**5. EEG (obiettivo secondario): nessun fondo proprio.** I 5 run con EEG > 0,5 (fino a 1)
sono tutti dell'ordine a passo 10, con il picco a 0,08–0,11 cicli⁻¹, cioè al ritmo dei
simboli (1/10), e un'ampiezza di 0,5–1% (cv 0,005–0,012): è la risposta ai gruppi di
simboli, imposta dall'ingresso, non un ritmo della rete. Tutti gli altri run hanno EEG
0–0,5, come sempre senza talamo.

## Conclusioni

- Le reti a 1 livello ricordano **quale** simbolo è arrivato per centinaia di cicli, ma
  dell'**ordine** tengono soprattutto il primo e l'ultimo, e per poco. È il limite di una
  memoria fatta di tracce che decadono neurone per neurone: non c'è nulla che leghi un
  simbolo al successivo.
- È il banco di prova giusto per il passo successivo di bRain: **poche connessioni
  lontane con ritardo** dovrebbero alzare le posizioni centrali (una catena di ritardi è
  proprio una memoria ordinata). Il criterio di successo è chiaro: posizioni 2 e 3 sopra
  0,4 senza perdere il resto della batteria.
- Il compito di secondo ordine va reso più difficile prima di usarlo per confrontare reti.
- L'EEG resta assente; i valori alti sono il ritmo dell'ingresso.

## Prossimi passi

1. Connessioni lontane sparse con ritardo proporzionale alla distanza, sopra l'intorno di
   1 livello (opzione nuova del modello), su ordine e batteria completa.
2. Secondo ordine più difficile: per esempio A B C A C B (il successivo dipende da due
   simboli indietro) e intervalli di 200–500 cicli.
3. Controllo dell'ipotesi sulla posizione 1: lettore sulla sola soglia θ, e simboli con
   pause più lunghe tra uno e l'altro.

## Riproduzione

```
python sequenze.py sequenze 3          # ~4 ore sul Pi 4 (riprende da sola)
python grafici.py > risultati.txt
```
