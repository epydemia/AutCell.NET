# Prova 58: peso del cubo piccolo o adattivo (13 dicembre 2026)

**Versione**: `db41711` (branch `claude/peso-adattivo`, da master `837938a`, merge della prova 57);
`peso_adattivo.py`, `grafici.py` e i risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. 95 minuti.
**Rete**: baseline 7 a 16³; gli stati del cubo sono quelli registrati nella prova 52 (banco).

## Obiettivo e perché

Nella lettura cubo ×c + espansione (prova 56) il peso c del cubo decide un compromesso (prova 57):
- c = 0,5 è rapido sulle regole lineari, ma dopo un cambio di regola non impara più lo XOR;
- c = 0,25 resta flessibile, ma è più lento sulle regole lineari.

Domanda: si possono avere tutte e due le cose? Due tentativi:
- c ancora più piccolo (0,1);
- un c che si adatta: alto finché le cose vanno bene, basso quando una regola nuova fa sbagliare.

## Il meccanismo nuovo: peso del cubo adattivo

Il segnale è il cancello del decadimento che l'uscita già usa (prova 46–48). Vale 1 quando la
media del premio R̄ di una sequenza è ≤ −0,8, cioè quando quella sequenza sbaglia quasi sempre da
una ventina di prove: è il segno che la regola è cambiata. Dopo ogni prova:

    g ← g + (cancello − g) / 50                       media mobile su ~50 prove
    c = c_max − (c_max − c_min) · min(1, g / G)       c_max 0,5, c_min 0,1, G 0,05

- Finché nessuna sequenza sbaglia di seguito, g ≈ 0 e c = 0,5: l'uscita legge il cubo con il
  peso più rapido sulle regole lineari.
- Quando il cancello si apre in più del 5% delle prove recenti, c scende fino a 0,1. L'espansione
  prende quasi tutta la potenza dell'ingresso, cioè il passo sulle sue direzioni cresce (model.md
  §4.8). Il contributo dei pesi vecchi sul cubo si attenua di 5 volte, perché c moltiplica la
  parte del cubo dopo la normalizzazione.
- Quando gli errori spariscono, g torna a 0 con τ 50 e c risale a 0,5.

Il meccanismo è tutto nello script (`peso_adattivo.py`); la libreria non cambia.

## Come

Come la prova 57 (`../2026-12-13-cambio-pesato/`):
- banco della prova 52, regola che cambia ogni 500 prove, stessi semi;
- letture: c = 0,1 e c adattivo nei due ordini della 57;
- un terzo ordine, XOR → primo → secondo: lo XOR imparato da zero, poi il passaggio a una regola
  lineare. Per questo ordine anche c = 0,5 e 0,25;
- 8 combinazioni × 3 cubi × 2 semi d'uscita = 48 apprendimenti.

Controllo: nel terzo ordine le prime 500 prove con c = 0,5 e 0,25 sono identiche, blocco per
blocco, a quelle della prova 56 con la regola XOR fissa (`unione.py`).

Uso: `python peso_adattivo.py CARTELLA_STATI adattivo 3`, poi `python grafici.py`.

## Risultati

Tabelle complete in `risultati.txt`; figura `peso_adattivo_sintesi.png`. In alto le curve medie;
in basso c e l'accuratezza dei 6 casi con il peso adattivo.

![sintesi](peso_adattivo_sintesi.png)

Casi che toccano il 90% / casi stabili (ultime 100 ≥ 0,9), su 6. Tra parentesi la mediana delle
prove al 90% dopo il cambio. c = 0,5 e 0,25 nei primi due ordini vengono dalla prova 57.

| ordine | regola | espansione (56) | c = 0,5 | c = 0,25 | c = 0,1 | c adattivo |
|---|---|---|---|---|---|---|
| primo → XOR → secondo | primo | 6/4 (259) | 6/6 (125) | 6/5 (159) | 6/5 (251) | 6/6 (125) |
| | XOR | 4/2 (441) | 1/0 (306) | 3/2 (440) | 4/3 (302) | **6/3 (309)** |
| | secondo | 6/6 (88) | 6/6 (53) | 6/6 (77) | 6/6 (123) | 6/6 (91) |
| secondo → primo → XOR | secondo | 6/6 (116) | 6/6 (51) | 6/6 (51) | 6/6 (110) | 6/6 (51) |
| | primo | 5/4 (329) | 5/5 (164) | 5/5 (324) | 5/5 (326) | 5/5 (164) |
| | XOR | 6/6 (265) | 0/0 | 6/5 (375) | 5/5 (370) | **6/6 (305)** |
| XOR → primo → secondo | XOR | — | 6/5 (240) | 6/6 (158) | 6/6 (203) | 6/5 (240) |
| | primo | — | 6/6 (321) | 5/5 (321) | 6/5 (330) | 6/6 (295) |
| | secondo | — | 6/6 (69) | 6/6 (121) | 6/6 (85) | 6/6 (65) |

1. **Il peso adattivo è la lettura migliore provata finora.**
   - Sulle regole lineari va come c = 0,5, perché lì c resta 0,5: primo in 125 prove, secondo
     dopo un cambio in 51–91.
   - Dopo un cambio verso lo XOR arriva al 90% in tutti i 12 casi, in ~305 prove. Con c = 0,5
     erano 1 su 12; con c = 0,25 9 su 12, in ~400.
   - Come terza regola lo XOR resta in 6 casi su 6, meglio di ogni lettura fissa.
2. **Il punto debole è la ricaduta.** Nell'ordine primo → XOR → secondo 3 casi su 6 perdono lo
   XOR prima della fine del segmento. Le tracce (pannello d) mostrano la sequenza:
   - c scende a 0,1 circa 150 prove dopo il cambio;
   - lo XOR sale a 0,94–0,96;
   - il cancello si chiude e c risale a 0,4–0,5 in ~150 prove;
   - nei casi cubo 0 / uscita 0 e cubo 1 / uscita 0 lo XOR torna a ~0,70.

   Con c di nuovo alto i pesi sul cubo, che per lo XOR non servono, tornano a pesare quanto
   l'espansione.
3. **c = 0,1 fisso** è flessibile (XOR dopo un cambio 9 casi su 12), ma lento su tutte le regole
   lineari: secondo come prima regola in 110 prove invece di 51, primo in 251 invece di 125.
4. **Lo XOR imparato da zero** (terzo ordine) non fa aprire il cancello: con l'accuratezza attorno
   al 50–70% nessuna sequenza sbaglia *sempre*. Il peso adattivo resta 0,5 e va come c = 0,5
   (240 prove). Con c fisso 0,25 lo XOR da zero è più rapido (158). Solo in un caso (cubo 0,
   uscita 1) il cancello si apre e c scende.
5. **Dal XOR al primo stimolo** tutte le letture faticano: ~300 prove, anche con c = 0,5. Il
   peso adattivo è leggermente il migliore (295, 6 su 6 stabili).

## Conseguenza

- Lettura di riferimento: cubo ×c + espansione con **c adattivo** (0,5 ↔ 0,1, comandato dal
  cancello del decadimento).
- Rimedio alla ricaduta, da provare: far risalire c più lentamente del suo calo, cioè una
  costante di tempo asimmetrica (giù in ~50 prove, su in qualche centinaio). Oppure far risalire
  c solo quando l'accuratezza resta alta anche con c più grande.
- Lo XOR imparato da zero non beneficia del peso adattivo, perché il segnale (errori sistematici
  su una sequenza) c'è solo dopo un cambio. Un segnale diverso, per esempio l'accuratezza media
  che resta bassa a lungo, potrebbe abbassare c anche lì.

## Letteratura

L'idea di cambiare il modo di imparare quando gli errori segnalano che il mondo è cambiato è nota:
- incertezza "inattesa" segnalata dalla noradrenalina ai cambi di contesto (Yu e Dayan, Neuron 2005);
- "network reset" noradrenergico (Bouret e Sara, TINS 2005);
- tasso di apprendimento che cresce dopo un punto di cambio (Nassar e colleghi, J Neurosci 2010).

Non conosciamo pubblicata la forma specifica: un cancello che sposta il peso fra una via lineare
(il cubo) e una non lineare (l'espansione). È però una variante naturale di quelle idee, non un
principio nuovo. Riferimenti completi in `docs/model.md` §10.
