# Prova 62: scala di difficoltà con tre stimoli (15 dicembre 2026)

**Versione**: registrazione a `35d00a8` (branch `claude/difficolta`, dal branch della prova 61
`claude/combinata`); script e risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. Registrazione 48 minuti, decodifica 10, apprendimenti 131, controlli 10.
**Rete**: baseline 7 a 16³, 3 cubi (semi 0, 1, 2).

## Obiettivo e perché

Le prove 53–61 hanno migliorato la lettura dello strato d'uscita su un compito minuscolo
(due stimoli, 4 sequenze). Le ultime davano differenze di un caso su 54. Il rischio era di
ottimizzare il lettore senza sapere cosa sa fare il cubo.

Domande:
- quanta informazione sulla sequenza c'è davvero negli stati del cubo, compito per compito?
- quanta ne usa la lettura che impara col premio (la lettura di riferimento, prova 59)?

Il divario fra le due risposte dice se il limite è il cubo o il lettore.

## Come

**Stati.** `registra3.py` è `registra.py` della prova 52 con un terzo stimolo:
- stessi pattern A e B (10% dei neuroni ciascuno, ampiezza 0,3 × guadagno), stessi tempi (stimolo 20 cicli + pausa 20);
- 120 cicli per prova, 8 sequenze (AAA … BBB) a caso, 1.500 prove per cubo, 1.000 cicli di
  riscaldamento.

Gli stati occupano 4,4 GB e restano fuori dal repository (sul Pi in `~/dev/AutCell-k62-stati`).

**Otto compiti**, tutti letti negli ultimi 10 cicli del terzo stimolo (risposta X se vero):

| compito | condizione | cosa richiede |
|---|---|---|
| terzo | il terzo è A | lo stimolo presente |
| secondo | il secondo è A | memoria di ~40 cicli |
| primo | il primo è A | memoria di ~80 cicli |
| maggioranza | almeno due A | somma lineare dei tre |
| XOR 2-3 | secondo = terzo | lo XOR delle prove 53–61 |
| XOR 1-3 | primo = terzo | XOR fra il più vecchio e il presente |
| XOR 1-2 | primo = secondo | XOR fra due stimoli passati |
| parità | numero di A dispari | XOR dei tre |

**Decodificatore ideale** (`decodifica.py`): una regressione ridge sull'ingresso che vede la
lettura (Norma(y) e Norma(h), mediati sugli ultimi 10 cicli del terzo stimolo). Si allena sulle
prove 0–999 con le risposte giuste; λ scelto su un blocco di validazione; accuratezza sulle prove
1.000–1.499, mai viste. È un limite superiore per un lettore lineare con quelle feature.

**Lettura a premio** (`difficolta.py`): la lettura di riferimento della prova 59 (cubo ×c +
espansione 1.000, c adattivo con risalita lenta), regola fissa per 1.500 prove, 2 semi d'uscita
per cubo: 8 × 3 × 2 = 48 apprendimenti.

**Controlli** (`controllo_decodifica.py`, cubo 0, solo cubo):
- etichette mescolate fra le prove: l'accuratezza deve tornare al caso;
- separazione delle 8 sequenze negli stati;
- accuratezza del decodificatore con poche prove di allenamento (8 … 1.000). Qui λ è scelto sul
  blocco di prova, quindi i valori sono un po' ottimisti.

Uso: `python registra3.py STATI 0,1,2 1500`, `python decodifica.py STATI difficolta`,
`python difficolta.py STATI difficolta 3`, `python controllo_decodifica.py STATI`, `python grafici.py`
(o tutto in fila con `catena.sh`).

## Risultati

Tabelle complete, anche caso per caso e per sequenza, in `risultati.txt`; figura
`difficolta_sintesi.png`.

![sintesi](difficolta_sintesi.png)

| compito | decodifica, cubo | decodifica, cubo + espansione | lettura a premio: stabili su 6 | prove al 90% (mediana) | ultime 200 |
|---|---|---|---|---|---|
| terzo | 1,00 | 1,00 | 6 | 51 | 1,00 |
| secondo | 1,00 | 1,00 | 6 | 136 | 1,00 |
| primo | 1,00 | 1,00 | 6 | 353 | 0,97 |
| maggioranza | 1,00 | 1,00 | **0** | (353, 3 casi) | 0,63 |
| XOR 2-3 | 1,00 | 1,00 | 6 | 263 | 0,99 |
| XOR 1-3 | 1,00 | 1,00 | 2 | 957 | 0,81 |
| XOR 1-2 | 1,00 | 1,00 | **0** | — | 0,56 |
| parità | 0,93 | 1,00 | **0** | — | 0,53 |

1. **Il cubo tiene tutta la sequenza.** Un lettore lineare ideale ricava dagli stati del solo cubo
   tutti i compiti al 100%, compresi lo XOR fra due stimoli passati e la maggioranza. Fa eccezione
   la parità (93%), che con l'espansione arriva anch'essa al 100%. I controlli tengono:
   - con le etichette mescolate l'accuratezza scende a 0,54, cioè al caso;
   - le 8 sequenze occupano negli stati regioni ben separate: distanza minima fra i centri 29,
     dispersione media delle prove attorno al proprio centro 16;
   - per lo XOR 1-2 bastano 64 prove etichettate per il 95%, 256 per il 99,8%.
2. **La lettura a premio usa solo una parte di questa informazione.** Impara bene quando la
   risposta sta in un segnale forte: lo stimolo presente (51 prove), il secondo (136), lo XOR
   fra secondo e terzo (263). Il primo stimolo da solo arriva, ma più lento (353). Fallisce quando
   deve combinare la traccia vecchia con altro: XOR 1-3 stabile in 2 casi su 6, XOR 1-2 e
   parità al caso.
3. **Non è una questione di lineare o non lineare.** La maggioranza è lineare nei tre stimoli, eppure
   non si impara (0,63). Lo XOR 2-3, non lineare, si impara in 263 prove. Il pannello c mostra dove
   sbaglia la maggioranza: AAB e BBA, giuste solo il 33–39% delle volte. Sono le sequenze in cui lo
   stimolo presente va contro i due passati. La lettura segue lo stimolo presente, che negli stati
   è molto più forte, e le due tracce deboli non riescono a metterlo in minoranza.
4. **Nei compiti che falliscono il cancello del decadimento resta aperto** e c scende a ~0,2
   (contro 0,5 nei compiti riusciti). Il cancello è nato per riconoscere un cambio di regola
   (prova 58). Qui la regola non cambia: si apre perché alcune sequenze sbagliano sempre. In un
   caso della maggioranza (cubo 1 / uscita 1) l'apprendimento crolla alla fine: da ~0,75 a 0,18,
   con 6 sequenze su 8 quasi sempre sbagliate. È un'instabilità della regola d'uscita, non ancora
   capita.

**Perché la lettura a premio resta indietro.** Il decodificatore e la lettura hanno la stessa
informazione: in un compito a due scelte il premio dice anche qual era la risposta giusta.
La differenza è l'algoritmo. La lettura impara per perturbazione dei nodi: prova una piccola
variazione casuale e la tiene se il premio sale. La stima del gradiente così è rumorosa, e il
rumore cresce con il numero di ingressi (5.096 qui). Le direzioni forti, come lo stimolo presente,
emergono presto. Quelle deboli, come la traccia del primo stimolo, restano sotto il rumore per
centinaia o migliaia di prove. È un'interpretazione coerente con i dati, non ancora verificata;
la verifica è il prossimo passo.

## Conseguenza

- **Il collo di bottiglia oggi è la regola d'uscita, non il cubo.** Su questi compiti il cubo
  basta: tiene tre stimoli in memoria e li separa linearmente. Le prove 53–61 hanno migliorato la
  lettura dentro il limite della perturbazione dei nodi.
- **Questa scala non trova il limite del cubo.** Con 8 sequenze e 4.096 neuroni quasi ogni compito
  è separabile. Per misurare la capacità del cubo servono compiti con molte storie diverse:
  sequenze lunghe casuali, memoria a k passi, ingressi continui.
- Prossimi passi possibili:
  1. una lettura online con un'attribuzione del premio migliore, per esempio la regola delta
     sull'uscita scelta (in un compito a due scelte il premio dice quale uscita era giusta). Sugli
     stessi stati dice subito se il divario si chiude;
  2. capire il cancello: se si apre su errori sistematici in un compito fisso, forse peggiora
     invece di aiutare;
  3. compiti più ricchi per trovare il limite del cubo.

## Letteratura

Il confronto fra l'informazione negli stati (decodificatore lineare ideale) e ciò che impara un
lettore è il metodo standard del reservoir computing: capacità di memoria e di calcolo misurate
con regressioni lineari sugli stati (Jaeger 2001; Dambre e colleghi 2012, "information processing
capacity"; a memoria, non ricontrollati). Che la perturbazione dei nodi abbia una varianza che
cresce con il numero di ingressi è noto (Williams 1992, REINFORCE; Werfel, Xie e Seung 2005,
sull'apprendimento per perturbazione dei pesi e dei nodi; a memoria). Riferimenti in
`docs/model.md` §10.
