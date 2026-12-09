---
title: "Due popolazioni con costanti di tempo diverse superano il conflitto fra memoria breve e memoria lunga in un automa cellulare 3D di neuroni"
subtitle: "Trentasei esperimenti con AutCell, dalla ricerca di un EEG al reservoir a due moduli"
author: "[autori da completare]"
date: "Bozza del 9 dicembre 2026"
lang: it
---

> **Stato del documento.** Bozza di lavoro scritta a partire dai report degli esperimenti
> (`docs/esperimenti/`), dal diario (`docs/DIARIO.md`) e dalla specifica del modello
> (`docs/model.md`). Ogni numero rimanda all'esperimento che lo ha prodotto. I riferimenti
> bibliografici sono stati scritti a memoria: autori, titoli e riviste sono affidabili,
> volumi e pagine vanno verificati prima di una sottomissione. L'esperimento 37 (un
> algoritmo genetico sulle due popolazioni) è in corso e non è incluso nei risultati.
> I punteggi delle §4.6–4.8 usano la prima misura del ritmo (v1); l'esperimento 36 (§4.9)
> mostra che era aggirabile e ridà i punteggi con la misura corretta (v2).

## Sommario

AutCell è un automa cellulare tridimensionale di neuroni a frequenza di scarica, nato in
QuickBASIC fra il 1990 e il 2002 e riscritto da zero in Python nel dicembre 2026. Ogni
neurone riceve dai 26 vicini su un toro 3D, ha una soglia adattiva, una membrana che
integra nel tempo, può morire per apoptosi e modifica le sue sinapsi con una regola di
Hebb. Riportiamo 36 esperimenti condotti su un Raspberry Pi 4 e un Mac M1 in otto giorni.

L'obiettivo iniziale era una rete la cui attività globale somigliasse a un EEG a riposo.
Sei giri di algoritmo genetico (GA) sullo spettro hanno prodotto cinque "imbrogli"
(rumore bianco, alternanze, gobbe, derive), e le reti con uno spettro da EEG ricordavano
poco. Abbiamo quindi rovesciato l'approccio: ottimizzare le capacità di calcolo, misurate
nel quadro del *reservoir computing* con un lettore lineare su dati mai visti, e osservare
l'EEG come conseguenza.

Su una batteria di compiti brevi (memory capacity fino a 300 passi, capacità non lineare di
grado 2, NARMA-10) e lunghi (accumulo di evidenze, memoria di lavoro con distrattori fino a
700 cicli, continuazione di un ritmo nel silenzio), il risultato centrale è un **conflitto
fra memoria breve e memoria lunga** nelle reti omogenee. Lo hanno spostato tre ingredienti
strutturali: costanti di membrana eterogenee, ritardi di conduzione diversi per ogni
sinapsi e poche connessioni lontane con ritardo. Il passo decisivo però è stato mettere
nello stesso cubo **due popolazioni**, una "veloce" e una "lenta", ottimizzate
separatamente. A 32³ neuroni la rete a due moduli raggiunge un punteggio di **0,730** (4
semi, fra 0,725 e 0,736), contro 0,652 della migliore rete a una popolazione e 0,623 della
precedente rete di riferimento (0,894, 0,816 e 0,789 con la prima misura del ritmo). Gli esperimenti di controllo mostrano che il guadagno non
viene dal dialogo fra i moduli: isolarli costa 0,010, quanto tagliare a caso lo stesso
numero di sinapsi, e la forma dei moduli conta poco. Viene da **due magazzini di memoria
affiancati, letti insieme** da un unico decodificatore lineare.

Un sesto imbroglio, questa volta su un compito, riguarda la continuazione del ritmo: nel
silenzio le reti si fermano lentamente, e il lettore, che normalizza ogni neurone, ricava
da variazioni di 10⁻⁵ il tempo trascorso dall'ultimo battito, e da quello la fase di
qualunque periodo, anche di periodi mai presentati. Con un rumore di lettura e un controllo
su periodi finti il ritmo nel silenzio scende a 0 in tutte le reti: **nessuna sa continuare
un ritmo da sola**. L'ordine fra le reti non cambia, perché il vantaggio delle due
popolazioni sta nella memoria breve.

Nessuna delle reti capaci di calcolare bene produce da sola un'attività globale simile a un
EEG. Quando l'EEG compare, è copiato da un ingresso comune o è un'oscillazione regolare.

## 1. Introduzione

### 1.1 Il progetto

AutCell nasce come automa cellulare di neuroni scritto in QuickBASIC 4.5 (1990–2002), poi
portato in VB.NET e C#. Nel dicembre 2026 il modello è stato riscritto da zero in Python
(NumPy, con un backend compilato Numba e backend GPU MLX e JAX). La riscrittura non è un
port fedele: le formule sono in unità reali, alcuni difetti del listato originale sono
corretti (`docs/model.md` §9) e ogni modifica successiva è un parametro opzionale, con un
default che riproduce il comportamento precedente.

### 1.2 La domanda

La domanda di fondo è doppia:

- una rete di neuroni semplici, disposti su un reticolo e collegati solo localmente, sa
  **calcolare e ricordare**?
- la sua attività globale **somiglia a quella di un cervello reale**?

Per la seconda abbiamo usato come metro lo spettro di un EEG a riposo: un fondo 1/f^β con
β fra 1 e 2, un picco moderato, ampiezza a raffiche. All'inizio l'EEG era l'obiettivo
dell'ottimizzazione. Dopo l'esperimento 14 è diventato una misura secondaria, osservata come
conseguenza.

### 1.3 Il quadro: reservoir computing

Le capacità della rete si misurano come nel *reservoir computing* (Jaeger 2001; Maass,
Natschläger e Markram 2002; Lukoševičius e Jaeger 2009). La rete non viene addestrata a fare
un compito. Si allena un lettore lineare sullo stato della rete e si misura su dati mai
visti quanta informazione utile quello stato contiene. Un punteggio alto dimostra che
l'informazione è **presente e leggibile linearmente**, non che la rete la usi.

### 1.4 Contributi

1. Un resoconto completo, negativo compreso, di come un GA che insegue una firma spettrale
   la imbroglia sistematicamente (§4.1–4.2).
2. La misura, nello stesso modello, del **conflitto fra memoria breve e memoria lunga** e di
   tre ingredienti strutturali che lo spostano: membrane eterogenee, ritardi eterogenei per
   sinapsi, connessioni lontane con ritardo (§4.4–4.7).
3. La prova causale che la memoria lunga sta in **due magazzini ridondanti**, la soglia
   adattiva e i pesi di Hebb (§4.5).
4. Una rete a **due popolazioni** che supera il conflitto (0,730 a 32³ con la misura
   corretta del ritmo, +0,08 sulla migliore rete a una popolazione), con esperimenti di
   controllo che ne identificano il meccanismo: due magazzini affiancati letti insieme, non
   il loro dialogo (§4.8).
5. Un caso di compito aggirato dal lettore (un orologio al posto di un ritmo) e una misura
   corretta, calibrata su segnali sintetici (§4.9).
6. Un insieme di lezioni di metodo per la ricerca di parametri in modelli dinamici con
   ottimizzatori evolutivi (§5.4).

## 2. Il modello

La specifica completa, con le motivazioni di ogni scelta, è in `docs/model.md`. Qui
riassumiamo solo ciò che serve a leggere i risultati.

![La rete di riferimento finale (baseline 5): un cubo di 32³ neuroni diviso in due moduli. A sinistra il cubo, a destra una fetta: vicini, connessioni lontane, neuroni che ricevono l'ingresso (cerchi) e neuroni letti (rombi). Disegno schematico.](figure/topologia.png)

### 2.1 Topologia e ritardi

I neuroni stanno su una griglia n×n×n con bordi periodici. Ogni neurone riceve da tutti gli
offset entro distanza di Chebyshev `lv`: con `lv = 1`, il valore usato in quasi tutti gli
esperimenti, sono 26 sinapsi afferenti. Il segnale impiega **un ciclo per livello**, quindi
con `lv = 1` il ritardo è 1 ovunque. Due estensioni aggiunte durante il lavoro:

- **ritardi eterogenei** (`grid.delay_jitter = J`): ogni sinapsi ha un ritardo proprio,
  `ritardo di base + δ`, con δ intero uniforme in [0, J], fisso nel tempo;
- **connessioni lontane** (`grid.long_range = M`): M sinapsi in più per neurone, da
  presinaptici a distanza 4–7, con ritardo uguale alla distanza. Gli offset sono gli stessi
  per tutti i neuroni.

### 2.2 Attivazione

```
net(i)   = g · Σ_a w[a,i] · y(i + d_a, t − ℓ_a)  +  I_ext(i, t)
V(i, t)  = (1 − α_i) · V(i, t−1) + α_i · net(i, t)
y(i, t)  = σ((V(i, t) − θ(i)) / s)
```

`g` è il guadagno, `s` la pendenza della sigmoide, `α_i` la costante della membrana. Con α = 1
il neurone risponde all'istante, come nell'originale. Con α < 1 la membrana è un filtro
passa-basso con costante di tempo ≈ 1/α cicli. Con `membrane_alpha_min` ogni neurone ha un
suo α, estratto log-uniforme fra α_min e α_max.

### 2.3 Soglia adattiva

La soglia segue la regola moltiplicativa dell'originale, generalizzata con una velocità η e
una perdita λ (default η = 1, λ = 0):

```
θ ← θ · (1 + η · (y / 0,9 − 1/pr))
log θ ← log θ − λ · (log θ − log θ₀)
```

In logaritmo la regola è quasi un **integratore** dell'attività passata del neurone: senza
perdita, log θ somma di quanto l'attività è stata sopra o sotto il riferimento 0,9/pr.

### 2.4 Plasticità e apoptosi

Le sinapsi seguono la regola di Hebb con dimenticanza, `Δw = η_H · (p · y · sgn w − λ_H · w)`,
senza cambio di segno; i segni rispettano il principio di Dale (uno per neurone
presinaptico). Le altre due leggi dell'originale (facilitazione eterosinaptica "di Kandel"
e un fattore diffusivo "ormonale") sono implementate ma spente in tutti gli esperimenti
riportati (§6). Un neurone con ingresso e soglia quasi nulli per 50 cicli muore (apoptosi).

### 2.5 Due popolazioni

Dall'esperimento 31 guadagno, η e α possono variare da neurone a neurone
(`Simulation.gain_map`, `th_rate_map`). Una rete a due popolazioni parte dalla configurazione
di una rete "lenta". Nei neuroni "veloci" si sostituiscono guadagno, η, α e frazione
inibitoria con quelli di una rete "veloce", e se ne azzerano alcune connessioni lontane
entranti (la rete veloce ne usa 2 su 5). La corrente d'ingresso del compito è proporzionale
al guadagno di ogni neurone, come nelle reti pure. Nella disposizione "a moduli" i neuroni
veloci occupano una lastra contigua del cubo.

## 3. Metodi

### 3.1 Il lettore lineare

Il segnale del compito entra come corrente esterna in un insieme fisso di neuroni scelti a
caso: il 20% per il rumore bianco, il 5–10% per canale per gli eventi. Il lettore è una
regressione ridge (λ = 10⁻⁴) sull'attività standardizzata di un insieme fisso di neuroni,
allenata sul primo 70% del run dopo il transitorio e provata sul restante 30%. Il lettore
non ha memoria propria e non legge soglie, pesi o membrane.

- **Compiti brevi**: 1.000 neuroni letti, scelti fra tutti.
- **Compiti lunghi**: 500 neuroni letti, scelti fra quelli **senza ingresso**, così il lettore
  non può vedere lo stimolo arrivare.

**Controllo del caso.** Per i compiti lunghi lo stesso lettore è allenato e provato su stati
spostati di mezzo run rispetto ai bersagli. Dà il livello del caso in tutti i run
(r² ≤ 0,02; accuratezze 0,24–0,26 con 4 classi).

### 3.2 La batteria

Dall'esperimento 29 ogni rete e ogni seme hanno quattro run.

| compito | cicli | cosa misura |
|---|---|---|
| base | 31.000 (1.000 scartati) | ingresso uniforme in [−1, 1]: memory capacity MC300 (ritardi 1–300), capacità non lineare di grado 2 C2 (231 bersagli; Dambre et al. 2012), NARMA-10 |
| accumulo | 20.000 | clic a destra e a sinistra; r² della differenza sugli ultimi 400 cicli |
| memoria di lavoro | 40.000 | 4 simboli, uno ogni 300–700 cicli, con distrattori; accuratezza a 200–700 cicli dal simbolo |
| ritmo | 13.200 | blocchi di 5 battiti di periodo 60 e 3 periodi di silenzio; aggancio di fase nel silenzio (v1; v2 dall'esperimento 36, §4.9) |

Punteggi:

- **S v2** (memoria breve) = media di min(MC300/60, 1), min(C2/200, 1) e max(0, 1 − NARMA);
- **L** (memoria lunga) = media di accumulo, memoria di lavoro riscalata sul caso e ritmo;
- punteggio del seme = **(S v2 + L)/2**, fra 0 e 1.

Fino all'esperimento 28 il punteggio breve era S v1: MC fino a 50, saturata a 25. Saturava
con i ritardi ed è stato sostituito (§4.6). Fino all'esperimento 35 il ritmo è misurato
con la v1, poi aggirabile (§4.9): i punteggi delle §4.6–4.8 vanno letti con questa avvertenza.

### 3.3 Misure di controllo

- **EEG**: punteggio 0–1 sull'attività media dei neuroni senza ingresso, ultimi 5.000 cicli.
  Pesi: pendenza 1/f^β con β 1–2 (45%), picco moderato (25%), entropia spettrale (15%),
  ampiezza a raffiche (15%). Penalità per alternanze e fondo piatto. Il rumore bianco fa
  circa 0,3. È calibrato su segnali sintetici con risposta nota (esperimento 8).
- **Picco**: quota della potenza nella riga spettrale più forte. Sopra 0,3 indica
  un'oscillazione collettiva.
- **Deriva**: medie delle due metà della traccia distanti più di 0,5 deviazioni standard.
- **Neuroni fermi o morti** fra quelli letti.
- **Esponente di Lyapunov** (metodo di Benettin con un gemello che rinormalizza tutte le
  variabili continue), usato negli esperimenti 1–14.

### 3.4 Algoritmi genetici

Popolazioni di 14 reti, 4 élite, selezione a torneo (3), incrocio uniforme o a media e
mutazione gaussiana (in scala logaritmica per i geni log). Dall'esperimento 29 la fitness è
**media − deviazione standard** del punteggio su 2 semi, che premia le reti stabili. I run
sono in cache per (rete, seme, compito). Ogni vincitore di un GA è stato confermato su semi
nuovi prima di essere adottato.

### 3.5 Hardware e riproducibilità

Quasi tutti gli esperimenti sono girati su un **Raspberry Pi 4** (4 core, 3,7 GB di RAM,
Python 3.14, NumPy 2.5, Numba 0.68), con 2–3 processi a un thread. Alcuni sono girati su un
Mac M1. Ogni riga di dati registra versione del codice (commit git), backend e hardware. Il
backend Numba è 5–7 volte più veloce di NumPy (esperimento 9), ma non è identico bit per bit.
Non abbiamo mai mescolato i backend nello stesso confronto. Gli stati di riferimento
("baseline") sono fissati con tag git; tutto è nel repository, con script, dati e tracce.

## 4. Risultati

Gli esperimenti sono riportati in ordine cronologico, raggruppati per fase. L'elenco
completo è nell'Appendice A.

![Il punteggio della batteria (S v2 + L)/2 delle reti di riferimento, tappa dopo tappa, a 16³ e 32³; sotto, le due memorie a 16³.](figure/progressi.png)

### 4.1 Il modello originale non ha processi lenti (esp. 1–5)

Una griglia di 120 configurazioni (16³) mostra che **110 reti su 120 si congelano**. Le reti
vive richiedono una sigmoide ripida e un refrattario breve, e **l'inibizione è la manopola
del caos**. Il primo GA sullo spettro arriva a una fitness di 0,95 con spettri quasi
bianchi da reti fortemente caotiche: il primo "imbroglio". Corretta la fitness, i giri 2 e
3 si fermano a 0,55: ci sono ritmi e burst, ma nessun fondo 1/f (β negativo). Reti più
grandi (32³ e 48³) sono più caotiche e ancora senza 1/f. Nel modello originale tutto avviene
su 1–5 cicli. **Senza un processo lento nessuna combinazione di parametri può dare
fluttuazioni lente**: il limite è strutturale.

### 4.2 La membrana e la ricerca dello spettro (esp. 6–10)

Una membrana con perdita (α < 1) regola la pendenza dello spettro. Con α ≈ 0,3–0,5 e un
guadagno 2–4 volte più alto compare un fondo 1/f. Un GA con α come gene trova una
"ricetta" (guadagno 18–33, α ≈ 0,3, inibizione 65%) con β 1,3–2 e stati up/down simili a
quelli della corteccia nel sonno. La ricetta però è fragile: solo **5 run su 20** con semi
diversi sono davvero da EEG. A 32³ il transitorio dura ~4.000 cicli e la ricetta perde gli
stati up/down. Il "migliore" del GA robusto è una rampa lenta, il quarto imbroglio.

### 4.3 Calcolo e spettro sono in conflitto (esp. 11–14)

La memory capacity è massima nelle reti **ordinate ma vive** (MC ≈ 25) e minima nella ricetta
da EEG (MC 3–5). Lo stesso vale per i compiti non lineari (capacità quadratica, XOR
ritardato, NARMA-10). Un GA con fitness EEG × memoria non trova gradiente e ritrova le rampe:
il quinto imbroglio. Una mappa regolare di 728 run mostra che le due proprietà occupano zone
disgiunte dello spazio dei parametri.

Con la rete sotto carico (364 run), le prestazioni sono predette dalla **distanza dal bordo
del caos misurata sotto carico** (correlazione −0,76 con |λ|), non dall'EEG (−0,10). Molte
delle reti migliori sono ferme a riposo e si portano al bordo solo con l'ingresso. Da qui il
cambio di strategia: **prima le capacità, poi la somiglianza**. I compiti misurati su dati
mai visti danno un gradiente vero e non sono stati imbrogliati.

### 4.4 Sincronia contro diversità (esp. 15–19)

Un EEG è una media: fluttua solo se molti neuroni si muovono insieme. La memoria invece
vuole neuroni diversi che tengano tracce distinte.

- **Costanti di membrana eterogenee** (α log-uniforme per neurone, sul modello di McWhorter)
  inclinano lo spettro sotto carico verso 1/f (β da −1,25 a ≈ +1) e portano da sole le reti
  al bordo del caos. L'ampiezza delle fluttuazioni però diventa minuscola (coefficiente di
  variazione 0,0002–0,001): fluttuazioni indipendenti si cancellano nella media.
- **Un "talamo"**, cioè una corrente comune lenta e debole, riporta l'ampiezza con un costo
  piccolo sulla memoria (EEG 0,87 con MC 26, contro MC 27 senza talamo). Lo spettro però è
  quello dell'ingresso: il talamo spiega fino all'88–98% dell'attività a 32³–48³.
- Un GA sulle sole prestazioni, con il talamo, converge su una ricetta stretta (guadagno
  3,88, inibizione 0,62, α = 1, MC 27). La memoria cresce con la rete: MC 24–27 a 16³, 30–35
  a 32³, 33–36 a 48³.

Fissiamo la **baseline 2**: il modello calcola bene al bordo del caos, ma non genera da solo
un EEG mentre calcola.

### 4.5 La memoria lunga sta in due magazzini (esp. 20–22)

Con compiti di centinaia di cicli la classifica si **ribalta**. Le reti con α eterogeneo,
peggiori sui compiti brevi, hanno memoria di lavoro 0,92–0,97 a 400–700 cicli e accumulano
evidenze su 800 cicli. È il **conflitto fra memoria breve e memoria lunga**. Un GA che premia
entrambe (esperimento 21) non trova reti migliori su tutti e due i fronti. Il suo vincitore
su 2 semi è dietro al riferimento su 4: il vantaggio era rumore.

Dove sta la memoria lunga? Con i pesi congelati resta quasi uguale. Un lettore sulle sole
soglie la decodifica quanto un lettore sull'attività. L'esperimento 22 la manipola
causalmente con la perdita λ della soglia. Fino a λ = 1/100 la memoria a 400–700 cicli cala
(0,54 → 0,32). Con λ = 1/20 **ritorna**, perché la tengono i pesi di Hebb. Togliendo soglia
**e** Hebb, la memoria va esattamente al caso in 8 prove su 8. I due magazzini sono
**ridondanti**: il controllo dell'esperimento 20 (pesi fermi, soglia intatta) non poteva
vederlo.

Fissiamo la **baseline 3**: la rete con α 0,1–1 a 32³ fa 0,810 sulla batteria di allora (S
v1).

### 4.6 I ritardi di conduzione (esp. 23–28)

Con 2–3 livelli di vicini e ritardi veri, **la rete genera da sola un ritmo collettivo** di
periodo 4–5 cicli (sincronia χ² fino a 0,94) e tiene una memoria discreta (MC 15). È però un
orologio regolare, non un fondo da EEG. Sui compiti, a parità di vicini i ritardi aiutano.
Ma l'intorno denso costa più di quanto rendono i ritardi: 1 livello vince sempre (0,71 e
0,78 contro 0,61).

Sui compiti di sequenza tutte le reti ricordano l'ordine di 4 simboli sopra il caso
(0,44–0,59), ma solo agli estremi: si vede la curva a U della posizione seriale (primo e
ultimo 0,55–0,90, centrali 0,26–0,40).

Le **connessioni lontane con ritardo** non migliorano l'ordine, ma alzano molto la memoria
breve (MC da 28,8 a 49 nella rete delle prestazioni) a spese di quella lunga (0,93 → 0,46–0,59).
**Un ritardo diverso per ogni sinapsi locale** (J = 2) dà gran parte del guadagno di memoria
breve senza il costo:

- nella rete α 0,1–1 la MC passa da 17,6 a 27, con memoria lunga da 0,93 a 0,87;
- (S+L)/2 va da 0,76 a **0,84**, migliore su 6 semi su 6;
- a 32³ fa **0,86** contro 0,79.

Il conflitto breve/lungo **non è duro**: un ingrediente strutturale sposta il bordo. È la
**baseline 4**.

Con i ritardi molte reti toccano il tetto della vecchia misura (MC 50). Con ritardi fino a
300 la rete delle prestazioni con J = 2 arriva a **MC300 64,5**. Emergono due forme di
memoria: "a scalino" (ricordo perfetto fino a ~50 cicli, poi nulla) e "a coda lunga" (fino a
~200 cicli). Il punteggio breve viene ridefinito come S v2 (§3.2).

### 4.7 Un GA con i geni dei ritardi (esp. 29–30)

Un GA a 16³ con 7 geni (guadagno, inibizione, α_max, α_min/α_max, η, J, M; 496 run) trova tre
famiglie:

- **lunga**: α 0,04–0,49, η 0,58, J 4, M 5; L 0,94, S v2 0,68;
- **breve**: la rete delle prestazioni con J 4, M 2; S v2 0,91, C2 182, ma ritmo nel silenzio
  (v1) 0,46;
- **equilibrata**: J 3, M 5.

Nessuna rete ha S v2 e L sopra 0,8 insieme (correlazione −0,33 fra le reti buone). Sui semi
nuovi **tutte e tre battono la baseline 4 su ogni seme** (0,79–0,81 contro 0,74). A 32³ la
lunga fa **0,818** contro 0,789. Le famiglie con M = 5 mostrano su alcuni semi oscillazioni
collettive (periodo ~40 cicli): le connessioni lontane portano un rischio di sincronia.

### 4.8 Due popolazioni nello stesso cubo (esp. 31–35)

Il GA aveva trovato due reti che si dividono il lavoro, nessuna capace di fare tutto.
Mettiamo allora la breve (popolazione **veloce**) e la lunga (popolazione **lenta**) nello
stesso cubo, con un solo lettore.

**Esperimento 31 (16³, 6 semi).** **Ogni miscela batte entrambe le reti pure**: moduli 50/50
**0,856**, 25% di neuroni veloci sparsi 0,847, contro 0,803 (breve) e 0,799 (lunga). Il seme
peggiore di ogni miscela è sopra la media delle pure. La quota di neuroni veloci sposta il
compromesso quasi in linea retta, da S v2 0,75 e L 0,94 a S v2 0,86 e L 0,81. Due moduli
separati rendono più dell'impasto alla stessa quota. La miscela spegne le oscillazioni della
rete lenta (riga spettrale al massimo il 9% della potenza, contro l'82%). Il controllo con la
rete lenta pura ridà il numero dell'esperimento 29 fino all'ultima cifra.

**Esperimenti 32–33 (scala).** Con la scala i moduli guadagnano il doppio delle reti pure.

| rete (32³) | semi | (S v2 + L)/2 | seme peggiore | S v2 | L | MC300 | C2 | EEG |
|---|---|---|---|---|---|---|---|---|
| baseline 4 (α 0,1–1, J 2) | 2 | 0,789 | 0,775 | 0,67 | 0,90 | 49,3 | 95 | ≤ 0,02 |
| lenta pura (lunga del GA) | 4 | 0,816 | 0,812 | 0,69 | 0,95 | 55,0 | 87 | 0 |
| **moduli 50/50 (baseline 5)** | **4** | **0,894** | **0,890** | 0,86 | 0,93 | 64,0 | 154 | 0 |
| moduli 25/75 | 2 | 0,857 | 0,852 | 0,79 | 0,92 | 61,2 | 125 | 0 |

Sullo stesso seme, i moduli 50/50 battono la rete lenta pura di **+0,074–0,083**, circa
dieci volte la dispersione fra i semi. Il guadagno sta nella memoria breve (S v2 0,69 → 0,86),
mentre quella lunga cala appena (0,95 → 0,93). Con un quarto di neuroni veloci a 32³ il
punteggio scende, e su un seme torna un'oscillazione collettiva (periodo ~120 cicli, 53%
della potenza).

![Esperimento 33: conferma dei moduli 50/50 a 32³ su semi nuovi (rombi pieni) e confronto con le reti a una popolazione.](../esperimenti/2026-12-08-conferma-moduli/conferma_sintesi.png)

**Esperimento 34 (meccanismo).** Le sinapsi che passano il confine fra i moduli sono il 6,7%
del totale. Le abbiamo azzerate tutte (**moduli isolati**) e, come controllo, abbiamo azzerato
lo stesso numero di sinapsi a caso dentro i moduli. Nello stesso run tre lettori: su tutti i
neuroni, solo sul modulo veloce, solo su quello lento.

| rete (32³, semi 0–1) | lettore | (S v2 + L)/2 | S v2 | L | ritmo |
|---|---|---|---|---|---|
| intatti | tutti | **0,893** | 0,86 | 0,93 | 0,99 |
| intatti | solo veloce | 0,839 | **0,91** | 0,77 | 0,71 |
| intatti | solo lenta | 0,850 | 0,75 | **0,95** | 0,99 |
| isolati | tutti | 0,883 | 0,85 | 0,91 | 0,93 |
| taglio casuale | tutti | 0,878 | 0,83 | 0,92 | 0,98 |

Isolare i moduli costa 0,010, non più che tagliare a caso lo stesso numero di sinapsi. Ogni
modulo ha la sua specialità: il veloce la memoria breve, il lento la lunga. Letti insieme
superano di 0,04–0,05 ciascuno dei due. Il confine trasmette qualcosa: isolato, il modulo
veloce perde il ritmo v1 (0,71 → 0,45) e quello lento un po' di memoria breve (0,75 → 0,66).
Nel lettore unico però questi scambi pesano poco. Alla luce della §4.9 il "ritmo" che il
modulo lento passava a quello veloce era un orologio più lento a fermarsi, non un ritmo.

![Esperimento 34: punteggi per variante e per lettore (punti = semi).](../esperimenti/2026-12-08-moduli-isolati/isolamento_sintesi.png)

**Esperimento 35 (forma).** A parità di quota (50%) e di geni abbiamo cambiato solo forma e
numero dei moduli: 2 lastre (0,893), 4 lastre (0,889), una scacchiera di 8 cubi 16³ (0,883)
e una di 64 cubi 8³ (0,883). La quota di coppie di vicini fra veloce e lenta sale dal 4% al
22%. La memoria breve resta identica e la lunga cala appena. **La disposizione conta poco, e
più contatto non aiuta.**

In tutti gli esperimenti 31–35: nessuna deriva, nessun neurone letto fermo o morto, EEG 0.

### 4.9 Il ritmo era un orologio (esp. 36)

Guardando la baseline 5 in un visualizzatore, senza ingresso l'attività sembra fermarsi. A
32³ la rete non muore ma **si congela**: l'attività media resta 0,29, la variazione da un
ciclo all'altro va a zero in ~50 cicli dopo la fine dell'ingresso. Eppure il suo ritmo nel
silenzio valeva 0,98.

Il lettore del compito ritmo stima seno e coseno della fase con una regressione ridge che
**normalizza ogni neurone a varianza 1**: una variazione di 10⁻⁵ pesa quanto una di 0,1. Nel
silenzio la fase è una funzione del tempo trascorso dall'ultimo battito, e il modo in cui la
rete si ferma è una clessidra che quel tempo lo segna. Due prove sulla baseline 5:

- **periodi finti**: lo stesso lettore stima la fase di ritmi mai presentati (periodo 83: R
  1,00; 137: 0,97; 47: 0,87). Un oscillatore a 60 cicli darebbe circa 0;
- **rumore di lettura**: con 0,0001 sugli stati il ritmo nel silenzio scende a 0,57, con
  0,001 a 0,19; con i battiti presenti resta 0,98.

La **v2** aggiunge un rumore di lettura σ = 0,003 e sottrae il migliore aggancio su due
periodi finti (1,37·P e 0,73·P): R_off v2 = max(0, R_off − R_finto). Servono entrambe le
correzioni: un orologio grande supera il rumore, uno piccolo segue anche i periodi finti.
Calibrazione su segnali sintetici (200 neuroni):

| segnale | v1 | v2 |
|---|---|---|
| oscillatore, ampiezza 0,01–0,05 | 1,00 | 0,91 |
| oscillatore smorzato (τ 100 cicli) | 1,00 | 0,88 |
| orologio a "cellule del tempo", ampiezza 0,05 | 1,00 | 0 |
| orologio a "cellule del tempo", ampiezza 0,001 | 1,00 | 0 |
| rumore | 0,03 | 0 |

Sulle reti di riferimento a 32³ (backend MLX su GPU, 20 run in 7 minuti) il ritmo nel
silenzio con la v2 vale al massimo 0,08 in media e 0,19 sul seme migliore. Con i battiti
presenti il lettore funziona (R_on v2 0,95–0,97). Rifacendo solo il compito ritmo con lo
stesso codice e gli stessi semi delle prove 30–33:

| rete (32³) | semi | S v2 | L v1 → v2 | (S v2 + L)/2 v1 → **v2** | seme peggiore v2 |
|---|---|---|---|---|---|
| baseline 4 (α 0,1–1, J 2) | 2 | 0,67 | 0,90 → 0,57 | 0,789 → **0,623** | 0,610 |
| lenta pura | 4 | 0,69 | 0,95 → 0,62 | 0,816 → **0,652** | 0,648 |
| **moduli 50/50 (baseline 5)** | **4** | 0,86 | 0,93 → 0,61 | 0,894 → **0,730** | **0,725** |

La v1 rifatta con MLX coincide con quella Numba seme per seme al centesimo. **L'ordine fra
le reti non cambia** e il vantaggio delle due popolazioni resta (+0,08 e +0,11), perché sta
nella memoria breve. Cambia la lettura: nessuna rete continua un ritmo, e senza ingresso le
reti α 0,1–1 continuano a muoversi (Δ ~10⁻³ per ciclo) mentre le due popolazioni vanno a un
punto fisso (Δ 10⁻⁶–10⁻⁸). Queste reti **non hanno attività spontanea propria**.

![Esperimento 36: ritmo nel silenzio con la misura v1 e la v2 per le reti di riferimento.](../esperimenti/2026-12-09-ritmo-orologio/ritmo_v1_v2.png)

## 5. Discussione

### 5.1 Il conflitto breve/lungo sta nel singolo neurone

In una rete omogenea ogni neurone ha una sola scala di tempo. Una membrana veloce e una
soglia rapida danno una memoria breve ricca: molti stati diversi, ciascuno legato agli
ultimi ingressi. Una membrana lenta e una soglia che integra danno una memoria lunga: pochi
stati che cambiano lentamente. Gli ingredienti che hanno spostato il bordo (membrane
eterogenee, ritardi per sinapsi) aggiungono scale di tempo diverse. Le due popolazioni lo
fanno nel modo più diretto.

Gli esperimenti 34–35 mostrano che il meccanismo è **additivo**: due magazzini affiancati,
ciascuno con le sue scale di tempo, combinati dal lettore lineare. La disposizione spaziale
e lo scambio fra i moduli contano poco. Il risultato è coerente con l'idea, nota nel
reservoir computing, che un insieme di costanti di tempo diverse arricchisca la memoria del
sistema. Qui la misuriamo in un modello con soglia adattiva, plasticità e topologia locale.

### 5.2 Dove sta la memoria

La memoria lunga non sta nella sincronia, ma nelle variabili lente dei singoli neuroni (la
soglia adattiva, quasi un integratore, e la membrana lenta) e nei pesi di Hebb. Sono due
magazzini ridondanti. Era un ingrediente del modello originale di cui non conoscevamo il
ruolo, e ha analoghi biologici: l'adattamento della frequenza di scarica e la plasticità
intrinseca.

### 5.3 L'EEG

La risposta alla domanda "le reti che calcolano bene hanno un EEG da cervello?" è finora
**no**. Spingere verso l'EEG peggiora i compiti. L'EEG compare quando l'ingresso è già
sincrono (un talamo comune) o come oscillazione regolare (ritardi con intorno denso,
connessioni lontane). Le reti migliori, comprese le due popolazioni, hanno EEG 0. La nostra
interpretazione: finché ogni neurone ricorda per conto suo, la media resta piatta. Un EEG
vero richiede popolazioni coordinate su grandi distanze, e probabilmente compiti che
richiedano quella coordinazione. L'esperimento 36 aggiunge un tassello: senza ingresso le
reti migliori si fermano su un punto fisso. Un EEG a riposo presuppone un'attività
spontanea che il modello, oggi, non ha.

### 5.4 Lezioni di metodo

1. **Guardare le tracce prima di annunciare un vincitore.** Cinque imbrogli in sei giri di
   GA sullo spettro, e un sesto su un compito (§4.9), scoperto guardando la rete.
2. **Diffidare dei lettori che normalizzano.** Una regressione su neuroni standardizzati
   legge segnali di 10⁻⁵ che nessun sistema reale saprebbe usare: serve un rumore di
   lettura, e un controllo su bersagli che nell'ingresso non ci sono.
3. Calibrare ogni fitness su segnali sintetici con risposta nota.
4. Verificare sempre su più semi: un vincitore su 2 semi è stato rumore più volte
   (esperimenti 21, 27).
5. Scartare il transitorio, che a 32³ dura ~4.000 cicli.
6. Una fitness a prodotto o a minimo, che vale quasi sempre 0, non dà direzione al GA.
7. Prima di un GA, una mappa regolare: senza fitness da aggirare mostra com'è fatto lo spazio.
8. Un controllo che toglie un solo meccanismo non esclude un meccanismo ridondante.
9. Confermare un GA con una rete per famiglia, non con le prime N, e guardare il seme
   peggiore di ciascuna, perché lì si vedono le oscillazioni.

## 6. Limiti

- **Semi e scala.** La rete di riferimento finale è confermata su 4 semi a 32³. Molti
  confronti degli esperimenti 32–35 usano 2 semi, con differenze di 0,01, vicine alla
  dispersione fra i semi. Non abbiamo misurato reti più grandi di 48³.
- **Un solo tipo di lettore.** Tutte le capacità sono misurate con un decodificatore lineare
  esterno, allenato da noi. Dimostrano che l'informazione c'è, non che la rete la usi.
- **Plasticità ridotta.** Solo la regola di Hebb è attiva. La facilitazione eterosinaptica e
  il fattore diffusivo dell'originale sono stati spenti dopo i primi esperimenti, quando
  l'obiettivo era lo spettro. Non sono mai stati provati sui compiti. La facilitazione non è
  compatibile con le connessioni lontane.
- **Popolazioni non co-evolute.** Le due popolazioni della baseline 5 sono state ottimizzate
  ciascuna da sola. Un GA che le evolve insieme è in corso (esperimento 37).
- **Ritmo.** Con la misura v2 nessuna rete continua un ritmo nel silenzio. Il rumore di
  lettura (0,003) è una scelta: il modello non ha rumore interno, e un rumore *nella* rete
  cambierebbe anche la dinamica. I punteggi delle §4.6–4.8 usano la v1; solo le reti di
  riferimento sono state rivalutate con la v2.
- **Ordine delle sequenze.** Le posizioni centrali di una sequenza restano vicine al caso
  (~0,4) in tutte le reti provate.
- **Metrica EEG.** Il punteggio EEG è una misura nostra, calibrata su segnali sintetici e non
  su registrazioni reali.
- **Unità di tempo.** Un ciclo non ha una corrispondenza fissata in millisecondi: le scale di
  "breve" e "lungo" sono relative.
- **Riferimenti.** La bibliografia va verificata (volumi e pagine).

## 7. Lavori in corso e futuri

- **Esperimento 37 (in corso):** un GA a 16³ sui geni delle due popolazioni (6 per ciascuna),
  sui ritardi e sulla quota di neuroni veloci.  Va rifatto o rivalutato con il ritmo v2. La generazione 0 suggerisce già che la
  popolazione veloce renda di più con tutte e 5 le connessioni lontane invece di 2 (0,884
  contro 0,840 su 2 semi; da confermare).
- **Un ritmo vero:** ora che la misura non si aggira, continuare un ritmo è un obiettivo
  che nessuna rete raggiunge. Candidati: un ritmo proprio della rete (ritardi con
  inibizione), attività spontanea (rumore interno, talamo), plasticità che impari il periodo.
- **Apprendimento interno:** una regola a tre fattori (Hebb modulato da un segnale globale di
  ricompensa), perché la rete usi ciò che ricorda senza un lettore esterno.
- Le altre due leggi di plasticità dell'originale, provate sui compiti.
- Compiti di **coordinazione** fra moduli, gli unici in cui fibre dedicate fra i moduli
  potrebbero servire.
- Dalla proposta originale "bRain" (2017): crescita della rete dal genoma, connessioni
  asimmetriche, un'ecologia di problemi-preda al posto di una fitness fissa.

## 8. Disponibilità di codice e dati

Codice, configurazioni, script di ogni esperimento, dati grezzi (`.jsonl`) e tracce (`.npy`)
sono nel repository del progetto. Ogni esperimento ha una cartella in `docs/esperimenti/` con
un README che riporta versione del codice, hardware, impostazione, risultati e il comando per
rigenerarli. Gli stati di riferimento sono fissati con i tag git `baseline-2026-12-03`,
`-05`, `-06`, `-07` e `-08`. La rete di riferimento finale è descritta da
`configs/baseline5-moduli-lenta.toml` (popolazione lenta) più la classe `Mista` di
`docs/esperimenti/2026-12-08-due-popolazioni/popolazioni.py` (popolazione veloce).

## Riferimenti

- Atiya, A. F., Parlos, A. G. (2000). New results on recurrent network training: unifying
  the algorithms and accelerating convergence. *IEEE Transactions on Neural Networks*
  11(3): 697–709.
- Bertschinger, N., Natschläger, T. (2004). Real-time computation at the edge of chaos in
  recurrent neural networks. *Neural Computation* 16(7): 1413–1436.
- Dambre, J., Verstraeten, D., Schrauwen, B., Massar, S. (2012). Information processing
  capacity of dynamical systems. *Scientific Reports* 2: 514.
- Hoerl, A. E., Kennard, R. W. (1970). Ridge regression: biased estimation for
  nonorthogonal problems. *Technometrics* 12(1): 55–67.
- Jaeger, H. (2001). The "echo state" approach to analysing and training recurrent neural
  networks. GMD Report 148.
- Jaeger, H. (2002). Short term memory in echo state networks. GMD Report 152.
- Lukoševičius, M., Jaeger, H. (2009). Reservoir computing approaches to recurrent neural
  network training. *Computer Science Review* 3(3): 127–149.
- Lukoševičius, M. (2012). A practical guide to applying echo state networks. In *Neural
  Networks: Tricks of the Trade*, 2ª ed., LNCS 7700, Springer, 659–686.
- Maass, W., Natschläger, T., Markram, H. (2002). Real-time computing without stable states:
  a new framework for neural computation based on perturbations. *Neural Computation*
  14(11): 2531–2560.
- McWhorter, A. L. (1957). 1/f noise and germanium surface properties. In *Semiconductor
  Surface Physics*, University of Pennsylvania Press.

## Appendice A. Gli esperimenti

| n. | data | domanda | esito principale |
|---|---|---|---|
| 1 | 2 dic | quali parametri tengono viva la rete? | 110 reti su 120 si congelano; l'inibizione regola il caos |
| 2–4 | 2–3 dic | GA sullo spettro EEG, giri 1–3 | tre imbrogli; tetto a 0,55, nessun fondo 1/f |
| 5 | 3 dic | il limite dipende dalla scala? | no, è strutturale: nessun processo lento; baseline 1 |
| 6–7 | 3 dic | una membrana con memoria porta l'1/f? | sì: α regola la pendenza, ricetta con stati up/down |
| 8 | 3 dic | fitness v4, robustezza | ricetta fragile: 5 run su 20 da EEG |
| 9 | 3 dic | velocità | backend Numba 5–7 volte più veloce |
| 10 | 3 dic | GA robusto a 32³ | nessuna rete robusta; quarto imbroglio (rampa) |
| 11–12 | 3 dic | le reti da EEG ricordano e calcolano? | no: memoria e calcolo massimi in reti ordinate ma vive |
| 13 | 3 dic | EEG e memoria insieme? | zone disgiunte; quinto imbroglio; "sincronia contro diversità" |
| 14 | 4 dic | EEG sotto carico | le prestazioni le predice il bordo del caos sotto carico (−0,76), non l'EEG |
| 15 | 4 dic | α eterogeneo | spettro verso 1/f, ma ampiezza minuscola |
| 16–17 | 4 dic | talamo comune | EEG e memoria insieme, ma l'EEG è l'ingresso copiato |
| 18 | 4 dic | GA sulle prestazioni | ricetta stretta, MC 27 |
| 19 | 4–5 dic | scala 32³–48³ | la memoria cresce con la rete; baseline 2 |
| 20 | 5 dic | compiti lunghi | conflitto breve/lungo; memoria lunga nella soglia |
| 21 | 5–6 dic | GA sulla batteria completa | nessuna rete migliore su entrambi i fronti |
| 22 | 6 dic | la soglia è la causa della memoria lunga? | due magazzini ridondanti, soglia e Hebb; baseline 3 |
| 23 | 6 dic | ritardi di conduzione | ritmi collettivi propri, regolari; nessun EEG |
| 24 | 6 dic | ritardi e compiti | i ritardi aiutano, l'intorno denso costa; resta 1 livello |
| 25 | 6 dic | sequenze | ordine solo agli estremi (posizione seriale) |
| 26 | 6–7 dic | connessioni lontane | MC fino a 49, ma memoria lunga persa |
| 27 | 7 dic | ritardi eterogenei per sinapsi | 0,84 a 16³, 0,86 a 32³; baseline 4 |
| 28 | 7 dic | memoria breve con ritardi fino a 300 | MC300 fino a 64,5; nuovo punteggio S v2 |
| 29–30 | 7–8 dic | GA con i geni dei ritardi e conferma | tre famiglie; la lunga 0,818 a 32³ |
| 31 | 8 dic | due popolazioni | ogni miscela batte le reti pure (0,856 contro 0,80) |
| 32 | 8 dic | moduli e scala | 0,893 a 32³ |
| 33 | 8 dic | conferma su semi nuovi | 0,894 su 4 semi; baseline 5 |
| 34 | 8–9 dic | moduli isolati, lettura per modulo | il confine conta poco; due magazzini letti insieme |
| 35 | 9 dic | moduli più piccoli e numerosi | la forma conta poco |
| 36 | 9 dic | il ritmo nel silenzio è vero? | no, è un orologio; ritmo v2; baseline 5 a 0,730 |

## Appendice B. Le reti di riferimento

| baseline | data | rete | 16³ | 32³ | 32³, ritmo v2 | cosa aggiunge |
|---|---|---|---|---|---|---|
| 1 | 3 dic | modello originale | — | — | — | reti vive e debolmente caotiche, nessun processo lento |
| 2 | 5 dic | prestazioni (guadagno 3,88, α 1) | 0,593 | — | — | calcolo al bordo del caos |
| 3 | 6 dic | α 0,1–1 | 0,671 | 0,703 | — | memoria lunga |
| 4 | 7 dic | α 0,1–1 con J 2 | 0,748 | 0,789 | 0,623 | memoria breve e lunga insieme sopra 0,8 (S v1) |
| 5 | 8 dic | moduli 50/50 | 0,856 | 0,894 | **0,730** | due popolazioni, S v2 0,86 e L 0,93 |

Punteggi (S v2 + L)/2 sulla batteria degli esperimenti 29 in poi, medie sui semi. Le baseline
2 e 3 sono rivalutate con questa batteria nell'esperimento 29: la baseline 2 con η 0,5, e la
baseline 3 a 32³ su una versione successiva. La baseline 1 non è misurata su questa batteria.
L'ultima colonna rifà il solo compito ritmo con la misura v2 (esperimento 36).
