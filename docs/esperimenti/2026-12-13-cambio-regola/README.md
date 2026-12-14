# Prova 56: cambio di regola e lettura "cubo + espansione" (13 dicembre 2026)

**Versione**: `cfce769` (branch `claude/cambio-regola`: `cambio.py`, `dimensione.py`), `unione.py`
e i risultati in `5a85d5c`; `grafici.py` nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1.
**Rete**: baseline 7 a 16³; gli stati del cubo sono quelli registrati nella prova 52 (banco).

## Obiettivo e perché

La prova 53 ha mostrato che uno strato di espansione fisso fra cubo e uscita fa imparare lo XOR,
ma rallenta di due volte le regole che il cubo già separa linearmente. Tre domande, tutte sul
banco della prova 52 (stessi stati, stessi semi):

1. **Cambio di regola.** Le prove 45–48 hanno reso l'uscita capace di cambiare regola (decadimento
   su errore). Con l'espansione resta flessibile? La regola cambia ogni 500 prove, in due ordini:
   primo → XOR → secondo e secondo → primo → XOR; tre letture: cubo, espansione, cubo + espansione.
2. **Dimensione.** Quanto può essere piccola l'espansione? XOR con 250 e 500 unità.
3. **Lettura "cubo + espansione"**, nata per la prova 55: avere insieme la rapidità della lettura
   lineare e lo XOR. Nella parte 1 non impara lo XOR; la parte 3 ne cerca il motivo e il rimedio.

## Il meccanismo nuovo: lettura "cubo ×c + espansione"

L'uscita riceve z = [c · y_norm, h_norm]: gli stati del cubo e le uscite dell'espansione, ciascuna
componente centrata e divisa per la sua deviazione standard mobile (τ 1.000, la regola di
`normalizza`), con la parte del cubo moltiplicata per un peso c; poi `RewardOutput(normalizza=False)`.
La normalizzazione è nello script (`unione.py`, classe `Norma`), non nella libreria.

Perché il peso: il passo di `RewardOutput` è η · M · e / s, con s la media di |x|² (model.md §4.8),
cioè la potenza totale dell'ingresso. Con c = 1 i 4.096 ingressi del cubo hanno la stessa varianza
delle 1.000 unità dell'espansione e portano l'80% di |x|². Il passo sulle direzioni dell'espansione
diventa ~5 volte più piccolo che con l'espansione da sola, e nella traccia il rumore delle
componenti del cubo copre il segnale dello XOR. Con c < 1 l'espansione prende una quota maggiore
della potenza (50% con c = 0,5, 79% con 0,25), e ciascuna parte fa il suo lavoro: il cubo dà
direttamente la direzione lineare del primo stimolo, l'espansione l'interazione per lo XOR.

## Come

- `cambio.py`: 2 ordini × 3 letture × 3 cubi × 2 semi d'uscita = 36 apprendimenti di 1.500 prove.
  R̄ per sequenza non viene azzerata al cambio: è lei che se ne accorge e apre il cancello del
  decadimento (λ 0,1 se R̄ ≤ −0,8, prova 48). Per ogni segmento: prove al 90% dopo il cambio,
  accuratezza delle ultime 100.
- `dimensione.py`: le configurazioni N 250 e N 500 (f 20%, fan_in 32) aggiunte a `espansione.py`
  della prova 53; XOR, 12 apprendimenti.
- `unione.py`: regola fissa (XOR con c = 1, 0,5, 0,25; primo stimolo con c = 0,5 e 0,25), 30
  apprendimenti, più la quota di |x|² dell'espansione.
- Controllo: il primo segmento della lettura "cubo" (cubo 0, uscita 0) tocca il 90% a 115 prove,
  come nella prova 52.

Circa 4 ore sul Pi in tutto. Stabile = ultime 200 prove (ultime 100 per i segmenti) ≥ 0,9.

## Risultati

Tabelle complete in `risultati.txt`; figura `cambio_regola_sintesi.png`.

![sintesi](cambio_regola_sintesi.png)

1. **L'espansione resta flessibile.** Dopo ogni cambio riprende: XOR come terza regola 6 su 6
   (mediana 265 prove), come seconda 4 su 6 entro le 500 prove (441), le regole facili sempre.
   Il cubo da solo cambia fra le regole facili ma lo XOR mai. Con un cambio dal secondo al primo
   stimolo il cubo da solo è più lento che partendo da zero (4 su 6, 183 prove), segno che la
   vecchia soluzione pesa ancora.
2. **500 unità bastano.** XOR con 250 unità 5 su 6 (311 prove), con 500 6 su 6 (345), con 1.000 6
   su 6 (286, prova 53). d′ dello XOR 4,7, 4,7 e 5,3.
3. **Con c = 1 la lettura combinata non impara lo XOR** (1 su 6 a regola fissa, 0 su 12 nei
   cambi), mentre sulle regole facili è veloce come il cubo.
4. **Con il peso giusto è la migliore lettura trovata finora.** A regola fissa, prove al 90%
   (mediana; 6 casi su 6 stabili in tutti i casi pesati):

   | lettura | primo stimolo | XOR |
   |---|---|---|
   | cubo da solo (prova 52) | 138 | mai |
   | espansione da sola (prova 53) | 259 | 286 |
   | cubo ×1 + espansione | 133 (primo segmento della parte 1) | 1 su 6 |
   | **cubo ×0,5 + espansione** | **125** | **240** |
   | **cubo ×0,25 + espansione** | **159** | **158** |

   La spiegazione della potenza dell'ingresso è confermata: lo XOR migliora man mano che la quota
   dell'espansione cresce (21% → 50% → 79%), e il primo stimolo resta rapido finché il cubo ne ha
   abbastanza.

## Conseguenza

La lettura consigliata è ora **cubo ×0,25–0,5 + espansione** (500–1.000 unità, f 20%): impara la
regola lineare alla velocità del cubo e lo XOR quasi due volte più in fretta dell'espansione da
sola. Regola generale: quando si affiancano ingressi di natura diversa davanti a `RewardOutput`,
bisogna bilanciarne la potenza. La prova 55 (Kaggle) è stata aggiornata per usare c = 0,5 e 0,25.
Prossimo: il cambio di regola con la lettura pesata, e compiti con pause più lunghe (prova 55).

## File

- `cambio.py`, `dimensione.py`, `unione.py`: le tre parti; `--tabella` stampa le tabelle;
- `lancia.sh`: parti 1 e 2 in fila;
- `cambio/cambio.jsonl` (con le decisioni prova per prova), `dimensione/espansione.jsonl`,
  `unione/unione.jsonl`;
- `grafici.py` → `risultati.txt`, `cambio_regola_sintesi.png`.

## Letteratura

Che uno strato casuale, sparso e non lineare renda separabile ciò che una lettura lineare non
separa è un risultato classico: Cover (1965), il cervelletto di Marr (1969) e Albus (1971), le
feature casuali di Rahimi e Recht (2007); pochi ingressi per unità bastano (Litwin-Kumar e colleghi,
2017). Anche il bilanciamento della lettura combinata non è nuovo. Quando il passo è diviso per la
potenza dell'ingresso, come nell'NLMS (Nagumo e Noda, 1967), ingressi affiancati di scala diversa
vanno riscalati. Qui lo abbiamo ritrovato da un fallimento (c = 1). Di nostro c'è il contesto: una
lettura a tre fattori con il solo premio, sopra un cubo che si auto-organizza. Riferimenti completi
in `docs/model.md` §10.
