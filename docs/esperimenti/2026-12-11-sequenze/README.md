# Esperimento 50, "sequenze dal premio" (uscita plastica), 11 dicembre 2026

Versione: `c486535` (branch `claude/m6-sequenze`), il modello completo M1–M8 con lo strato
d'uscita plastico ([model.md §4.8](../../model.md)). Backend **Numba**. Rete: baseline 6
(`configs/baseline6.toml`) a 16³.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 30 run in 6,9 ore. Versione e hardware sono in ogni riga di
`seq16/run.jsonl`.

## Perché

Le prove 44–48 hanno reso lo strato d'uscita affidabile su un'associazione semplice (A → X,
B → Y): impara in 60–100 prove, riprende le inversioni, tiene la memoria lunga. È il momento dei
compiti di capacità, l'obiettivo principale. Il primo passo è una risposta che dipende da **due
stimoli in fila**: il cubo deve tenere il primo mentre arriva il secondo, e per lo XOR anche
combinarli.

## Impostazione

Ogni prova: primo stimolo (A o B, 20 cicli), pausa (20 cicli), secondo stimolo (20 cicli). La
decisione è negli ultimi 10 cicli del secondo stimolo; poi la stessa pausa prima della prova
seguente. Le quattro sequenze AA, AB, BA, BB sono estratte a caso. Stimoli e correnti come nelle
prove 40–48 (10% dei neuroni per stimolo).

| regola | risposta X se | che cosa richiede |
|---|---|---|
| secondo | il secondo stimolo è A | niente memoria (controllo) |
| primo | il primo stimolo è A | tenere il primo mentre arriva il secondo |
| XOR | i due stimoli sono uguali | memoria + combinazione non lineare |

Uscita: la regola consigliata dalla prova 48 (η 0,05, σ 0,5, τ_e 10, τ_R 20, λ 0,1 se R̄ ≤ −0,8),
con **R̄ per sequenza** (AA, AB, BA, BB) invece che per stimolo. 2.000 prove, semi 0–5.

| condizione | regola | differenza |
|---|---|---|
| secondo | secondo | — |
| primo | primo | — |
| XOR | XOR | con il lettore ideale |
| XOR, nessun decadimento | XOR | λ 0 |
| XOR, pausa 60 | XOR | pausa di 60 cicli; con il lettore ideale |

**Il lettore ideale** (nuovo, `lettore_ideale` in `sequenze.py`). Serve a separare due domande:
l'informazione per la regola *c'è* negli stati del cubo, o è lo strato d'uscita che non la
trova? Alla fine dell'apprendimento la rete vede 400 sequenze senza imparare; per ognuna si
prende lo stato medio del cubo nella finestra di decisione (4.096 neuroni) e si allena un
classificatore lineare ottimo (ridge in forma duale, validazione incrociata a 5 blocchi, λ scelto
su una griglia) per ciascuna delle tre regole. Siccome le 4 sequenze danno stati quasi
deterministici, l'accuratezza tende a 1 per qualunque regola (4 punti sono sempre separabili da
un iperpiano in 4.096 dimensioni). Per questo si misura anche il **d′** fuori campione: la
distanza fra le due classi in unità del rumore da prova a prova, lungo due direzioni:
- **ridge**: la direzione ottima lineare (quanto è separabile in assoluto);
- **differenza delle medie** delle due classi: la direzione più semplice, quella che una regola
  di apprendimento di tipo Hebb o una perturbazione dei nodi trova per prima. Per lo XOR la
  differenza delle medie misura solo l'interazione fra i due stimoli.

## Risultati

![sintesi](sequenze_sintesi.png)

Tabelle complete (per seme e per sequenza, lettore ideale, tracce) in [`risultati.txt`](risultati.txt).

| condizione | prove al 90% | ultime 200 | cancello aperto |
|---|---|---|---|
| secondo | **68 / 71 / 64 / 103 / 60 / 74** | **1,00** | 0% |
| primo | mai / 603 (poi perso) / mai / mai / mai / mai | 0,51 | 9–16% |
| XOR | mai (6 su 6) | 0,51 | 8–17% |
| XOR, nessun decadimento | mai (6 su 6) | 0,48 | (37–45%, λ 0) |
| XOR, pausa 60 | mai (6 su 6) | 0,50 | 11–19% |

**Lettore ideale** (media su 6 semi):

| condizione | regola | accuratezza | d′ ridge | d′ differenza delle medie |
|---|---|---|---|---|
| XOR | secondo | 1,00 | 9.519 | **27,7** |
| XOR | primo | 1,00 | 3.204 | **7,7** |
| XOR | XOR | 1,00 | 232 | **0,7** |
| XOR, pausa 60 | secondo | 1,00 | 27.844 | 65,9 |
| XOR, pausa 60 | primo | 1,00 | 2.220 | 6,1 |
| XOR, pausa 60 | XOR | 1,00 | 140 | 0,4 |

**1. Lo strato d'uscita impara solo la regola del secondo stimolo.** "Secondo" va a 1,00 in
60–103 prove su tutti i semi, come l'associazione semplice delle prove 44–48. "Primo" arriva al
90% in un solo seme su 6 (seme 1, dalla prova 603, fino a 0,98 verso la 900), ma poi lo perde e
torna a 0,5 entro la prova 1.000; il seme 0 sale a 0,84 verso la 1.500 e ricade. Lo XOR mai, in
nessuna variante: senza decadimento, con una pausa più lunga, con 2.000 prove.

**2. L'informazione c'è.** Il lettore ideale separa tutte e tre le regole, con d′ ottimi enormi (il
cubo è quasi deterministico): il primo stimolo e la loro combinazione sono scritti negli stati
del cubo al momento della decisione. Il problema non è la memoria del serbatoio.

**3. Ma sta in direzioni deboli, che la regola d'uscita non trova.** Lungo la direzione semplice
(differenza delle medie) il secondo stimolo vale d′ 28–66, il primo 6–8, lo XOR ~0. Lo strato
d'uscita impara per perturbazione dei nodi: le correzioni di W sono proporzionali agli stati
stessi, che sono dominati dal secondo stimolo (presente durante la decisione) e dall'attività
media comune. Due sequenze con lo stesso secondo stimolo (AA e BA) danno stati quasi paralleli;
per dare loro risposte opposte W deve crescere lungo la piccola differenza fra i due, e ogni
passo in quella direzione è sommerso da passi lungo la direzione dominante. È un problema di
condizionamento, non di informazione.

**4. Che cosa fa la rete quando non impara: usa il secondo stimolo o una costante.** Nelle ultime
50 prove la risposta è quasi sempre una funzione del solo secondo stimolo (per "primo", in media
X su AB e BB, Y su AA e BA) o la stessa per tutte le sequenze. Senza decadimento si blocca in
modo netto (1,00 / 0,00 per sequenza): "X se il secondo è A", "X se il secondo è B" o "sempre X",
ognuna giusta nel 50% dei casi. Con il decadimento oscilla fra queste strategie senza uscirne.

**5. Il decadimento su errore qui non aiuta.** Il cancello si apre nel 9–19% delle prove (le
sequenze sbagliate sempre hanno R̄ ≤ −0,8), accorcia W, ma W ricresce lungo la stessa direzione
dominante. Con R̄ per sequenza, poi, una sequenza sbagliata sempre ha M = R − R̄ ≈ 0: il segnale
d'errore si spegne proprio dove servirebbe.

**6. Tracce.** Attività media 0,28–0,30, deviazione standard ~2·10⁻³, riga più forte al periodo
della prova (40 cicli con pausa 20; 80 con pausa 60), deriva ≤ 0,01, nessun neurone morto. Lo
strato d'uscita non agisce sul cubo: le tracce sono identiche fra le condizioni con lo stesso seme
(tranne la pausa 60, che cambia il compito).

## Conclusione

- **Il serbatoio non è il collo di bottiglia, lo strato d'uscita sì.** Il cubo tiene il primo
  stimolo e lo combina con il secondo (il lettore ideale separa tutto), ma la regola d'uscita per
  perturbazione dei nodi trova solo la direzione dominante, cioè lo stimolo presente.
- Per i compiti di capacità serve un'uscita che veda anche le direzioni deboli. Candidati, dal
  più semplice:
  1. **ingresso centrato e normalizzato**: sottrarre a ogni neurone la sua media mobile e
     dividerlo per la sua deviazione standard (un adattamento locale). Toglie l'attività media
     comune e mette sullo stesso piano le direzioni del primo e del secondo stimolo: il primo passo
     da provare, perché la regola d'uscita resta la stessa;
  2. una decisione **dopo** la fine del secondo stimolo, quando non domina più;
  3. uno **strato nascosto** (per lo XOR, che lungo le direzioni semplici non c'è);
  4. un R̄ comune invece che per sequenza, così l'errore costante non si spegne.
- Prossima prova (52): le varianti 1, 2 e 4 sulla baseline 7, con le stesse regole; lo strato
  nascosto solo se lo XOR resta irraggiungibile.

## Rigenerare

```
# Pi 4, ~7 ore
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python sequenze.py seq16 3
PYTHONPATH=../../.. python grafici.py > risultati.txt
```
