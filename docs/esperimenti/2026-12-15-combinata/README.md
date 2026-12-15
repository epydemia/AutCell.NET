# Prova 61: lettura di riferimento con espansione scolpita (15 dicembre 2026)

**Versione**: `9dc542c` (branch `claude/combinata`), da master `8ea9a74` (merge delle prove 58–60);
`combinata.py`, `grafici.py` e i risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. 70 minuti.
**Rete**: baseline 7 a 16³; gli stati del cubo sono quelli registrati nella prova 52 (banco).

## Obiettivo e perché

Le due prove precedenti hanno dato due risultati, ciascuno con una lettura diversa:
- prova 59: la lettura di riferimento (cubo ×c + espansione, c adattivo con discesa immediata e
  risalita lenta) fa toccare il 90% in tutti i segmenti di tutti i cambi di regola;
- prova 60: con la sola espansione, la scultura (ricablare le unità meno utili) fa imparare lo XOR
  dopo un cambio in 5 casi su 6 invece di 3.

Domanda: insieme si sommano? In particolare, la scultura toglie i casi fragili che restano nella
prova 59 (per esempio cubo 1 / uscita 0, dove lo XOR ricade a 0,72)?

## Come

Nessun meccanismo nuovo: `combinata.py` unisce `risalita.py` (prova 59, τ_su 200) e la regola di
`scultura.py` (prova 60). Due adattamenti alla lettura combinata:
- le unità di espansione sono le colonne n … n + N − 1 dei pesi d'uscita, quindi l'utilità è
  |W[X, n+j] − W[Y, n+j]|;
- gli ingressi sono normalizzati dalla classe `Norma` e non da `RewardOutput`, quindi al ricablaggio
  sono media e varianza mobili di `Norma` a ripartire dalla mediana delle altre unità.

Il resto è identico:
- N 1.000 unità, f 20%, fan_in 32;
- scultura ogni 50 prove, quota 3%, vita minima 200 prove;
- regola che cambia ogni 500 prove, nei tre ordini della prova 58;
- banco della prova 52, semi delle prove 58–60 (espansione 5000 + s, uscita 4000 + s, ricablaggio
  7000 + s).

3 ordini × espansione fissa o scolpita × 3 cubi × 2 semi d'uscita = 36 apprendimenti.

Controllo: con l'espansione fissa i primi due ordini coincidono prova per prova con la prova 59
(τ_su 200), verificato in 12 casi su 12. Il terzo ordine (XOR → primo → secondo) con risalita lenta
è nuovo.

Uso: `python combinata.py CARTELLA_STATI combinata 3`, poi `python grafici.py`.

## Risultati

Tabelle complete, anche caso per caso, in `risultati.txt`; figura `combinata_sintesi.png`. In alto
l'accuratezza, in basso il peso c; linee spesse le medie, sottili i 6 casi.

![sintesi](combinata_sintesi.png)

Casi che toccano il 90% / casi stabili (ultime 100 ≥ 0,9), su 6. Tra parentesi la mediana delle
prove al 90% dopo il cambio.

| ordine | regola | espansione fissa (= prova 59) | espansione scolpita |
|---|---|---|---|
| primo → XOR → secondo | primo | 6/6 (125) | 6/6 (125) |
| | XOR | 6/5 (312) | 6/5 (312) |
| | secondo | 6/6 (93) | 6/6 (136) |
| secondo → primo → XOR | secondo | 6/6 (51) | 6/6 (51) |
| | primo | 6/6 (244) | 5/5 (164) |
| | XOR | 6/6 (321) | 6/6 (311) |
| XOR → primo → secondo | XOR | 6/5 (240) | 6/5 (240) |
| | primo | 6/6 (305) | 6/5 (293) |
| | secondo | 6/5 (78) | 6/6 (77) |
| **totale** | | **54/51** | **53/50** |

1. **Con la lettura di riferimento la scultura non aggiunge nulla.** In totale 54 segmenti su 54
   toccano il 90% con l'espansione fissa e 53 con la scolpita; 51 contro 50 restano stabili.
2. **Sposta i singoli casi in entrambe le direzioni.** Caso per caso:
   - salva il caso fragile della prova 59 (cubo 1 / uscita 0, XOR finale 0,72 → 0,93) e un
     secondo stimolo che restava a 0,84;
   - ne perde altri: lo XOR di cubo 2 / uscita 0 (0,99 → 0,89), il primo stimolo di cubo 2 /
     uscita 1 (0,97 → 0,82, non arriva mai al 90%) e di cubo 0 / uscita 0 (0,94 → 0,85);
   - accelera alcuni XOR (330 → 241, 346 → 293) e ne rallenta altri (269 → 467).
3. **Le tracce mostrano perché.** I casi che cambiano sono quelli in cui il cancello del
   decadimento si riapre, o no, nel segmento dopo lo XOR (pannelli d e f): c torna a 0,1 e la
   regola lineare successiva arriva molto più tardi (per esempio secondo in 222 prove invece di 60).
   Succede con la scolpita in un caso del primo ordine e con la fissa in un caso del terzo. La
   scultura cambia di poco le uscite e il cancello, che è a soglia, amplifica la differenza.
4. **Nei primi segmenti le due espansioni coincidono quasi del tutto**: la scultura comincia dopo
   200 prove e tocca unità che pesavano poco, quindi la decisione cambia poco.

**Perché la scultura non aiuta qui.** Nella prova 60 il suo vantaggio era la flessibilità: dopo un
cambio di regola l'espansione fissa restava con combinazioni adatte alla regola vecchia. Nella
lettura di riferimento la flessibilità c'è già: quando la regola cambia c scende, l'espansione
prende quasi tutto il peso e lo XOR arriva in 6 casi su 6 anche con l'espansione fissa. Il vivaio
non ha più niente da riparare. È un'interpretazione coerente con i dati; la prova non misura quali
unità servono allo XOR.

## Conseguenza

- La lettura di riferimento resta quella della prova 59, con l'espansione fissa: è più semplice e
  va almeno altrettanto bene.
- La scultura resta utile quando la lettura è la sola espansione (prova 60). Non è da aggiungere
  alla lettura di riferimento con questi parametri.
- I casi fragili che restano (5 segmenti su 54 non stabili) dipendono soprattutto dal cancello a
  soglia che si riapre dopo lo XOR. Il prossimo miglioramento, se serve, è lì: per esempio un
  cancello meno brusco o una risalita di c che tiene conto di quanto bene va la regola nuova.

## Letteratura

Nessun riferimento nuovo. La combinazione di una via lineare veloce e di una non lineare con
plasticità strutturale non ci risulta studiata in questa forma; il risultato negativo è coerente con
Dohare e colleghi (2024): la reinizializzazione serve quando la rete perde plasticità, e qui la
plasticità è già mantenuta dal peso c. Riferimenti in `docs/model.md` §10.
