# Prova 52: direzioni deboli (11 dicembre 2026)

**Versione**: `3a76c3f` (branch `claude/uscita-centrata`); `anello.py`, `dprime.py` e `grafici.py`
sono nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1.
**Rete**: baseline 7 (`configs/baseline7.toml`) a 16³; controllo sulla baseline 6.

## Obiettivo e perché

Nella prova 50 lo strato d'uscita (`RewardOutput`, model.md §4.8) imparava la risposta al secondo
stimolo di una coppia, ma non quella al primo né lo XOR, anche se un lettore lineare ottimo sugli
stessi stati le separava tutte. La diagnosi: le correzioni di W sono proporzionali agli stati del
cubo, dominati dallo stimolo presente, e le direzioni deboli (la traccia del primo stimolo, la loro
interazione) non vengono trovate. Qui si provano tre rimedi, da soli e insieme:

- **normalizza** (nuovo, `RewardOutput(normalizza=True)`): ogni componente dell'ingresso (già
  centrato, x = y − ȳ) è divisa per la sua deviazione standard mobile, v ← v + (x² − v)/τ_x,
  x ← x/√(v + 10⁻⁴). I neuroni che variano poco pesano quanto quelli che variano molto, e la
  perturbazione dei nodi esplora le direzioni deboli con lo stesso passo. È un adattamento del
  guadagno locale, per neurone;
- **dopo**: la decisione nei 10 cicli subito dopo la fine del secondo stimolo, quando lo stimolo
  presente non copre più tutto, invece che negli ultimi 10 cicli del secondo stimolo;
- **R̄ comune**: una sola media del premio per tutte le sequenze invece di una per sequenza;
- e, come controllo, normalizza senza il decadimento su errore della prova 48.

## Come: il banco

Lo strato d'uscita non agisce sul cubo, quindi il suo apprendimento è una funzione dei soli stati
del cubo. Invece di 30 minuti per run sul Pi:

1. `registra.py` registra ciclo per ciclo l'attività del cubo durante il compito della prova 50
   (A o B per 20 cicli, pausa 20, A o B per 20, pausa 20; stessi stimoli e sequenze casuali), per
   1.500 prove e 3 cubi (semi 0–2): 3 × 983 MB in float16, non nel repository (`stati/`, `stati6/`);
2. `banco.py` rigioca `RewardOutput` sugli stati registrati, con 2 semi d'uscita per cubo
   (4000 + 10·cubo + uscita): 8 varianti × 3 regole × 6 = 144 apprendimenti in un'ora;
3. due controlli che il banco misuri davvero l'apprendimento ad anello chiuso:
   - **baseline 6** (`registra.py stati6 0,1,2 1500 baseline6`): il banco deve ridare la prova 50;
   - **anello chiuso** (`anello.py`): la variante scelta con l'uscita viva, ciclo per ciclo, con
     gli stessi semi del banco.

`dprime.py` misura il d′ di ogni regola lungo la differenza delle medie delle due classi (ultime
400 prove, cicli 50–60), sugli stati grezzi e normalizzati per neurone, come il lettore della
prova 50.

## Risultati

Tabelle complete in `risultati.txt`; figura `direzioni_deboli_sintesi.png`.

![sintesi](direzioni_deboli_sintesi.png)

1. **Il banco è fedele.** Ad anello chiuso, normalizza sulla regola del primo stimolo dà sui tre
   cubi le stesse accuratezze del banco blocco per blocco, e lo stesso punto al 90% (115, 177,
   136 prove). Sulla baseline 6 il banco ridà la prova 50: regola del primo stimolo 0 su 6.
2. **La regola del primo stimolo ora si impara.** Prove al 90% su 6 casi, mediana:

   | variante | baseline 6 | baseline 7 |
   |---|---|---|
   | come la prova 50 | 0 / 6 | 6 / 6 (319; una a 1.399) |
   | normalizza | 4 / 6 (491) | **6 / 6 (138; max 177)** |
   | dopo | 2 / 6 (599) | 6 / 6 (164) |
   | normalizza + dopo + R̄ comune | 6 / 6 (376) | 6 / 6 (152) |

   Due effetti che si sommano: la **baseline 7** (normalizzazione dei pesi e k 1,12) tiene la
   traccia del primo stimolo più in vista negli stati (d′ grezzo 2,1–9,5 contro 0,6–3,4), e
   **normalizza** la rende visibile alla regola d'uscita (d′ 2–7 volte più alto su entrambe le
   reti). La decisione dopo lo stimolo aiuta quasi quanto normalizza; combinarli non aggiunge
   altro sulla baseline 7. R̄ comune da solo peggiora (4 su 6).
3. **La regola del secondo stimolo** resta facile: 6 su 6 in 50–60 prove con tutte le varianti.
4. **Lo XOR non si impara con nessuna variante** (0 su 6, ultime 200 prove 0,49–0,65). Il d′
   dell'interazione lungo la differenza delle medie è 0,2–0,7 su entrambe le reti. Lo schema per
   sequenza a fine run lo spiega:
   - con R̄ per sequenza l'uscita resta vicino al caso, oscillando;
   - con R̄ comune, o senza decadimento, si ferma su **3 sequenze giuste su 4**, con la quarta
     sempre sbagliata. È il massimo per una lettura lineare quando l'interazione non ha una
     direzione propria: un iperpiano separa sempre 3 dei 4 punti dello XOR.
5. Un caso (cubo 2, uscita 1) perde il 90% verso la prova 1.450 in quasi tutte le varianti:
   sono gli stessi stati, quindi è un cambiamento del cubo, non dell'uscita. Riprende in poche
   decine di prove.

## Decisione

- `normalizza` resta un'opzione di `RewardOutput`, spenta per default per non cambiare le prove
  vecchie; **per i compiti nuovi si usa accesa**: è la variante più veloce e più regolare sulla
  baseline 7, e da sola aggiusta metà del problema anche sulla baseline 6.
- Il banco (registra una volta, rigioca molte varianti) diventa il metodo per lo strato d'uscita:
  144 apprendimenti in un'ora invece di 72 ore di Pi.
- Lo XOR richiede qualcosa di non lineare fra cubo e uscita. Prossimo (prova 53, sul banco): uno
  strato di espansione fisso (proiezione casuale con soglia, come le cellule dei granuli del
  cervelletto) prima di `RewardOutput`, oppure stati del cubo più non lineari.

## File

- `registra.py`, `banco.py`, `anello.py`, `dprime.py`, `grafici.py`;
- `banco/banco.jsonl` (baseline 7), `banco6/banco.jsonl` (baseline 6), `anello/anello.jsonl`;
- `dprime7.txt`, `dprime6.txt`, `risultati.txt`, `direzioni_deboli_sintesi.png`.
