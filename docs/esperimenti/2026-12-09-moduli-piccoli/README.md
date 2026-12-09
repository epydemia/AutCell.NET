# Esperimento 35, "moduli più piccoli e numerosi" (bRain, fase B), 9 dicembre 2026

Versione: `4523f4e` (branch `claude/brain-fase-b`), con lo stesso modello delle prove 31–34.
Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 2 processi × 1 thread. 24 run in 6 ore e 10 minuti (00:33–06:43). La prova è
partita da sola alla fine della 34 (`avvia.sh`). Versione e hardware sono in ogni riga di
`moduli/moduli.jsonl`.

## Perché

La baseline 5 ha due soli moduli, due lastre di 16 piani lungo x: una veloce (geni della rete
"breve") e una lenta (geni della "lunga"). Nella corteccia i moduli sono tanti, piccoli e
intercalati. La domanda è se, a parità di tutto il resto, contano il numero e la forma dei
moduli. Più moduli vogliono dire anche più contatto fra veloce e lenta. La
[prova 34](../2026-12-08-moduli-isolati/README.md) guardava l'opposto, cioè cosa succede
togliendo il contatto.

## Impostazione

- **Reti**: metà dei neuroni veloci, 32³, semi 0–1. Geni, costruzione (`popolazioni.Mista`) e
  batteria sono identici alle prove 31–34. Cambia solo la maschera dei neuroni veloci:

| rete | moduli | coppie di vicini veloce–lenta |
|---|---|---|
| 2 lastre (baseline 5, prova 32) | 2 lastre di 16 piani | 4,3% |
| 4 lastre | 4 lastre alternate di 8 piani | 8,7% |
| 8 cubi 16³ | scacchiera 3D di 8 cubi 16³ | 11,9% |
| 64 cubi 8³ | scacchiera 3D di 64 cubi 8³ | 21,9% |

  Il contatto è la quota delle coppie di vicini locali (26 per neurone) che uniscono un
  neurone veloce e uno lento (`python moduli.py --contatti`).
- **Riferimento**: le 2 lastre sono i run della prova 32, stessi semi e stessa batteria.
- **Batteria**: (S v2 + L)/2, come le prove 29–34. Le sigle sono nel
  [glossario](../../model.md#73-punteggi-glossario-delle-tabelle).

## Risultati

![sintesi](moduli_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt).

| rete | contatto | (S v2 + L)/2 | seme peggiore | S v2 | L | accumulo | mem. lavoro | ritmo | MC300 | C2 | picco |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **2 lastre (baseline 5)** | 4% | **0,893** | **0,890** | 0,86 | 0,93 | 0,88 | 0,91 | 0,99 | 64,0 | 156 | 0,07 |
| 4 lastre | 9% | 0,889 | 0,888 | 0,86 | 0,92 | 0,86 | 0,89 | 0,99 | 64,8 | 156 | 0,08 |
| 8 cubi 16³ | 12% | 0,883 | 0,883 | 0,86 | 0,91 | 0,86 | 0,88 | 0,98 | 64,1 | 155 | 0,08 |
| 64 cubi 8³ | 22% | 0,883 | 0,878 | 0,86 | 0,91 | 0,86 | 0,88 | 0,99 | 62,5 | 154 | 0,08 |

Rispetto alle 2 lastre sullo stesso seme: 4 lastre −0,007 e −0,002, 8 cubi −0,013 e −0,006,
64 cubi −0,019 e −0,001. "Picco" è la quota massima della potenza in una riga spettrale, sulle
tracce dei compiti base e memoria. Nessuna oscillazione, nessuna deriva, nessun neurone letto
fermo o morto. EEG 0.

**1. La forma dei moduli conta poco.** Tutte le varianti stanno entro 0,01 dalle 2 lastre.
La memoria breve è la stessa ovunque (S2 0,86, MC300 62–65). La memoria lunga cala appena
(0,93 → 0,91), soprattutto nell'accumulo e nella memoria di lavoro.

**2. Più contatto non aiuta.** Il punteggio scende di poco ma con regolarità, man mano che il
contatto passa dal 4% al 22%. Le 2 lastre restano le migliori. Le differenze però sono vicine
a quelle fra un seme e l'altro, e su un seme i 64 cubi pareggiano. Una lettura possibile, da
verificare: con moduli piccoli la lastra lenta riceve più attività veloce e i suoi ricordi
lunghi si sporcano un po'.

**3. Coerente con la prova 34.** Togliere il contatto costa poco (prova 34) e moltiplicarlo
non rende (questa prova). Il guadagno della baseline 5 viene dalle due popolazioni lette
insieme, non dalla loro disposizione.

## Conseguenze

- La baseline 5 resta a 2 lastre, la forma più semplice e la migliore di quelle provate.
- La disposizione è una manopola poco utile. Le manopole da girare ora sono i geni delle due
  popolazioni e la quota di neuroni veloci: un GA su questi è il passo naturale.
- Le fibre fra i moduli vanno provate solo con compiti di coordinazione, dove un modulo deve
  usare l'informazione dell'altro.

## Rigenerare

```
python moduli.py --contatti          # quota di contatto di ogni variante
python moduli.py moduli 2            # 24 run, ~6 ore sul Pi a 2 processi (riprende da sola)
python grafici.py > risultati.txt    # legge anche i run della prova 32
```
