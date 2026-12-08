# Esperimento 32, "moduli e scala" (bRain, fase B), 8 dicembre 2026

Versione: `5e6c122` (branch `claude/brain-fase-b`), stesso modello della prova 31
(`9b73997`). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 64 run in 4 ore e 8 minuti (09:07–13:15). Versione e
hardware sono in ogni riga di `scala/scala.jsonl`.

## Perché

Nella [prova 31](../2026-12-08-due-popolazioni/README.md) ogni miscela della rete breve e
della rete lunga del GA batteva entrambe le reti pure. I moduli 50/50 (due metà del cubo)
avevano la media più alta (0,856), la mista 25% il seme peggiore più alto (0,825). Restavano
due domande:

- la curva dei moduli: come cambia con la quota di neuroni veloci?
- il guadagno regge a 32³, dove la rete lunga pura fa 0,818?

## Impostazione

- **Reti**: costruite come nella prova 31 (`popolazioni.Mista`). Nei moduli la popolazione
  veloce è una lastra di piani consecutivi lungo x (4, 8 o 12 piani su 16 a 16³; 16 su 32
  a 32³). Nella mista i neuroni veloci sono sparsi a caso.
- **16³, semi 0–5**: moduli 25 e moduli 75 (nuovi). Mista 25/50/75 e moduli 50 vengono
  dalla prova 31.
- **32³, semi 0–1**: moduli 50 e mista 25. La rete lunga pura e la baseline 4 hanno gli
  stessi run nella prova 30.
- **Batteria** come le prove 29–31: S v2 + L, 1.000 neuroni letti.

## Risultati

![sintesi](scala_sintesi.png)

Tabella completa, con i valori per seme, in [`risultati.txt`](risultati.txt).

| rete | lato | semi | (S v2 + L)/2 | seme peggiore | S v2 | L | mem. lavoro | ritmo | MC300 | C2 |
|---|---|---|---|---|---|---|---|---|---|---|
| veloce pura (breve) | 16³ | 6 | 0,803 | 0,776 | 0,90 | 0,71 | 0,83 | 0,45 | 57,8 | 181 |
| lenta pura (lunga) | 16³ | 6 | 0,799 | 0,742 | 0,66 | 0,94 | 0,93 | 0,96 | 51,2 | 86 |
| mista 25 | 16³ | 6 | 0,847 | 0,825 | 0,75 | 0,94 | 0,95 | 0,97 | 53,4 | 124 |
| mista 50 | 16³ | 6 | 0,842 | 0,815 | 0,81 | 0,87 | 0,92 | 0,79 | 55,0 | 148 |
| mista 75 | 16³ | 6 | 0,837 | 0,807 | 0,86 | 0,81 | 0,89 | 0,65 | 56,8 | 167 |
| **moduli 25** | 16³ | 6 | **0,864** | **0,844** | 0,79 | 0,94 | 0,93 | 0,96 | 57,1 | 134 |
| moduli 50 | 16³ | 6 | 0,856 | 0,821 | 0,85 | 0,86 | 0,87 | 0,82 | 57,9 | 157 |
| moduli 75 | 16³ | 6 | 0,857 | 0,825 | 0,88 | 0,84 | 0,85 | 0,78 | 58,7 | 169 |
| baseline 4 (α J 2) | 16³ | 6 | 0,748 | 0,709 | 0,62 | 0,88 | 0,91 | 0,87 | 37,2 | 100 |
| lenta pura (lunga) | 32³ | 2 | 0,818 | 0,816 | 0,69 | 0,95 | 0,95 | 0,99 | 55,4 | 87 |
| mista 25 | 32³ | 2 | 0,860 | 0,856 | 0,77 | 0,95 | 0,96 | 0,99 | 57,2 | 121 |
| **moduli 50** | 32³ | 2 | **0,893** | **0,890** | 0,86 | 0,93 | 0,91 | 0,99 | **64,0** | 156 |
| baseline 4 (α J 2) | 32³ | 2 | 0,789 | 0,775 | 0,67 | 0,90 | 0,92 | 0,99 | 49,3 | 95 |

Nessun neurone letto fermo o morto. Nessuna deriva nelle tracce (medie delle due metà entro
0,5 deviazioni standard, in tutte). Nei run nuovi nessuna riga spettrale sopra il 30%
della potenza. EEG 0.

![tracce](scala_tracce.png)

**1. A 32³ i moduli fanno 0,893, il record della batteria.** Su entrambi i semi (0,897 e
0,890), con memoria breve 0,86, memoria lunga 0,93 e MC300 64, la più alta mai misurata
con 1.000 neuroni letti (la prova 28 arrivava a 64,5 solo leggendone 4.000). La rete lunga pura, il record precedente, fa 0,818, la baseline 4 0,789.
Lo scarto (+0,075) è molto più grande della differenza fra i due semi (≤ 0,01). Con la
scala i moduli guadagnano più delle reti pure: da 16³ a 32³ +0,037 (0,856 → 0,893),
contro +0,019 della rete lunga.

**2. I moduli battono i neuroni sparsi a ogni quota.** Il vantaggio è di 0,01–0,02 a 16³
(25%: 0,864 contro 0,847; 50%: 0,856 contro 0,842; 75%: 0,857 contro 0,837) e di 0,03 a
32³ (moduli 50 contro mista 25). Al 25% i moduli danno più memoria breve (S2 0,79 contro
0,75, MC300 57 contro 53) con la stessa memoria lunga (0,94). Al 75% tengono più memoria
lunga (0,84 contro 0,81). Due popolazioni separate si disturbano meno di un impasto.

**3. Nei moduli la quota conta poco.** Fra 25 e 75% di neuroni veloci il punteggio resta
fra 0,856 e 0,864. Il 25% ha il seme peggiore più alto (0,844, la rete più stabile a
16³). Si scambiano memoria breve (0,79 → 0,88) e lunga (0,94 → 0,84), come nelle miste
della prova 31.

**4. Le tracce.** Nessuna oscillazione collettiva nelle reti a due popolazioni. La rete
lunga pura a 32³ ha una riga debole (35% della potenza). Nei moduli lo spettro è largo. I
picchi verso il basso nella traccia della memoria sono gli indizi del compito, visibili
anche nella baseline 4.

## Conseguenze

- **Baseline 5**: due popolazioni in moduli (lastre), la veloce dalla rete breve e la lenta
  dalla rete lunga del GA. A 32³ moduli 50/50, 0,893. A 16³ moduli 25 è un po' meglio di
  moduli 50, ma il 25% a 32³ non è stato provato.
- A 32³ ci sono solo 2 semi: la baseline 5 va confermata su semi nuovi come le precedenti.
- Prossimi passi possibili:
  - un GA sui due insiemi di geni più la quota e la forma dei moduli. Le due popolazioni
    vengono da un GA in cui ciascuna stava da sola;
  - moduli più piccoli e numerosi (colonne, cubetti) invece di due lastre;
  - le fibre fra i moduli (fase B, "moduli densi con poche fibre lunghe").

## Rigenerare

```
python scala.py scala 3            # 64 run, ~4 ore sul Pi a 3 processi (riprende da sola)
python grafici.py > risultati.txt  # legge anche i run delle prove 29, 30 e 31
```
