# Esperimento 23, "ritardi" (bRain, primo passo), 5–6 dicembre 2026

Versione: `1ffe537` (branch `claude/brain-ritardi`), con l'opzione nuova `grid.delays`. A
metà notte `ritardi.py` è stato modificato (guadagni c 4 e 8 aggiunti, vedi sotto) senza
nuovo commit: i run fatti prima e dopo usano lo stesso motore. Backend Numba, EEG v4 solo
come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi; 144 run in circa 5 ore (per un'ora in parallelo con i controlli
della prova 22). A 3 livelli un run costa 15–25 minuti contro 2 a 1 livello. Versione e
hardware sono in ogni riga di `ritardi/ritardi.jsonl`.

## Perché

Le scoperte 4, 8 e 9 del diario dicono che finché ogni neurone lavora per conto suo la rete
calcola e ricorda ma non produce un segnale collettivo. I ritardi di conduzione, insieme
all'inibizione, sono il meccanismo classico con cui una rete genera da sola oscillazioni
collettive (Brunel e Hakim 1999). È il punto 5 della proposta bRain del 2017.

Il modello ha da sempre i ritardi (`docs/model.md` §2: un ciclo per livello di distanza), ma
tutti gli esperimenti usavano 1 livello (26 vicini), quindi ritardo 1 ovunque.

## Impostazione

- Strutture: 1 livello (K = 26 vicini); 2 livelli (K = 124) e 3 livelli (K = 342), ciascuna
  **con i ritardi** veri (1, 2, 3 cicli secondo la distanza) e **senza** (stessi vicini,
  ritardo 1 per tutti: opzione nuova `grid.delays = "unit"`). Così l'effetto dei ritardi si
  separa da quello di un intorno più grande.
- Reti 16³ senza talamo: "prestazioni" (g 3,88, inh 0,62, α 1) e la migliore della prova
  21 (g 8,17, inh 0,59, α 0,074–1).
- Guadagno ricalibrato: g · √(26/K) · c, perché l'ingresso netto somma su tutti i vicini.
  c = 0,5, 1, 2, 4, 8 (a 3 livelli solo 2, 4, 8). **c 4 e 8 li ho aggiunti durante la
  notte**: dopo i primi 40 run, a 2 livelli tutte le reti fino a c 2 erano congelate a
  riposo, quindi la scala prevista non arrivava alla zona interessante.
- 4 semi (2 a 3 livelli). Per ogni rete:
  - **riposo**: 8.000 cicli senza ingresso; frequenza del picco, EEG v4 e indice di
    sincronia χ² (0 = neuroni indipendenti, 1 = tutti insieme), solo per le reti vive;
  - **base**: MC, QC, XC, NARMA-10, λ di Lyapunov ed EEG sotto carico, come nelle prove
    17–22.

## Risultati

![sintesi](ritardi_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt). La rete delle prestazioni, medie sui
semi:

| struttura | c | vive a riposo | χ² a riposo | picco a riposo (cicli⁻¹) | MC | λ Lyapunov | EEG sotto carico |
|---|---|---|---|---|---|---|---|
| 1 livello | 1 | 1 / 4 | 0,02 | 0,22 | **29,1** | 0,00 | 0,01 |
| 1 livello | 2 | 4 / 4 | 0,01 | 0,18 | 6,8 | +0,26 | 0 |
| 2 livelli senza ritardi | 1 | 0 / 4 | — | — | 14,2 | −0,01 | 0 |
| 2 livelli senza ritardi | 2 | 4 / 4 | **0,86** | **0,50** | 8,9 | 0,00 | 0 |
| 2 livelli con ritardi | 1 | 0 / 4 | — | — | 22,3 | −0,01 | 0 |
| 2 livelli con ritardi | 2 | 1 / 4 | 0,01 | 0,20 | 21,2 | +0,01 | **0,39** (0,52–0,54 su 3 semi) |
| 2 livelli con ritardi | 4 | 4 / 4 | 0,36 | **0,26** | 17,9 | +0,07 | 0,08 |
| 3 livelli senza ritardi | 2–8 | 2 / 2 | **1,00** | **0,50** | 2,7–3,2 | −0,01 | 0 |
| 3 livelli con ritardi | 2 | 0 / 2 | — | — | 23,9 | −0,01 | 0 |
| 3 livelli con ritardi | 4 | 2 / 2 | **0,94** | **0,19** | 15,1 | 0,00 | 0 |

![tracce](ritardi_tracce.png)

![spettri](ritardi_spettri.png)

**1. Un intorno grande senza ritardi produce un'oscillazione banale.** Con 2–3 livelli e
ritardo 1 ovunque, appena la rete si accende tutti i neuroni si accendono e spengono a cicli
alterni (periodo 2, picco a 0,5 cicli⁻¹, χ² 0,86–1). È l'effetto dell'aggiornamento
sincrono con molta inibizione: tutti vedono la stessa media e rispondono insieme. La
memoria crolla (MC 3–9).

**2. Con i ritardi la rete genera da sola un ritmo collettivo più lento.** A parità di
vicini, i ritardi sostituiscono il periodo 2 con un'oscillazione di periodo ~4 cicli
(2 livelli) e ~5,2 cicli (3 livelli). A 3 livelli è quasi perfettamente sincrona
(χ² 0,94) e grande (deviazione standard dell'attività media 0,085, cinque volte quella di 1
livello). Il periodo si allunga con la distanza massima dei ritardi. È il primo ritmo
**prodotto dalla rete** e non copiato da un ingresso, ed è quello che bRain prevedeva.

**3. Ma è un orologio, non un EEG.** Lo spettro è fatto di righe strette con le loro
armoniche (fondamentale e multipli), e l'autocorrelazione non decade: è un ciclo limite
regolare. L'EEG v4, che cerca un fondo 1/f con un picco, dà 0. Nella scala del cervello
(1 ciclo ≈ qualche millisecondo) un periodo di 4–5 cicli sarebbe un ritmo gamma, ma senza
la variabilità di un ritmo vero.

**4. I ritardi aiutano la memoria, rispetto allo stesso intorno senza ritardi.** MC 22
contro 14 a 2 livelli (c 1), 24 contro 3 a 3 livelli (c 2): una sinapsi con ritardo è una
piccola linea di ritardo. Nessuna struttura supera però 1 livello alla calibrazione giusta
(MC 29). E nella zona del ritmo sincrono a 3 livelli la memoria resta discreta (MC 15 con
χ² 0,94): sincronia e memoria convivono più di quanto pensassimo (la scoperta 4 diceva
"sincronia contro diversità").

**5. Un indizio da verificare: un fondo "a raffiche" sotto carico.** A 2 livelli con
ritardi e c 2, 3 semi su 4 hanno EEG sotto carico 0,52–0,54, con MC 22–25 e senza talamo.
Finora senza talamo l'EEG sotto carico era 0 nella rete delle prestazioni. Nelle tracce
(sotto) non c'è una deriva: la media è identica nei quattro quarti del run. C'è invece una
modulazione d'ampiezza lenta, raffiche di fluttuazioni che crescono e calano, assente a 1
livello. L'ampiezza è però piccola (1% dell'attività), la rete a riposo è ferma (è la
risposta all'ingresso bianco, filtrata dalla rete) e la pendenza β ≈ −2 è più ripida di un
EEG. È la cosa da guardare per prima nel passo successivo.

![carico](ritardi_carico.png)

**6. La rete del GA (α eterogeneo) con i ritardi non oscilla mai.** A 3 livelli è sempre
ferma a riposo, a ogni c: la membrana lenta smorza le oscillazioni. Sotto carico tiene
bene la memoria (MC 18, poco sotto i 20,5 di 1 livello).

## Conclusioni

- I ritardi di conduzione **fanno nascere ritmi collettivi propri**, con periodo fissato
  dai ritardi (4–5 cicli); senza ritardi lo stesso intorno dà solo l'alternanza a periodo 2.
- Il ritmo è troppo regolare per essere un EEG: per un fondo da cervello manca la
  variabilità. Candidati: ritardi eterogenei (non solo 1–3 per livello), rumore,
  α eterogeneo in misura minore di quella della rete del GA, reti più grandi.
- I ritardi aiutano la memoria rispetto allo stesso intorno senza ritardi; sincronia e
  memoria possono convivere (MC 15 con χ² 0,94).
- Indizio: a 2 livelli, vicino al punto in cui la rete si accende, un fondo a raffiche
  sotto carico (EEG 0,52, MC 24) senza talamo. Da verificare a 32³ e con più semi.

## Prossimi passi

1. Mappa fine attorno a 2 livelli con ritardi, c 1,5–3, con più semi e a 32³: il fondo a
   raffiche regge? L'ampiezza cresce con la rete?
2. Ritardi eterogenei (per esempio casuali tra 1 e L per ogni sinapsi) per rompere la
   regolarità dell'orologio.
3. Batteria completa (compiti lunghi) sulle reti con ritardi.

## Riproduzione

```
python ritardi.py velocita              # velocità per livello
python ritardi.py ritardi 3             # ~5 ore sul Pi 4 (riprende da sola)
python grafici.py > risultati.txt
```
