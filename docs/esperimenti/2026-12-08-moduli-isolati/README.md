# Esperimento 34, "moduli isolati e lettura per modulo" (bRain, fase B), 8–9 dicembre 2026

Versione: `30c646b` per i primi 3 run e `1c81e05` per gli altri 21 (branch `claude/brain-fase-b`).
Fra le due versioni cambia solo la documentazione della prova 33: `isolamento.py` e il modello
sono gli stessi. Il modello è quello delle prove 31–33. Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. Partita alle 17:43 con 3 processi × 1 thread. Alle 18:34 il kernel ha ucciso un
processo per memoria esaurita (3,7 GB, niente swap). Il run perso è stato rifatto, e dalle
19:24 la prova è andata avanti con 2 processi (`riduci.sh`). Fine alle 00:32. 24 run in tutto.
Versione e hardware sono in ogni riga di `isolamento/isolamento.jsonl`.

## Perché

La baseline 5 (prove 31–33) ha due moduli: una lastra veloce, con i geni della rete "breve"
del GA, e una lastra lenta, con quelli della rete "lunga". Batte entrambe le reti pure. Le
due lastre sono collegate: le sinapsi locali e quelle lontane passano il confine. Due domande:

1. **I moduli si aiutano attraverso il confine?** Oppure il guadagno viene solo dal lettore
   che li legge tutti e due?
2. **Che cosa porta ciascun modulo?**

## Impostazione

- **Reti**: moduli 50/50 a 32³, semi 0–1, costruiti come nelle prove 31–33 (`popolazioni.Mista`).
  Tre varianti:
  - **intatti**: la baseline 5;
  - **isolati**: tutte le sinapsi fra un neurone veloce e uno lento, nei due versi, vengono
    azzerate alla nascita. Sono 64.512 su circa 966.000 (6,7%; fra quelle lontane il 24%).
    Con Hebb una sinapsi a 0 resta 0;
  - **taglio casuale** (controllo): si azzera lo stesso numero di sinapsi, ma a caso dentro i
    moduli, con la stessa divisione fra locali e lontane. Separa l'effetto del confine da
    quello di avere meno sinapsi.
- **Lettori**: in ogni run tre lettori sugli stessi stati:
  - quello solito (tutti), che dà la stessa misura delle prove 31–33;
  - altrettanti neuroni presi solo dalla lastra veloce;
  - altrettanti presi solo dalla lastra lenta.
- **Batteria** come le prove 29–33: (S v2 + L)/2. Le sigle sono nel
  [glossario](../../model.md#73-punteggi-glossario-delle-tabelle).
- **Controllo**: con i moduli intatti, il lettore "tutti" deve ridare i numeri della prova 32.

## Risultati

![sintesi](isolamento_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt).

| rete | lettore | (S v2 + L)/2 | S v2 | L | accumulo | mem. lavoro | ritmo |
|---|---|---|---|---|---|---|---|
| **intatti** | tutti | **0,893** | 0,86 | 0,93 | 0,88 | 0,91 | 0,99 |
| intatti | solo veloce | 0,839 | **0,91** | 0,77 | 0,80 | 0,80 | 0,71 |
| intatti | solo lenta | 0,850 | 0,75 | **0,95** | 0,91 | 0,96 | 0,99 |
| isolati | tutti | 0,883 | 0,85 | 0,91 | 0,86 | 0,94 | 0,93 |
| isolati | solo veloce | 0,804 | 0,90 | 0,70 | 0,78 | 0,87 | **0,45** |
| isolati | solo lenta | 0,802 | **0,66** | 0,94 | 0,89 | 0,96 | 0,98 |
| taglio casuale | tutti | 0,878 | 0,83 | 0,92 | 0,87 | 0,93 | 0,98 |
| taglio casuale | solo veloce | 0,814 | 0,87 | 0,76 | 0,80 | 0,84 | 0,65 |
| taglio casuale | solo lenta | 0,821 | 0,70 | 0,94 | 0,89 | 0,95 | 0,98 |

Medie su 2 semi a 32³. Il controllo torna: i moduli intatti con il lettore "tutti" fanno 0,897
e 0,890, come nella prova 32. Nelle tracce la riga spettrale più forte vale il 14% della
potenza: nessuna oscillazione, nessuna deriva, nessun neurone letto fermo o morto. EEG 0.

**1. Il confine conta poco.** Con i moduli isolati il punteggio scende da 0,893 a 0,883
(−0,011 e −0,009 sui due semi). Il taglio casuale dello stesso numero di sinapsi fa perdere
altrettanto: 0,878 (−0,028 e −0,002). Le sinapsi fra i moduli quindi non valgono più delle
altre. Il vantaggio della baseline 5 viene soprattutto dall'avere le due popolazioni nello
stesso cubo, lette insieme. Ci sono però solo 2 semi, e le differenze sono vicine a quelle
fra un seme e l'altro.

**2. Ogni modulo ha il suo mestiere, e il lettore li somma.** Letto da solo, il modulo veloce
ha la memoria breve migliore di tutte (S2 0,91) ma una memoria lunga debole (0,77). Il modulo
lento fa il contrario (S2 0,75, L 0,95). Letti insieme fanno 0,893, molto più di ciascuno da
solo (0,84 e 0,85). Il lettore combina due magazzini con costanti di tempo diverse.

**3. Il confine passa qualcosa.** Isolato, il modulo veloce perde quasi tutto il ritmo
(0,71 → 0,45): il ritmo nel silenzio gli arriva dal modulo lento. Il modulo lento isolato
perde memoria breve (0,75 → 0,66), che gli arriva da quello veloce. Isolati, i lettori dei
singoli moduli perdono 0,03–0,05 su entrambi i semi; con il taglio casuale la perdita è
simile su un seme e minore sull'altro. Nel lettore "tutti" questi scambi si compensano quasi
del tutto, perché ogni modulo porta già da sé quello che l'altro gli passerebbe. Fa eccezione il
ritmo letto su tutta la rete isolata, che su un seme scende a 0,89 (sull'altro resta 0,97).

## Conseguenze

- Il meccanismo della baseline 5 è chiaro: **due magazzini affiancati e un lettore che li
  combina**. Il dialogo fra i moduli c'è (ritmo verso la lastra veloce, memoria breve verso
  quella lenta) ma pesa poco sul punteggio.
- Le fibre fra i moduli hanno quindi poco margine sui compiti di oggi. Servirebbero compiti di
  coordinazione, in cui un modulo deve usare l'informazione dell'altro.
- Seguito diretto: la [prova 35](../2026-12-09-moduli-piccoli/README.md) fa l'opposto e
  moltiplica i contatti con moduli più piccoli e numerosi.

## Rigenerare

```
python isolamento.py --conta                  # conteggio delle sinapsi tagliate
python isolamento.py isolamento 2             # 24 run, ~7 ore sul Pi a 2 processi (riprende da sola)
python grafici.py > risultati.txt
```

`avvia.sh` e `riduci.sh` sono gli script usati per accodare la prova dietro la 33 e per
passare da 3 a 2 processi dopo l'incidente di memoria.
