# Prova 60: espansione che si scolpisce (14 dicembre 2026)

**Versione**: `5f2793a` (branch `claude/scultura`), dal branch della prova 59 (`claude/risalita-lenta`,
`2abd061`); `scultura.py`, `grafici.py` e i risultati nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. 44 minuti.
**Rete**: baseline 7 a 16³; gli stati del cubo sono quelli registrati nella prova 52 (banco).

## Obiettivo e perché

Lo strato di espansione della prova 53 è, di fatto, un neurone con rami dendritici fissi:
- ogni unità somma 32 neuroni del cubo presi a caso e applica una soglia, come un ramo con il suo
  spike locale;
- l'uscita somma le unità, come il soma.

Per questo lo strato risolve lo XOR. Anche i dendriti dei neuroni corticali umani calcolano lo XOR
(Gidon e colleghi, Science 2020).

Nel cervello però i rami non sono fissi: quelli inutili si ritirano e ne crescono di nuovi
(plasticità strutturale). È anche la voce "apoptosi e scultura" del piano. La domanda di questa
prova: se le unità inutili vengono ricablate, l'uscita impara lo XOR con meno unità o più in
fretta? Si riadatta meglio quando la regola cambia?

Lo spunto viene da un testo sulle reti con dendriti frattali auto-organizzanti. Di quel testo qui
si usa solo l'idea della potatura e ricrescita dei rami. La geometria frattale non entra: i
neuroni del cubo sono puntiformi.

## Il meccanismo nuovo: scultura dell'espansione

L'utilità dell'unità j è |W[X, j] − W[Y, j]|, cioè quanto il suo peso sposta la decisione fra le
due uscite. Con `normalizza` gli ingressi dell'uscita hanno varianza 1, quindi i pesi sono
confrontabili fra unità. La regola è locale: ogni unità guarda solo il proprio peso verso l'uscita.

Ogni 50 prove si prendono le unità con almeno 200 prove di vita (protezione dei giovani: un'unità
appena nata ha peso zero e va lasciata imparare). Fra queste, il 3% con utilità più bassa viene
ricablato:
- nuovi 32 ingressi presi a caso e nuovi segni ±1/√32;
- soglia riportata al valore iniziale (la soglia omeostatica la riporta poi alla frazione f);
- pesi d'uscita e traccia di eleggibilità di quell'ingresso azzerati;
- media e varianza mobili di quell'ingresso in `RewardOutput` portate alla mediana delle altre
  unità, così la nuova unità entra subito con la scala giusta.

Il ricablaggio modifica le righe della matrice sparsa P di `Espansione` (`ricabla` in
`scultura.py`). La libreria non cambia; con la scultura spenta lo strato è identico a quello della
prova 53.

## Come

- XOR a regola fissa per 1.500 prove, N 250, 500, 1.000 (f 20%, fan_in 32), espansione fissa o
  scolpita.
- Cambio di regola ogni 500 prove, primo → XOR → secondo (come la prova 56), N 500, fissa o
  scolpita.
- Lettura: la sola espansione, `RewardOutput(normalizza=True)`, come nelle prove 53 e 56.
- Banco della prova 52, semi della prova 53 (espansione 5000 + s, uscita 4000 + s, ricablaggio
  7000 + s). 8 combinazioni × 3 cubi × 2 semi d'uscita = 48 apprendimenti.
- Controllo: con l'espansione fissa, XOR N 1.000 riproduce caso per caso la prova 53 e N 250 e 500
  la prova 56 (verificato, 18 casi su 18).

Uso: `python scultura.py CARTELLA_STATI scultura 3`, poi `python grafici.py`.

## Risultati

Tabelle complete in `risultati.txt`; figura `scultura_sintesi.png`.

![sintesi](scultura_sintesi.png)

**XOR a regola fissa** (stabili = ultime 200 ≥ 0,9):

| N | espansione | stabili | prove al 90% (mediana) | ultime 200 |
|---|---|---|---|---|
| 250 | fissa | 5 / 6 | 311 | 0.96 |
| 250 | scolpita | 6 / 6 | 325 | 1.00 |
| 500 | fissa | 6 / 6 | 345 | 1.00 |
| 500 | scolpita | 6 / 6 | 338 | 1.00 |
| 1000 | fissa | 6 / 6 | 286 | 1.00 |
| 1000 | scolpita | 6 / 6 | 292 | 1.00 |

**Cambio di regola, N 500**: casi che toccano il 90% / casi stabili (ultime 100 ≥ 0,9), su 6; tra
parentesi la mediana delle prove al 90% dopo il cambio.

| espansione | primo | XOR | secondo |
|---|---|---|---|
| fissa | 6/5 (268) | 3/2 (410) | 6/6 (101) |
| scolpita | 6/5 (263) | **5/5 (362)** | 6/6 (76) |
| fissa N 1.000 (prova 56) | 6/4 (259) | 4/2 (441) | 6/6 (88) |

1. **La scultura non accelera l'apprendimento dello XOR.** Caso per caso le prove al 90% sono
   quasi le stesse (per esempio a N 500: 346 → 329, 693 → 681, 134 → 134). Diversi casi arrivano al
   90% prima o poco dopo la prova 200, quando la scultura non ha ancora toccato nulla. Un'unità
   ricablata entra con peso zero e deve essere imparata da capo, quindi nel breve cambia poco.
2. **Rende lo XOR più stabile.** A N 250 i casi stabili passano da 5 a 6 su 6 (ultime 200: 0,96 →
   1,00). Nel pannello a le espansioni fisse da 250 e 500 hanno cali tardivi, attorno alla prova
   1.000, che le scolpite non hanno.
3. **Aiuta molto quando la regola cambia.** Lo XOR dopo il primo stimolo arriva e resta in 5 casi
   su 6, contro 3 e 2 con l'espansione fissa. Fa meglio anche di un'espansione fissa grande il
   doppio (prova 56: 4 e 2). Due casi che con l'espansione fissa non imparano mai lo XOR (finali
   0,55 e 0,74) con la scultura arrivano a 0,94–0,95. Anche il secondo stimolo dopo lo XOR è più
   rapido (101 → 76 prove). In un solo caso la scultura non basta (finale 0,82, come la fissa 0,84).

**Perché.** Le unità ricablate almeno una volta sono solo il 25–28%: i ricablaggi (3% ogni 50
prove, in tutto 81% di N contando le ripetizioni) cadono sempre sugli stessi posti deboli. Questi
posti fanno da vivaio: provano di continuo combinazioni nuove di 32 neuroni del cubo e tengono
quelle che diventano utili *per la regola del momento*, perché l'utilità si misura con i pesi
attuali dell'uscita. Con una regola fissa il vivaio trova poco di nuovo, perché le unità buone ci
sono già. Quando arriva lo XOR, invece, il vivaio cerca unità adatte allo XOR, mentre l'espansione
fissa resta con le combinazioni che aveva. È un'interpretazione coerente con i dati; la prova non
misura direttamente quali unità servono allo XOR.

## Conseguenza

- La plasticità strutturale non serve a imparare più in fretta, ma a riadattarsi quando la regola
  cambia e a restare stabili. È una regola locale ed economica: il ricablaggio tocca il 3% delle
  unità ogni 50 prove.
- Prossimo passo: combinarla con la lettura di riferimento (cubo ×c + espansione, c adattivo con
  risalita lenta, prova 59) sui cambi di regola, e provare quote e protezioni diverse (1–10%,
  vita minima 100–400 prove).

## Letteratura

Il risultato principale di questa prova era già noto, in altri sistemi:
- Mahmood e Sutton (2013), "generate and test": feature casuali, utilità misurata dal peso in
  uscita, sostituzione periodica delle meno utili. È in pratica la nostra regola.
- Dohare e colleghi (Nature, 2024): reinizializzare una piccola quota delle unità meno usate
  ("continual backprop") mantiene la capacità di riadattarsi quando il compito cambia. È la nostra
  conclusione: la scultura serve a riadattarsi, non a imparare più in fretta.
- Sul lato biologico: dendriti non lineari e plasticità strutturale aumentano la capacità di un
  neurone (Poirazi e Mel, 2001); i neuroni nati nell'adulto nell'ippocampo favoriscono la
  flessibilità (Burghardt e colleghi, 2012). Un singolo neurone umano calcola lo XOR con i dendriti
  (Gidon e colleghi, 2020).
- Potatura e ricrescita di connessioni in reti sparse: Mocanu e colleghi (2018).

Di nostro restano il contesto e la verifica: la regola funziona senza gradienti, con un solo
segnale di premio, sopra un cubo che si auto-organizza. Inoltre il "vivaio" è misurato: solo il
~27% dei posti viene mai ricablato. Riferimenti completi in `docs/model.md` §10.
