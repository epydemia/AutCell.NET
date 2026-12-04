# Esperimento 16, "talamo": una corrente comune lenta, 4 dicembre 2026

Versione: `b197720` (branch `claude/alfa-eterogeneo`, ora in master), backend Numba,
fitness EEG v4 (`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba,
192 run in ~50 minuti. Versione e hardware sono in ogni riga di `talamo/talamo.jsonl`.

## Perché

L'esperimento [15](../2026-12-04-alfa-eterogeneo/README.md) ha dato reti che calcolano
bene con un fondo quasi 1/f, ma con fluttuazioni della media minuscole: senza sincronia un
"elettrodo" non vede niente. Nel cervello la corteccia riceve dal **talamo** un ingresso
condiviso da grandi popolazioni, che è una delle sorgenti principali dell'EEG. Domande:
una corrente comune lenta riporta l'ampiezza? Lo spettro resta da EEG? Quanta memoria
costa?

## Impostazione (`talamo.py`)

Oltre all'ingresso del compito (u bianco nel 20% dei neuroni, ampiezza 0,3 · guadagno),
ogni neurone riceve la stessa corrente k · guadagno · s(t), con s un rumore di
Ornstein-Uhlenbeck (deviazione standard 1, memoria τ cicli).
- Reti: le migliori dell'esperimento 15 con α eterogeneo (g 8 inh 0,65 α 0,1–1; g 6 inh
  0,65 α 0,03–1; g 4 inh 0,5 α 0,03–0,5), i loro controlli omogenei (g 8 e g 6 con α 1) e
  la migliore della prova 14 (g 4 inh 0,65 α 1).
- k = 0, 0,02, 0,05, 0,1, 0,2, 0,5; τ = 1 (quasi bianco: controllo), 20, 100; semi 0 e 1:
  192 run, solo sotto carico (come la prova 14).

**Attenzione**: con τ = 20 e 100 l'ingresso talamico **da solo** prende già 0,85 di EEG
v4 (la sua parte 1/f² cade nella banda misurata). Per questo si misura anche la **copia
del talamo**: r² dell'attività media spiegata linearmente da s(t), …, s(t − 30). Vicino a
1 vuol dire che lo spettro dell'"elettrodo" è quello dell'ingresso, non della rete.

## Risultati

![sintesi](talamo_sintesi.png)

Una selezione (media dei 2 semi; tabella completa stampata da `grafici.py`):

| rete | τ | k | prestazione | MC | CV | EEG v4 | copia del talamo |
|---|---|---|---|---|---|---|---|
| g 4 inh 0,65 α 1 (migliore prova 14) | — | 0 | 0,87 | 27,0 | 0,007 | 0 | 0 |
| | 20 | 0,02 | **0,86** | **25,9** | 0,013 | **0,87** | 0,69 |
| | 20 | 0,05 | 0,81 | 23,9 | 0,027 | 0,93 | 0,91 |
| | 20 | 0,2 | 0,53 | 15,4 | 0,103 | 1,00 | 0,98 |
| | 1 | 0,05 | 0,79 | 23,3 | 0,047 | 0 | 0,97 |
| g 8 inh 0,65 α 0,1–1 | — | 0 | 0,66 | 18,3 | 0,003 | 0 | 0 |
| | 20 | 0,02 | 0,60 | 16,8 | 0,018 | 0,90 | 0,95 |
| | 1 | 0,05 | 0,55 | 15,2 | 0,039 | 0,16 | 0,99 |
| g 6 inh 0,65 α 0,03–1 | 1 | 0,02 | 0,48 | 12,5 | 0,009 | 0,44 | 0,98 |
| g 8 inh 0,65 α 1 (omogeneo, caotico) | 20 | 0,2 | 0,16 | 5,9 | 0,209 | 0,18 | 0,71 |

1. **Il talamo riporta l'ampiezza**: il CV sale con k da 0,0002–0,007 a 0,01–0,6.
2. **Con un talamo debole e lento la rete migliore ha insieme EEG da 0,8–0,9 e quasi tutta
   la sua memoria**: g 4 inh 0,65 α 1, k 0,02, τ 20: EEG 0,87, prestazione 0,86, MC 26
   (senza talamo 0,87 e 27). È la prima volta che EEG v4 alto e prestazione alta
   convivono. Il costo cresce con k: la prestazione cala quasi linearmente (k 0,2: 0,53).
3. **Ma lo spettro "da EEG" è soprattutto quello dell'ingresso.** La copia del talamo è
   0,46–0,98 (mediana 0,97 con τ 20). Nel grafico delle tracce il fondo dell'attività
   coincide con quello del talamo; la rete aggiunge solo il suo **picco di risonanza** a
   ~0,22 cicli⁻¹. È una struttura da EEG vero (un ritmo sopra un fondo), ma il fondo non
   lo fa la rete.
4. **Il controllo con talamo quasi bianco (τ 1)** dice cosa fa la rete da sola: le reti
   omogenee restano a EEG 0 (spettro piatto); quelle con **α eterogeneo** filtrano
   l'ingresso e ne fanno uno spettro che scende (β 0,5–0,9, EEG 0,15–0,44). L'α eterogeneo
   contribuisce quindi una parte del fondo 1/f, non tutto.
5. Le reti omogenee caotiche (g 6, g 8 con α 1) copiano meno il talamo (0,1–0,7) ma hanno
   EEG basso e prestazioni basse: il caos mescola l'ingresso comune senza dargli una
   forma da EEG.
6. λ sotto carico non cambia con il talamo: la rete migliore resta al bordo (±0,01).

![tracce](talamo_tracce.png)

## Conclusioni

1. **Sincronia e memoria possono convivere se la sincronia arriva da fuori ed è debole.**
   L'ingresso comune occupa **una** direzione dello spazio degli stati (tutti i neuroni
   insieme); la memoria usa le altre migliaia. Un talamo debole (k 0,02–0,05) dà ampiezza e
   un segnale globale da EEG quasi gratis (−1 / −6% di prestazione). È coerente con
   l'ipotesi "sincronia contro diversità": il problema era la sincronia **generata dalla
   rete** (grandi fluttuazioni collettive caotiche), che sovrascrive lo stato.
2. Biologicamente è plausibile: gran parte dell'EEG riflette ingressi talamo-corticali
   condivisi e ritmi generati dal circuito talamo-corticale, non solo dinamica locale.
3. Ma con questa impostazione **l'EEG dice poco sulla rete**: il fondo 1/f è dell'ingresso
   (che abbiamo scelto noi), la rete aggiunge un ritmo. Un risultato più forte sarebbe un
   ingresso comune **senza** struttura 1/f (τ 1) da cui la rete tira fuori un fondo 1/f:
   l'α eterogeneo ci va vicino (β 0,5–0,9) ma non basta.

## Idee per il seguito

- **GA sulle prestazioni** con geni α_min, α_max, guadagno, inibizione e un talamo quasi
  bianco (τ 1) di ampiezza fissa piccola, registrando EEG v4, β, CV e copia del talamo
  sotto carico. Così l'unico modo di avere un fondo 1/f è farlo con la rete.
- Un talamo con un ritmo (per esempio alfa) invece che rumore: è il caso biologico dei
  fusi e dell'alfa, e permette di vedere se la rete lo trasmette o lo trasforma.

## File

- `talamo.py`: l'esperimento; `grafici.py`: statistiche, copia del talamo e grafici
  (`talamo_sintesi.png`, `talamo_tracce.png`).
- `talamo/talamo.jsonl` (un run per riga), `talamo/tracce.npz` (attività media dei
  neuroni senza ingresso del compito, ultimi 5.000 cicli); `talamo.log` (locale). Le
  eccezioni `FileNotFoundError` in fondo al log vengono dalla chiusura dei processi
  (pulizia dei semafori di multiprocessing) e non toccano i dati.
