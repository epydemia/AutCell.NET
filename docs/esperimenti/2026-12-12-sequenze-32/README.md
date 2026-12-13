# Prova 54: sequenze dal premio a 32³ (12 dicembre 2026)

**Versione**: `7621063` (branch `claude/sequenze-32`); `grafici.py` nel commit di questa prova.
**Hardware**: Kaggle, 2 × Tesla T4, JAX 0.11.1, un processo per GPU (`BatchSimulation`, 3 semi
insieme); Python 3.13.16, NumPy 2.1.3, 4 CPU. 68 minuti per 3 cubi su una GPU.
**Rete**: baseline 7 (`configs/baseline7.toml`) a 32³ (32.768 neuroni), semi 0–5.

## Obiettivo e perché

Le prove 50 e 52 sono a 16³ (4.096 neuroni). Con 8 volte più neuroni la traccia del primo stimolo
potrebbe essere più forte, e l'interazione dei due stimoli (XOR) potrebbe prendere una direzione
propria negli stati: in tal caso lo strato d'uscita lineare la troverebbe senza bisogno
dell'espansione (prova 53). È la domanda "la scala aiuta da sola?".

## Come

`sequenze32.py`: lo stesso compito della prova 52 (A o B per 20 cicli, pausa 20, A o B per 20,
pausa 20; stimoli sul 10% dei neuroni, ampiezza 0,3 · gain), stesse sequenze casuali e stessi semi
d'uscita (4000 + 10·cubo + uscita). Il cubo gira sulla GPU; gli stati di ogni prova tornano sulla
CPU e vanno, ciclo per ciclo, a 18 strati d'uscita per cubo (3 varianti × 3 regole × 2 semi
d'uscita) che imparano in parallelo. Siccome l'uscita non agisce sul cubo, è esattamente
l'apprendimento ad anello chiuso (prova 52), senza salvare gli stati. Varianti: "come la prova
50", "normalizza", "normalizza + dopo + R̄ comune" (prova 52). 1.500 prove; alla fine il d′ di
ogni regola lungo la differenza delle medie (ultime 400 prove, cicli 50–60). Il quaderno
`kaggle_sequenze32.ipynb` clona il branch e lancia tutto. Risultati in `kaggle/`.

Stabile = ultime 200 prove ≥ 0,9, come nella prova 53.

## Risultati

Tabelle complete in `risultati.txt`; figura `sequenze32_sintesi.png`.

![sintesi](sequenze32_sintesi.png)

1. **Tutto come a 16³.** Casi stabili e mediana delle prove al 90%:

   | variante | regola | 32³ (12 casi) | 16³ (6 casi, prova 52) |
   |---|---|---|---|
   | come la prova 50 | secondo | 12 / 12 (50) | 6 / 6 (50) |
   | come la prova 50 | primo | 8 / 12 (460) | 4 / 6 (319) |
   | normalizza | secondo | 12 / 12 (50) | 6 / 6 (52) |
   | normalizza | primo | 11 / 12 (143) | 5 / 6 (138) |
   | normalizza + dopo + R̄ comune | primo | 12 / 12 (150) | 6 / 6 (152) |
   | tutte | XOR | 0 / 36 | 0 / 18 |

   Lo XOR resta al caso o, con R̄ comune, a 0,6–0,65 (3 sequenze su 4); un solo caso tocca il 90%
   una volta e ricade.
2. **Il d′ non cresce con la scala.** Secondo stimolo 20–22 (16³: 20–22), primo 1,3–8,5 grezzo e
   3,9–11,6 normalizzato (16³: 2,1–9,5 e 7,3–15,2), XOR 0,17–0,35 (16³: 0,2–0,4). La separabilità
   lungo la differenza delle medie è una proprietà della dinamica, non del numero di neuroni: con
   lo stimolo sul 10% dei neuroni, più neuroni portano più segnale ma anche più fluttuazioni.
   I cubi 0–2 hanno d′ molto simili a 16³ e a 32³ (il cubo 0 è il migliore in tutti e due): hanno
   la stessa sequenza di prove, che sembra contare più della rete.
3. Il cubo è sano: attività 0,326–0,328, tutti i neuroni vivi.

## Conseguenza

La scala da sola non porta né una traccia più forte del primo stimolo né una direzione per lo XOR:
serve la non linearità dello strato di espansione (prova 53), e i compiti di memoria si possono
continuare a studiare a 16³ sul Pi con il banco. L'impianto Kaggle (cubo in batch sulla GPU,
uscite in parallelo sulla CPU) è pronto per i compiti più grandi.

## File

- `sequenze32.py`: l'esperimento; `--tabella` stampa le tabelle;
- `kaggle_sequenze32.ipynb`: il quaderno Kaggle;
- `kaggle/cubi.jsonl` (d′, attività per prova, versione e hardware per cubo), `kaggle/uscite.jsonl`
  (un apprendimento per riga), `kaggle/sequenze32.txt` (il log);
- `grafici.py` → `risultati.txt`, `sequenze32_sintesi.png`.
