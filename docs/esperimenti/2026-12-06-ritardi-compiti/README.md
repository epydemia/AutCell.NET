# Esperimento 24, "ritardi e compiti" (bRain, secondo passo), 6 dicembre 2026

Versione: `09d3baa` (branch `claude/brain-batteria`, il motore dell'esperimento 23 con la
baseline 3). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 144 run in circa 5 ore e mezza (9:00–14:26; per una
ventina di minuti in parallelo con i test del backend MLX). Versione e hardware sono in ogni
riga di `compiti/compiti.jsonl`.

## Perché

La prova 23 ha mostrato che con i ritardi di conduzione la rete produce ritmi propri, ma
regolari come un orologio, e che i ritardi aiutano la memoria breve rispetto allo stesso
intorno senza ritardi. Dopo la baseline 3 Daniele ha fissato l'ordine: le **capacità** sono
l'obiettivo, l'EEG un obiettivo secondario misurato a ogni passo. Quindi la domanda è: i
ritardi aiutano o danneggiano i compiti, brevi e lunghi?

## Impostazione

- Reti 16³ senza talamo, le due di riferimento della baseline 3: "prestazioni" (g 3,88,
  inh 0,62, α 1) e "α 0,1–1" (g 8, inh 0,65).
- Strutture: 1 livello (K 26, il riferimento) e 2 livelli (K 124) **con i ritardi** veri
  (1 o 2 cicli secondo la distanza) e **senza** (`grid.delays = "unit"`).
- Guadagno g · √(26/K) · c con c = 1; 1,5; 2; 3: la zona in cui nella prova 23 la rete a
  2 livelli si accende e in cui c'era il fondo a raffiche.
- 2 semi. Batteria e punteggio della prova 21 (run accorciati): base 10.800 cicli (MC, QC,
  XC, NARMA-10, λ sotto carico), accumulo 20.000, memoria di lavoro 40.000, ritmo nel
  silenzio a P 60 13.200. S = compiti brevi, L = media di accumulo, memoria di lavoro
  (riscalata, caso → 0) e ritmo; punteggio (S + L)/2.

## Risultati

![sintesi](compiti_sintesi.png)

Tabella completa (con i valori per seme) in [`risultati.txt`](risultati.txt). Medie su 2
semi:

| rete | struttura | c | S | MC | accumulo | memoria 200–400 / 400–700 | ritmo P 60 | L | (S+L)/2 | EEG medio / max |
|---|---|---|---|---|---|---|---|---|---|---|
| prestazioni | **1 livello** | 1 | **0,88** | **29,1** | 0,69 | 0,81 / **0,63** | **0,28** | **0,53** | **0,71** | 0 / 0 |
| | 2 livelli con ritardi | 1 | 0,77 | 21,6 | 0,67 | 0,88 / 0,53 | 0,04 | 0,44 | 0,61 | 0,06 / 0,45 |
| | | 2 | 0,86 | 24,4 | 0,52 | 0,65 / 0,37 | 0,03 | 0,30 | 0,58 | 0,13 / 0,54 |
| | | 3 | 0,88 | 25,1 | 0,35 | 0,48 / 0,31 | 0,04 | 0,20 | 0,54 | 0,07 / 0,52 |
| | 2 livelli senza ritardi | 1 | 0,55 | 14,0 | 0,63 | 0,93 / 0,62 | 0,07 | 0,47 | 0,51 | 0 / 0 |
| | | 2 | 0,36 | 9,6 | 0,04 | 0,26 / 0,25 | 0,01 | 0,02 | **0,19** | 0 / 0 |
| α 0,1–1 | **1 livello** | 1 | 0,66 | **18,3** | **0,78** | 1,00 / **0,98** | **0,93** | **0,90** | **0,78** | 0,04 / 0,30 |
| | 2 livelli con ritardi | 1 | 0,61 | 14,1 | 0,69 | 0,93 / 0,46 | 0,07 | 0,45 | 0,53 | 0 / 0 |
| | | 3 | 0,69 | 15,0 | 0,65 | 0,98 / 0,75 | 0,08 | 0,52 | 0,61 | 0,06 / 0,43 |
| | 2 livelli senza ritardi | 1 | 0,45 | 9,8 | 0,70 | 0,94 / 0,49 | 0,06 | 0,46 | 0,45 | 0 / 0 |
| | | 3 | 0,50 | 10,2 | 0,71 | 0,99 / 0,85 | 0,05 | 0,55 | 0,53 | 0,06 / 0,45 |

Il controllo del caso della memoria di lavoro è 0,26–0,33 (atteso 0,25; un po' sopra perché
i run accorciati hanno meno prove), uguale in tutte le strutture; nessuna rete ferma.

![tracce](compiti_tracce.png)

Le tracce (seme 0) sono pulite: media identica nelle due metà di ogni run, nessuna rampa.
Si vedono l'alternanza a periodo 2 della rete delle prestazioni a 2 livelli senza ritardi
(attività tra 0,1 e 0,3 a cicli alterni, terza riga) e, nel ritmo, le risposte ai battiti.
Nel silenzio la media della rete α 0,1–1 resta quasi piatta sia a 1 sia a 2 livelli: a
1 livello il ritmo è tenuto neurone per neurone (lo legge il lettore, R 0,93), come nella
baseline 3.

**1. I ritardi aiutano, rispetto allo stesso intorno senza ritardi.** In tutte le
condizioni con c ≥ 1 la versione con i ritardi ha più memoria breve (MC 21–25 contro 9–14
nella rete delle prestazioni, 14–15 contro 10 nella rete α) e un punteggio più alto. Nella
rete delle prestazioni i ritardi sono anche una **protezione**: senza ritardi, appena il
guadagno sale (c ≥ 1,5), la rete cade nell'alternanza a periodo 2 e perde tutto (punteggio
0,19, accumulo 0,04, memoria al caso); con i ritardi resta sopra 0,54.

**2. Ma un intorno più grande peggiora i compiti: 1 livello vince sempre.** Il migliore
dei 2 livelli resta lontano dal riferimento: 0,61 contro 0,71 nella rete delle
prestazioni, 0,61 contro 0,78 nella rete α. Nella rete delle prestazioni il guadagno
sposta il compromesso (più MC, meno memoria lunga) senza mai raggiungere 1 livello.

**3. Il danno più grande è il ritmo nel silenzio.** Nella rete α 0,1–1 il ritmo a P 60
passa da 0,93 a 0,05–0,08 a 2 livelli, con o senza ritardi; anche la memoria di lavoro a
400–700 cicli cala (0,98 → 0,46–0,85). Con 124 vicini ogni neurone media molto di più gli
altri: le differenze tra neurone e neurone, che a 1 livello tengono il tempo e il simbolo,
si diluiscono. È la scoperta 4 del diario vista dall'altra parte: la diversità serve alla
memoria, e un intorno grande la riduce.

**4. EEG (obiettivo secondario): il fondo a raffiche si riproduce, ma resta un indizio.**
Nella rete delle prestazioni a 2 livelli con ritardi, sotto carico (compito "base"), 4 run
su 6 tra c 1,5 e c 3 hanno EEG 0,52–0,54, su entrambi i semi, come nella prova 23. Ha però la stessa firma
di allora: pendenza β −1,9/−2,4 (più ripida di un EEG), ampiezza dell'1% (cv 0,01). E
coincide con una perdita sui compiti (0,54–0,60 contro 0,71). Nella rete α a c 3 due run
della memoria arrivano a 0,43–0,45, senza ritardi come con.

## Conclusioni

- **I ritardi di conduzione non sono un costo**: a parità di vicini migliorano la memoria
  breve e impediscono l'alternanza a periodo 2. Se si usano più livelli, vanno usati con i
  ritardi.
- **Un intorno denso più grande invece sì**: con 2 livelli densi entrambe le reti perdono
  su tutto, soprattutto il ritmo nel silenzio e la memoria lunga. Il vantaggio dei ritardi
  non compensa la perdita di diversità.
- **Per bRain** la strada non è "più vicini con ritardi", ma tenere l'intorno locale
  piccolo (1 livello) e aggiungere **poche connessioni lontane con ritardo**, come nel
  cervello (connessioni locali dense, poche fibre lunghe): è la fase B del piano, che
  conviene anticipare. Il compito di sequenze resta il banco di prova.
- L'EEG non emerge; il fondo a raffiche si riproduce ma ha le caratteristiche di un fondo
  filtrato, non di un EEG, e costa prestazioni.

## Prossimi passi

1. Compito di sequenze (riprodurre l'ordine A-B-C-D, prevedere l'elemento successivo) a
   1 livello, come riferimento.
2. Connessioni lontane sparse con ritardo proporzionale alla distanza, sopra l'intorno di
   1 livello (opzione nuova del modello), su batteria e sequenze.
3. Ritardi eterogenei per sinapsi e GA con i geni dei ritardi, solo se il punto 2 dà un
   vantaggio.

## Riproduzione

```
python compiti.py compiti 3            # ~5 ore e mezza sul Pi 4 (riprende da sola)
python grafici.py > risultati.txt
```
