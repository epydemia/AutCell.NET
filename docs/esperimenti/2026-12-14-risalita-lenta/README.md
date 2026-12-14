# Prova 59: peso del cubo adattivo con risalita lenta (14 dicembre 2026)

**Versione**: `a541516` (branch `claude/risalita-lenta`), dal branch della prova 58 (`claude/peso-adattivo`,
`db41711`); `risalita.py`, `grafici.py` e i risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. 48 minuti.
**Rete**: baseline 7 a 16³; gli stati del cubo sono quelli registrati nella prova 52 (banco).

## Obiettivo e perché

Nella prova 58 il peso del cubo c, nella lettura cubo ×c + espansione, è comandato dal cancello
del decadimento. Così le regole lineari restano rapide e lo XOR dopo un cambio arriva al 90% in
12 casi su 12. Però, quando lo XOR è imparato, il cancello si chiude, c risale a 0,5 in ~150 prove
e in 3 casi su 6 lo XOR ricade.

Qui la discesa resta immediata e la risalita diventa lenta. L'idea è dare all'uscita il tempo di
spostare il peso dello XOR sull'espansione, e al decadimento quello di accorciare i pesi sul cubo,
prima che il cubo torni a pesare.

## Il meccanismo: risalita asimmetrica

Il bersaglio è quello della prova 58:

    c* = 0,5 − 0,4 · min(1, g / 0,05),   g = media mobile (τ 50 prove) del cancello

Dopo ogni prova:

    c ← c*                      se c* < c    (discesa immediata, come nella 58)
    c ← c + (c* − c) / τ_su     se c* > c    (risalita lenta), τ_su = 200 o 500 prove

Con τ_su = 0 si riottiene la prova 58. È un filtro asimmetrico: reagisce subito a un segno di
regola cambiata e torna alla normalità solo quando quel segno manca da centinaia di prove.
Biologicamente somiglia a una neuromodulazione che sale rapida e si smaltisce lentamente. Tutto è
nello script; la libreria non cambia.

## Come

Come la prova 58 (`../2026-12-13-peso-adattivo/`): banco della prova 52, stessi semi, regola che
cambia ogni 500 prove. Si usano i due ordini in cui lo XOR arriva dopo un cambio:
- primo → XOR → secondo;
- secondo → primo → XOR.

2 ordini × 2 τ_su × 3 cubi × 2 semi d'uscita = 24 apprendimenti.

Controllo: nel primo segmento c resta 0,5 e le accuratezze coincidono, blocco per blocco, con
quelle della prova 58 (verificato in tutti i 24 casi).

Uso: `python risalita.py CARTELLA_STATI risalita 3`, poi `python grafici.py`.

## Risultati

Tabelle complete in `risultati.txt`; figura `risalita_sintesi.png`. In alto le curve medie; in
basso c, la media e i 6 casi.

![sintesi](risalita_sintesi.png)

Casi che toccano il 90% / casi stabili (ultime 100 ≥ 0,9), su 6. Tra parentesi la mediana delle
prove al 90% dopo il cambio.

| ordine | regola | espansione (56) | c = 0,25 (57) | adattivo (58) | risalita τ 200 | risalita τ 500 |
|---|---|---|---|---|---|---|
| primo → XOR → secondo | primo | 6/4 (259) | 6/5 (159) | 6/6 (125) | 6/6 (125) | 6/6 (125) |
| | XOR | 4/2 (441) | 3/2 (440) | 6/3 (309) | **6/5 (312)** | 6/5 (310) |
| | secondo | 6/6 (88) | 6/6 (77) | 6/6 (91) | 6/6 (93) | 6/6 (114) |
| secondo → primo → XOR | secondo | 6/6 (116) | 6/6 (51) | 6/6 (51) | 6/6 (51) | 6/6 (51) |
| | primo | 5/4 (329) | 5/5 (324) | 5/5 (164) | **6/6 (244)** | 6/6 (244) |
| | XOR | 6/6 (265) | 6/5 (375) | 6/6 (305) | 6/6 (321) | 6/6 (321) |

1. **La risalita lenta toglie la ricaduta dovuta a c.** Con τ 200 tutti i 36 segmenti toccano il
   90% e 35 restano stabili; nella prova 58 erano 35 su 36 e 32. Nel caso cubo 0 / uscita 0 lo
   XOR prima ricadeva a 0,70 quando c risaliva; ora c è ancora 0,27 a fine segmento e lo XOR
   finisce a 1,00.
2. **Il caso che resta instabile non dipende da c.** Nel caso cubo 1 / uscita 0 lo XOR scende da
   0,94 a 0,72 mentre c è ancora 0,10–0,15. Anche con la sola espansione questo caso non è
   stabile.
3. **Il prezzo è piccolo.** Nell'ordine secondo → primo → XOR il cancello si apre già nel
   segmento del primo stimolo e c resta basso più a lungo. Il primo stimolo arriva più tardi (244
   prove invece di 164), ma in 6 casi su 6 invece di 5. Lo XOR come terza regola va come prima
   (321 contro 305).
4. **τ 500 non aggiunge nulla**: stessi risultati sullo XOR, ma il secondo stimolo dopo lo XOR
   rallenta (114 invece di 93), perché c resta basso troppo a lungo.

## Conseguenza

- Lettura di riferimento: cubo ×c + espansione, con c adattivo a discesa immediata e risalita
  lenta (τ_su 200 prove). È la prima lettura che fa toccare il 90% in tutti i segmenti di
  entrambi gli ordini.
- Resta la fragilità dello XOR in alcuni casi, già presente con la sola espansione. La prova 60
  (espansione che si scolpisce) può aiutare anche lì.

## Letteratura

Un segnale che sale rapido al cambio e si smaltisce lentamente ricorda la neuromodulazione
noradrenergica ai cambi di contesto (Yu e Dayan, 2005; Bouret e Sara, 2005). Anche i modelli di
apprendimento con punti di cambio alzano subito il tasso di apprendimento e lo riabbassano man mano
che le osservazioni confermano il nuovo regime (Nassar e colleghi, 2010). La risalita lenta è
l'analogo per il peso c. Riferimenti completi in `docs/model.md` §10.
