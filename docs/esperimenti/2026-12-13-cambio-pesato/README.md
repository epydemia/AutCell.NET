# Prova 57: cambio di regola con la lettura pesata (13 dicembre 2026)

**Versione**: `a9de8f6` (branch `claude/cambio-pesato`, da master `d6397d3`, merge della prova 56);
`cambio_pesato.py`, `grafici.py` e i risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. 48 minuti.
**Rete**: baseline 7 a 16³; gli stati del cubo sono quelli registrati nella prova 52 (banco).

## Obiettivo e perché

La prova 56 ha trovato la lettura migliore con la regola fissa: z = [c · y_norm, h_norm], gli
stati del cubo pesati da c affiancati alle uscite dell'espansione (c = 0,5: primo stimolo in 125
prove, XOR in 240; c = 0,25: 159 e 158). Ha anche mostrato che, quando la regola cambia, la sola
espansione si riadatta (XOR come terza regola 6 su 6), mentre il cubo da solo e la lettura
combinata con c = 1 lo XOR non lo imparano mai.

Domanda: la lettura pesata resta flessibile quando la regola cambia durante il run? Una lettura
che va bene solo con una regola fissa non serve a un agente che deve riadattarsi.

## Come

`cambio_pesato.py` è `../2026-12-13-cambio-regola/cambio.py` con la lettura di
`../2026-12-13-cambio-regola/unione.py`. Il meccanismo (classe `Norma`, peso c, perché serve) è
descritto nel README della prova 56 e in `docs/model.md` §4.8.

- Stati della prova 52: 3 cubi × 1.500 prove, sequenze AA/AB/BA/BB.
- La regola cambia ogni 500 prove, nei due ordini della prova 56: primo → XOR → secondo e
  secondo → primo → XOR.
- c = 0,5 e 0,25; 2 semi d'uscita per cubo: 2 ordini × 2 pesi × 6 = 24 apprendimenti.
- Tutto il resto come nella 56: decisione negli ultimi 10 cicli del secondo stimolo, R̄ per
  sequenza non azzerata al cambio, decadimento su errore (λ 0,1 se R̄ ≤ −0,8), stessi semi
  dell'uscita (4000 + 10·cubo + uscita) e dell'espansione (5000 + …). Il confronto con le letture
  della prova 56 è quindi caso per caso.
- Per ogni segmento: prove al 90% (media mobile su 50) dopo il cambio, accuratezza delle ultime
  100 prove; stabile = ultime 100 ≥ 0,9.

Uso: `python cambio_pesato.py CARTELLA_STATI cambio 3`, poi `python grafici.py`.

## Risultati

Tabelle complete in `risultati.txt`; figura `cambio_pesato_sintesi.png` (curve medie, a
tratteggio le tre letture della prova 56).

![sintesi](cambio_pesato_sintesi.png)

Casi che toccano il 90% / casi stabili, su 6; tra parentesi la mediana delle prove al 90% dopo il
cambio.

| ordine | regola | cubo (56) | espansione (56) | c = 1 (56) | c = 0,5 | c = 0,25 |
|---|---|---|---|---|---|---|
| primo → XOR → secondo | primo | 6/6 (138) | 6/4 (259) | 6/6 (133) | 6/6 (125) | 6/5 (159) |
| | XOR | 0/0 | 4/2 (441) | 0/0 | 1/0 (306) | 3/2 (440) |
| | secondo | 6/6 (56) | 6/6 (88) | 6/6 (96) | 6/6 (53) | 6/6 (77) |
| secondo → primo → XOR | secondo | 6/6 (52) | 6/6 (116) | 6/6 (51) | 6/6 (51) | 6/6 (51) |
| | primo | 4/4 (183) | 5/4 (329) | 4/4 (103) | 5/5 (164) | 5/5 (324) |
| | XOR | 0/0 | 6/6 (265) | 0/0 | 0/0 | 6/5 (375) |

1. **Con c = 0,5 lo XOR si perde quando la regola cambia.** Come seconda regola 1 caso su 6 tocca
   il 90% e nessuno lo tiene; come terza 0 su 6, accuratezza finale 0,65. Con la regola fissa la
   stessa lettura lo imparava in 240 prove.
2. **Con c = 0,25 la lettura resta quasi flessibile quanto l'espansione da sola.** XOR come terza
   regola 6 su 6 (5 stabili) in 375 prove contro 265; come seconda 3 su 6 contro 4 su 6.
3. **Le regole lineari restano rapide.** Il secondo stimolo dopo un cambio in 53–77 prove (cubo
   56, espansione 88); il primo stimolo come prima regola in 125–159. Il primo dopo il secondo
   con c = 0,25 è lento come con l'espansione (324 contro 329).
4. **Il cambio verso lo XOR è il punto debole di tutte le letture**: anche la sola espansione,
   dopo 500 prove di primo stimolo, lo impara in 4 casi su 6. Nei segmenti XOR il cancello del
   decadimento resta aperto il 10% delle prove con c = 0,5 (6–8% con 0,25).

Perché il peso conta di più quando la regola cambia: dopo il cambio la parte del cubo porta ancora
la soluzione lineare della regola precedente e la sua quota di |x|² (50% con c = 0,5, 21% con
0,25) continua a entrare nella traccia di eleggibilità. Con la regola fissa l'uscita parte da
pesi nulli e l'espansione prende il sopravvento; dopo un cambio deve prima disfare i pesi sul cubo,
che per lo XOR non servono, e il decadimento su errore li riduce solo nelle sequenze che sbagliano.
È un'interpretazione: la prova non misura separatamente i pesi delle due parti.

## Conseguenza

- Fra le letture provate, cubo ×0,25 + espansione è il compromesso migliore: con la regola fissa
  è la più rapida sullo XOR (158 prove) e resta flessibile quando la regola cambia. c = 0,5 va
  bene solo se la regola non cambia.
- Il prezzo della flessibilità: lo XOR dopo un cambio richiede 300–450 prove, il primo stimolo
  dopo il secondo ~320.
- Possibili rimedi, da provare se il cambio di regola diventa importante: c più piccolo
  (0,1), decadimento più forte o esteso a tutte le sequenze quando R̄ crolla, oppure c che si
  adatta (alto finché la regola lineare funziona, basso quando gli errori restano).

## Letteratura

Il compromesso fra rapidità e flessibilità al cambio di regola è un tema noto (perdita di
plasticità: Dohare e colleghi, Nature 2024). Il risultato specifico, cioè che la parte lineare
della lettura frena il passaggio allo XOR, dipende dalla nostra lettura combinata e non ha un
precedente diretto che conosciamo. Riferimenti in `docs/model.md` §10.
