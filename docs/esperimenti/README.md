# Esperimenti: sintesi e baseline (2–3 dicembre 2026)

Questo documento riassume il primo blocco di esperimenti sul modello NumPy di AutCell,
fatto sul Raspberry Pi 4 tra il 2 e il 3 dicembre 2026. Fissa la **baseline**: lo stato
del modello e dei risultati *prima* di qualsiasi modifica alla dinamica. Il tag git
`baseline-2026-12-03` punta a questo stato; `originale-2015` punta al codice VB.NET di
partenza.

Gli esperimenti successivi alla baseline (membrana con memoria, fitness v4) sono
riassunti nella sezione [Dopo la baseline](#dopo-la-baseline-la-membrana-con-memoria).

Ogni cartella contiene il README dettagliato, gli script, i dati grezzi e i grafici.

| data | esperimento | domanda |
|---|---|---|
| 2 dic | [`2026-12-02-sweep-griglia`](2026-12-02-sweep-griglia/README.md) | quali parametri danno una rete viva e al bordo del caos? |
| 2 dic | [`2026-12-02-evolutivo-eeg`](2026-12-02-evolutivo-eeg/README.md) | un algoritmo genetico trova un'attività "da EEG"? |
| 2–3 dic | [`2026-12-03-evolutivo-eeg-giro2`](2026-12-03-evolutivo-eeg-giro2/README.md) | e con una fitness onesta e il caos vincolato? |
| 3 dic | [`2026-12-03-evolutivo-eeg-giro3`](2026-12-03-evolutivo-eeg-giro3/README.md) | la soglia additiva sblocca le fluttuazioni lente? |
| 3 dic | [`2026-12-03-scala-32-48`](2026-12-03-scala-32-48/README.md) | le reti migliori reggono su griglie più grandi? |
| 3 dic | [`2026-12-03-membrana-test`](2026-12-03-membrana-test/README.md) | *dopo la baseline*: la membrana con memoria porta l'1/f? |
| 3 dic | [`2026-12-03-evolutivo-membrana`](2026-12-03-evolutivo-membrana/README.md) | *dopo la baseline*: giro evolutivo con la membrana, e robustezza sui semi |
| 3 dic | [`2026-12-03-fitness-v4`](2026-12-03-fitness-v4/README.md) | *dopo la baseline*: una fitness che non scambi una gobba per un 1/f |

## L'obiettivo

AutCell nasce (2002) come simulazione di un cervello: un automa cellulare 3D di neuroni
con soglia adattiva, ritardi assonali e plasticità sinaptica. L'obiettivo di questa fase
è trovare una configurazione che:

1. sia **viva**: attività che non si spegne né si congela in un punto fisso;
2. sia **debolmente caotica** (esponente di Lyapunov λ di poco sopra 0, circa
   0,02–0,2 per ciclo). È il regime "al bordo del caos", dove una rete ricorda gli
   ingressi abbastanza a lungo da poter **apprendere** (reservoir computing, Hebb). Con
   troppo ordine non risponde, con troppo caos dimentica tutto in pochi cicli;
3. produca un'attività globale **che somigli a un EEG umano a riposo**:
   - un fondo spettrale 1/f^β con β tra 1 e 2, cioè più potenza alle frequenze lente,
     fluttuazioni su tutte le scale di tempo, memoria lunga;
   - uno o più ritmi sopra il fondo, con ampiezza che va e viene ("burst");
   - uno spettro largo ma non piatto.

## Cosa abbiamo fatto e perché

### 1. Sweep a griglia (120 configurazioni, 16³)

**Perché**: non sapevamo nemmeno quali parametri tengono viva la rete. Una griglia su
guadagno, pendenza della sigmoide, frazione inibitoria e refrattario dà una mappa
grezza dei regimi.

**Risultati**:
- 110 reti su 120 si congelano: ogni neurone si ferma al valore imposto dalla soglia
  omeostatica (`0,9 / refrattario`);
- servono sigmoide ripida e refrattario breve; conta il rapporto guadagno/pendenza;
- **l'inibizione è la manopola del caos**: 46% caotica, 55% al bordo, 65% ordinata;
- quasi tutte le reti vive hanno un ritmo collettivo di circa 10 cicli. Ipotesi: un
  anello attività → soglia → inibizione. Se un ciclo vale un ritardo sinaptico
  (2–5 ms), sono 20–50 Hz, cioè banda beta/gamma.

### 2. Algoritmo genetico, giro 1

**Perché**: l'idea è "far accoppiare" le configurazioni migliori, con piccole mutazioni
casuali, e promuovere quelle più simili a un EEG vero. Serve per esplorare uno spazio a
12+ parametri che una griglia non può coprire.

**Come**: popolazione di 12 per 8 generazioni (2 élite, 8 figli da incrocio e mutazione,
2 immigrati casuali). La fitness misura la somiglianza dello spettro a un EEG.

**Risultati**: fitness da 0,74 a 0,95, ma **la fitness era stata aggirata**. Gli
spettri vincenti erano quasi bianchi e le reti fortemente caotiche (λ ≈ +3: una
perturbazione si moltiplica per 20 a ogni ciclo). Scoperta collaterale: il comando
`autcell lyapunov` del pacchetto **non è valido** in modalità frequenza e con la
retrodiffusione, perché non rinormalizza `conc` né riallinea i contatori. Negli script
usiamo un metodo corretto (dopo la baseline è stato corretto anche il comando, vedi
[`membrana.md`](../membrana.md)).

### 3. Algoritmo genetico, giro 2 (fitness v2 e vincolo sul caos)

**Perché**: correggere la fitness del giro 1.

**Come**: la fitness è stata ricalibrata su segnali EEG sintetici (1/f con β 1–2 più un
ritmo con burst) e moltiplicata per un "cancello" sul caos che vale 1 solo per λ tra 0
e 0,2.

**Risultati**: il vincolo funziona e le reti fortemente caotiche spariscono. Il
migliore si ferma però a **0,55**: ritmo, entropia e burst sono già da EEG, ma β resta
**negativo** (da −0,8 a −1,9). Un test mirato sembrava mostrare che la soglia
additiva, al posto di quella moltiplicativa, "sbloccasse" β.

### 4. Algoritmo genetico, giro 3 (soglia additiva e fitness v3)

**Perché**: verificare se la soglia additiva porta davvero all'1/f.

**Risultati**:
- è comparso un secondo imbroglio: fitness 0,947 da una rete che alterna alto/basso a
  ogni ciclo (periodo 2, invisibile nella banda del fit), più una lenta deriva che
  simulava un β positivo. La fitness è stata corretta di nuovo (v3: trend tolto, picco
  cercato su tutta la banda, penalità per la potenza sopra 0,3 cicli⁻¹, cancello più
  severo) e il run rifatto;
- con la v3 il "β sbloccato" della soglia additiva si rivela un artefatto: il 67–71%
  della potenza era nell'alternanza ciclo per ciclo;
- tetto confermato a **0,55** in tutte le 8 generazioni.

### 5. Le reti migliori su griglie più grandi (32³ e 48³)

**Perché**: prima di cambiare il modello, verificare se il limite dipende dalla
dimensione della rete. Più neuroni potrebbero dare più fluttuazioni lente, e un
segnale "a elettrodo" (la media di una piccola sfera, come un EEG che registra una
regione) potrebbe essere più ricco della media globale.

**Risultati**:
- **il caos cresce con la dimensione** in tutte e 5 le reti: λ passa da 0,07–0,15 a
  16³ a 0,27–0,71 a 48³. Nessuna rete muore. Il bordo del caos trovato a 16³ non vale
  per reti più grandi; più inibizione frena la crescita;
- c'è attività collettiva coordinata: le fluttuazioni globali calano molto meno di
  quanto farebbero con neuroni indipendenti;
- **nessun 1/f** a nessuna scala, né sul segnale globale né sugli elettrodi (β da −1,2
  a −1,7). Gli elettrodi mostrano soprattutto un ritmo regolare di 5–8 cicli;
- costo sul Pi 4: da 10 ms/ciclo (16³) a 200 ms/ciclo (48³); la memoria non è un
  limite.

## Baseline: cosa sappiamo

**Le configurazioni di riferimento** (16³, punteggio 0,55, λ circa 0,12–0,15):

| famiglia | guadagno | pendenza | inibizione | refrattario | note |
|---|---|---|---|---|---|
| A | 6,0 | 3,27 | 65% | 2,61 | soglia moltiplicativa, solo Hebb |
| B | 3,57 | 2,2–2,7 | 42% | 4,3–4,9 | soglia moltiplicativa, Hebb lento |

I parametri esatti sono in
[`2026-12-03-evolutivo-eeg-giro3/migliori.json`](2026-12-03-evolutivo-eeg-giro3/migliori.json).

**Cosa il modello attuale sa fare**: reti vive e debolmente caotiche, con un ritmo
collettivo, spettro largo e ampiezza che va e viene.

**Cosa non sa fare**: lo spettro 1/f. Con una fitness onesta nessuna combinazione dei
parametri attuali, a nessuna dimensione, dà più potenza alle frequenze lente. La causa
probabile è strutturale: nel modello tutto avviene su scale di 1–5 cicli (ritardi di 1
ciclo, soglia con costante `refractory`, uscita istantanea del neurone). Non esiste
nessun processo lento, mentre nel cervello ci sono la costante di tempo della membrana,
le correnti di adattamento e molte scale spaziali.

## Dopo la baseline: la membrana con memoria

Dal 3 dicembre il modello ha un processo lento opzionale: il potenziale di membrana è un
integratore con perdita, `V = (1 − α)·V_prec + α·net` (`neuron.membrane_alpha`; con
α = 1 il modello è identico alla baseline). Motivazione e paralleli biologici in
[`membrana.md`](../membrana.md). Dagli esperimenti che seguono si lavora sul Mac M1,
7–12 volte più veloce del Pi 4.

### 6. Primo test della membrana

**Perché**: verificare se un processo lento porta l'1/f che la baseline non trovava.

**Risultati** ([README](2026-12-03-membrana-test/README.md)):
- con i parametri della baseline la membrana **spegne la dinamica** (oscillazione pura
  o rete congelata): il filtro riduce il guadagno effettivo dell'anello di retroazione;
- con un **guadagno 2–4 volte più alto** α regola la pendenza dello spettro: α = 1 →
  β ≈ −1,3; α = 0,5 → β 0,6–1,1; α = 0,2 → β 2,5–3 (troppo ripido);
- il tetto di 0,55 della baseline è superato (0,74 con caos nel range).

### 7. Algoritmo genetico, giro 4 (con la membrana)

**Perché**: trovare il compromesso tra guadagno, α e caos, con α come gene.

**Risultati** ([README](2026-12-03-evolutivo-membrana/README.md)):
- 24 reti su 82 a fitness ≥ 0,99 (v3); **la ricetta**: guadagno 18–33, α 0,29–0,35
  (`τ_m` ≈ 3 cicli), inibizione 65%, refrattario 2,6, solo Hebb, modalità ampiezza,
  soglia moltiplicativa → β 1,3–2,0, λ 0,07–0,15;
- le reti migliori mostrano **stati up/down**: raffiche alternate a lunghe pause quiete,
  come la corteccia nel sonno a onde lente;
- la zona buona è stretta, e con altri semi casuali λ varia da 0,003 a 0,50 e circa 1
  rete su 4 si congela lentamente.

### 8. Fitness v4

**Perché**: guardando gli spettri del giro 4 è comparso il terzo imbroglio: una "gobba"
larga con il fondo piatto alle basse frequenze veniva letta come 1/f.

**Risultati** ([README](2026-12-03-fitness-v4/README.md)):
- la v4 aggiunge **β_basso**, la pendenza sotto il picco (0,003–0,03 cicli⁻¹), come
  fattore moltiplicativo. Sui segnali sintetici le gobbe passano da 0,99 a 0, gli EEG
  sintetici restano invariati;
- rivalutando il giro 4: reti a fitness ≥ 0,99 da 24 a **13**, tutte sulla ricetta, che
  quindi regge; ma sui semi diversi i run con un vero spettro da EEG sono **5 su 20**
  (la v3 ne contava 13): **la ricetta è fragile**.

## Lezioni di metodo

1. **Ogni fitness viene aggirata.** È successo tre volte (spettro bianco con caos forte;
   alternanza di periodo 2 con deriva; gobba larga presa per 1/f). Prima di annunciare
   un vincitore bisogna **guardare la sua traccia e il suo spettro**, a una risoluzione
   sufficiente alle basse frequenze.
2. **Calibrare la fitness su segnali sintetici noti** (EEG sintetico, rumore bianco,
   oscillazione pura, gobba AR(2), ginocchio: vedi
   [`sintetici.py`](2026-12-03-fitness-v4/sintetici.py)) prima di usarla.
3. **λ va misurato con il metodo corretto** (gemello che rinormalizza anche `conc` e
   riallinea i contatori).
4. **Il punteggio ha un rumore di qualche centesimo**: dinamica caotica e
   arrotondamenti dei parametri cambiano il risultato.
5. **Il caos dipende dalla dimensione**: i parametri vanno tarati alla dimensione
   finale.
6. **Un solo seme non basta**: con gli stessi parametri lo stato iniziale cambia λ di
   due ordini di grandezza e decide se la rete vive. Una fitness valutata su un seme
   premia le reti fortunate.

## Strumenti

- `eegscore4.py` (in `2026-12-03-fitness-v4/`): fitness EEG v4 e cancello sul caos.
  **È quella da usare.** La v3 (`eegscore3.py` in `2026-12-03-evolutivo-eeg-giro3/`)
  scambia le gobbe per 1/f.
- `ga4.py` (in `2026-12-03-evolutivo-membrana/`): algoritmo genetico con il gene α,
  transitorio di 1.500 cicli scartato e λ esteso al potenziale `V`; `ga3.py` è la
  versione precedente.
- `robust.py`: rifà configurazioni date con semi diversi.
- `rigenera.py`, `rivaluta.py` (in `2026-12-03-fitness-v4/`): rigenerano le tracce di
  un giro (il modello è deterministico) e le rivalutano con un'altra fitness.
- `big.py`: valuta configurazioni date su più dimensioni, con segnali "a elettrodo".

Gli script più vecchi si aspettano il repo in `~/dev/AutCell.NET` (variabile `REPO`):
adattala se il percorso è diverso.

## Prossimo passo

1. Algoritmo genetico con la fitness v4 e **ogni individuo valutato su 3–4 semi**
   (fitness = media o minimo), con run più lunghi (8.000–10.000 cicli) per stimare bene
   le basse frequenze.
2. Poi la vera prova: **capacità di apprendere** (memoria degli ingressi, reservoir
   computing).
3. Se la fragilità resta: adattamento lento ed eterogeneità tra neuroni
   ([proposta](../proposte/2026-12-03-processi-lenti.md), modifiche 2–3).
