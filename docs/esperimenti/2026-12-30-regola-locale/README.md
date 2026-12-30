# Prova 63: lettura con errore locale (30 dicembre 2026)

**Versione**: `f55aaa1` (branch `claude/regola-locale`), dal branch della prova 62 `claude/difficolta`
(`f663c10`); gli stati sono quelli registrati nella prova 62 (`registra3.py` a `35d00a8`). Script e
risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. Feature 15 minuti, apprendimenti 2 minuti.
**Rete**: baseline 7 a 16³, 3 cubi (semi 0, 1, 2), stati della prova 62.

## Obiettivo e perché

La prova 62 ha separato le due cose:
- il cubo contiene tutti gli otto compiti a tre stimoli: un decodificatore lineare ideale li legge
  al 100%;
- la lettura a premio della prova 59 ne impara solo cinque. Impara per perturbazione dei nodi:
  prova una variazione casuale e la tiene se il premio sale.

Domanda: con una regola d'uscita che usa un errore locale, cioè la differenza fra ciò che l'unità
fa e ciò che avrebbe dovuto fare, il divario si chiude?

È anche il passo 0 della [proposta del 30 dicembre](../../proposte/2026-12-30-idee-francesco.md):
le prove successive cambiano il cubo e servono di una lettura che mostri davvero che cosa cambia.

## Il meccanismo nuovo: errore locale da premio e scelta

**Perché.** Nelle piramidali della corteccia l'ingresso dal basso arriva sui dendriti basali e
quello dall'alto (contesto, insegnante) sui dendriti apicali. La differenza fra i due compartimenti
è un errore locale che guida la plasticità di ogni sinapsi senza retropropagazione (Urbanczik e
Senn 2014; review di Hu, Glatz e Palmer 2026, segnalata da Francesco Biancheri). In forma a
frequenze questa regola si riduce alla regola delta.

Il problema è da dove viene l'insegnante, perché l'ambiente dà solo il premio. In un compito a due
scelte il premio basta: se la scelta era giusta l'insegnante è la scelta, se era sbagliata è
l'altra uscita. Non serve alcuna informazione in più rispetto alla lettura a premio.

**Come funziona** (`regola_locale.py`), a ogni prova:
- `z`: l'ingresso della lettura mediato sulla finestra di decisione (gli ultimi 10 cicli del terzo
  stimolo). È `[Norma(y), Norma(h)]` più una costante 1: le stesse feature del decodificatore della
  prova 62, con l'espansione di 1.000 unità e lo stesso seme della lettura a premio
  (5000 + 10·cubo + uscita);
- `u = W z`: l'attività "basale" delle due unità d'uscita. La scelta è l'unità con `u` più grande;
- `R = +1` se la scelta è giusta, `−1` se no;
- l'insegnante "apicale" `t`: l'unità scelta riceve `t = R`, l'altra `t = −R`;
- `ΔW = η (t − u) zᵀ / (|z|² + 1)`, la regola delta normalizzata (NLMS). `W` parte da zero.

Varianti:
- **delta**: aggiorna a ogni prova;
- **errori**: aggiorna solo quando `R = −1`, come se il premio negativo aprisse la plasticità
  (un terzo fattore);
- **delta, cubo**: la regola delta con le sole feature del cubo, senza espansione.

**Controllo**: le etichette mescolate. La risposta giusta di ogni prova viene presa da un'altra prova
a caso, e l'accuratezza deve restare al caso.

**Scelta di η**:
- η è stato provato in {0,02; 0,1; 0,5}. Il migliore della regola delta era 0,5, al bordo, quindi
  ho aggiunto 1 e rifatto la corsa; le feature erano già calcolate.
- Nel confronto c'è per ogni variante un solo η per tutti i compiti: quello con la media migliore
  delle ultime 200 prove.
- All'inizio il criterio era la mediana sugli otto compiti, ma con molti compiti a 1,00 sceglieva
  0,5 anche se 1 era uguale o migliore in ogni compito.
- Tutti i valori sono in `risultati.txt`.

8 compiti × 3 cubi × 2 semi d'uscita, per 3 varianti e 4 valori di η, più il controllo.

Uso: `python regola_locale.py STATI regola_locale 3`, poi `python grafici.py`. Le feature vengono
salvate accanto agli stati (`feat_s{cubo}_u{uscita}.npy`, fuori dal repository).

## Risultati

Tabelle complete in `risultati.txt`; figura `regola_locale_sintesi.png`.

![sintesi](regola_locale_sintesi.png)

Casi stabili (ultime 200 ≥ 0,9) su 6, tra parentesi la mediana delle prove al 90%, poi la media
delle ultime 200:

| compito | decodifica ideale (62) | premio (62) | delta (η 1) | errori (η 1) | delta, solo cubo (η 0,5) | mescolate |
|---|---|---|---|---|---|---|
| terzo | 1,00 | 6 (51) 1,00 | 6 (50) 1,00 | 6 (50) 1,00 | 6 (50) 1,00 | 0,53 |
| secondo | 1,00 | 6 (136) 1,00 | 6 (50) 1,00 | 6 (57) 1,00 | 6 (51) 1,00 | 0,51 |
| primo | 1,00 | 6 (353) 0,97 | 6 (75) 1,00 | 6 (91) 1,00 | 6 (101) 1,00 | 0,50 |
| maggioranza | 1,00 | **0** (353) 0,63 | **6** (118) 1,00 | 6 (107) 0,99 | 6 (151) 0,94 | 0,49 |
| XOR 2-3 | 1,00 | 6 (263) 0,99 | 6 (85) 1,00 | 6 (103) 1,00 | 0 (1288) 0,82 | 0,52 |
| XOR 1-3 | 1,00 | **2** (957) 0,81 | **6** (247) 1,00 | 6 (214) 0,98 | 0 (—) 0,58 | 0,48 |
| XOR 1-2 | 1,00 | **0** (—) 0,56 | **6** (491) 0,99 | 6 (540) 0,95 | 0 (1110) 0,74 | 0,52 |
| parità | 1,00 | **0** (—) 0,53 | **5** (982) 0,94 | 1 (884) 0,89 | 0 (—) 0,54 | 0,51 |

1. **Con l'errore locale la lettura impara quasi tutto quello che il cubo sa.**
   - Casi stabili: 47 su 48 contro 26 della lettura a premio.
   - Maggioranza, XOR 1-3 e XOR 1-2 passano da 0–2 casi stabili a 6 su 6.
   - La parità passa da 0,53 a 0,94 (5 su 6).
   - Anche i compiti che la lettura a premio sapeva fare si imparano 2–5 volte più in fretta: il
     primo stimolo in 75 prove invece di 353, lo XOR 2-3 in 85 invece di 263.
2. **Gli errori sistematici della prova 62 spariscono.** Nella 62 la maggioranza sbagliava AAB e
   BBA (33–39%), dove lo stimolo presente va contro le due tracce vecchie. Con la regola delta
   tutte le sequenze sono al 100%; nella parità la più difficile è BBA (0,85, pannello d). La
   regola delta corregge ogni peso in proporzione all'errore, quindi anche le direzioni deboli
   negli stati, come le tracce vecchie, ricevono il loro segnale. La perturbazione dei nodi le
   lasciava sotto il rumore.
3. **Le tracce sono stabili.**
   - Nei compiti riusciti, una volta al 90%, le curve dei singoli casi restano fra 0,94 e 1.
   - Non c'è nessun crollo come quello della maggioranza nella prova 62.
   - La parità sale ancora alla fine (per esempio cubo 0 / uscita 0: 0,74 → 0,94 negli ultimi 500).
     Con più prove probabilmente arriverebbe anche il sesto caso, ma qui non è misurato.
4. **"Solo sugli errori" va quasi altrettanto bene** e dipende pochissimo da η: con η da 0,02 a 1
   cambia poco (per esempio XOR 1-2 da 0,93 a 0,95). La parità resta più debole (1 su 6, 0,89).
5. **Senza espansione gli XOR non si imparano online.** Con le sole feature del cubo vanno bene i
   compiti lineari, ma gli XOR restano a 0,58–0,82, anche se il decodificatore ideale li legge dal
   solo cubo al 100%. Il decodificatore ha 1.000 prove etichettate e una soluzione esatta; online,
   con 4.096 feature, le combinazioni non lineari servono già pronte nell'espansione.
6. **Il controllo tiene**: con le etichette mescolate l'accuratezza resta fra 0,48 e 0,53 in tutti
   i compiti e per tutti gli η.

**Limiti.**
- I due semi d'uscita cambiano solo l'espansione: la regola parte da W = 0 ed è deterministica.
  Per questo i due casi di uno stesso cubo sono spesso molto simili; i casi davvero indipendenti
  sono i 3 cubi.
- L'insegnante si ricava dal premio solo con due scelte. Con più uscite il premio negativo dice che
  la scelta era sbagliata ma non quale era giusta. Lì servirebbe la variante "errori" con un
  insegnante parziale (abbassare solo l'uscita scelta), non provata qui.
- η = 1 è anch'esso al bordo dei valori provati. Per la regola NLMS η deve stare sotto 2;
  valori fra 1 e 2 non sono stati provati.

## Conseguenza

- **La lettura di riferimento d'ora in poi è la regola delta con l'espansione** (η 1). Le prove 53–61
  avevano migliorato la lettura dentro il limite della perturbazione dei nodi; il limite era
  la regola stessa.
- Per le prove che cambiano il cubo (la [proposta del 30 dicembre](../../proposte/2026-12-30-idee-francesco.md))
  ora c'è una lettura online che arriva quasi al decodificatore ideale. Una differenza fra due cubi
  si vedrà nella lettura, non solo nel decodificatore.
- Su questi compiti il cubo non è più il limite di niente: per trovarne il limite servono compiti
  con molte più storie (sequenze lunghe, memoria a k passi).
- Da verificare: i cambi di regola delle prove 56–61 con la regola delta. Una regola che impara in
  fretta può anche dimenticare in fretta, ed è il terreno del consolidamento (passo 2 della
  proposta).

## Letteratura

- La regola delta (Widrow e Hoff 1960) e la sua versione normalizzata (NLMS, Nagumo e Noda 1967)
  sono classiche (a memoria).
- La regola a due compartimenti di Urbanczik e Senn (2014, *Neuron*) dà la stessa forma come
  plasticità locale di un neurone con dendrite apicale e basale (a memoria).
- Che il premio in un compito a due scelte determini l'insegnante è il principio del "perceptron
  a premio" e dei metodi associative reward-penalty (Barto e Anandan 1985, a memoria).
- Che la perturbazione dei nodi abbia una varianza che cresce con il numero di ingressi, mentre la
  regola delta no, è il risultato di Werfel, Xie e Seung (2005), già citato nella prova 62.
- Review di contesto: Hu, Glatz e Palmer (2026), *Current Research in Neurobiology* 11: 100169.

Riferimenti in `docs/model.md` §10.
