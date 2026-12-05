# Diario degli esperimenti

Il racconto del lavoro sul modello Python di AutCell, esperimento per esperimento: quale
era l'obiettivo, perché abbiamo fatto quell'esperimento, cosa abbiamo trovato e come il
risultato ha deciso il passo successivo. I numeri e i dettagli sono nei report delle
singole cartelle e nella sintesi [`esperimenti/README.md`](esperimenti/README.md); qui
conta il filo del ragionamento.

Il diario si aggiorna **dopo ogni esperimento**.

## Gli obiettivi e come sono cambiati

| periodo | obiettivo | perché è cambiato |
|---|---|---|
| esp. 1 | una rete **viva** e **debolmente caotica** | quasi tutte le reti si congelavano: prima di tutto serviva una rete che non morisse |
| esp. 2–10 | una rete viva, al bordo del caos, con un'attività globale **simile a un EEG a riposo** (fondo 1/f, ritmi, burst) | trovata la vita e il caos debole, mancava la "firma" del cervello |
| esp. 11–12 | verificare che le reti "da EEG" sappiano **apprendere** (memoria, calcolo) | la ricetta EEG esisteva ma era fragile; prima di insistere, bisognava sapere se serviva a qualcosa |
| esp. 13 | una rete con spettro da EEG **e** memoria | le reti da EEG ricordavano poco: le due proprietà sembravano in conflitto |
| esp. 14–20 | reti che **eseguono bene i compiti**, e poi verificare se il loro EEG **sotto carico** è realistico | sei giri evolutivi sullo spettro "a riposo" hanno prodotto cinque imbrogli; i compiti sono più difficili da imbrogliare, e un cervello non è mai senza ingresso |

L'obiettivo di fondo non è cambiato: un modello che **somigli a un cervello** e che
**sappia apprendere**. È cambiato l'ordine: prima cercavamo la somiglianza (lo spettro) e
poi verificavamo l'apprendimento; ora partiamo dalla capacità di calcolo e verifichiamo
la somiglianza.

## Prima parte: il modello originale (2–3 dicembre)

### 1. Sweep a griglia
- **Obiettivo**: capire quali parametri tengono viva la rete.
- **Perché**: non sapevamo nulla del modello Python appena tradotto dal VB.NET; una
  griglia grezza è il primo passo.
- **Risultato**: 110 reti su 120 si congelano. Servono sigmoide ripida e refrattario
  breve; **l'inibizione è la manopola del caos**. Le reti vive hanno un ritmo di circa
  10 cicli.
- **Conseguenza**: sapevamo dove stanno le reti vive, ma lo spazio dei parametri (12+)
  era troppo grande per una griglia. Da qui l'algoritmo genetico.

### 2. Algoritmo genetico, giro 1
- **Obiettivo**: un'attività globale con lo spettro di un EEG.
- **Perché**: un GA esplora molti parametri insieme, "accoppiando" le reti migliori.
- **Risultato**: fitness 0,95, ma è il **primo imbroglio**: spettri quasi bianchi da reti
  fortemente caotiche. In più il calcolo di λ in `autcell lyapunov` era sbagliato in
  alcune modalità.
- **Conseguenza**: la fitness va calibrata su segnali sintetici e il caos va vincolato.
  **Lezione permanente: guardare sempre le tracce prima di credere a un punteggio.**

### 3. Giro 2 (fitness v2, cancello sul caos)
- **Obiettivo**: lo stesso, con una fitness onesta.
- **Perché**: correggere il giro 1.
- **Risultato**: niente più caos forte, ma un **tetto a 0,55**: ritmi e burst ci sono,
  il fondo 1/f no (β negativo). Un test suggeriva che la soglia additiva lo sbloccasse.
- **Conseguenza**: provare la soglia additiva.

### 4. Giro 3 (soglia additiva, fitness v3)
- **Obiettivo**: verificare se la soglia additiva porta l'1/f.
- **Perché**: il test del giro 2.
- **Risultato**: **secondo imbroglio** (alternanza alto/basso a ogni ciclo più una
  deriva); corretta la fitness (v3), il "β sbloccato" si rivela un artefatto. Tetto
  ancora a 0,55.
- **Conseguenza**: il limite non dipende dai parametri esplorati. Forse dalla
  dimensione della rete?

### 5. Reti più grandi (32³ e 48³)
- **Obiettivo**: capire se il limite dipende dalla dimensione.
- **Perché**: più neuroni, più fluttuazioni lente possibili; e un segnale "a elettrodo".
- **Risultato**: il caos **cresce con la dimensione**; nessun 1/f a nessuna scala.
- **Conseguenza**: il limite è **strutturale**: nel modello tutto avviene su scale di
  1–5 cicli, non c'è nessun processo lento. Abbiamo fissato la **baseline** (tag
  `baseline-2026-12-03`) e deciso di modificare il modello.

## Seconda parte: la membrana con memoria (3 dicembre)

### 6. Primo test della membrana
- **Obiettivo**: verificare se un processo lento porta l'1/f.
- **Perché**: la conclusione dell'esperimento 5. Il processo lento più semplice è un
  potenziale di membrana che integra nel tempo (`membrane_alpha`).
- **Risultato**: con un guadagno 2–4 volte più alto, **α regola la pendenza dello
  spettro**; con α ≈ 0,3–0,5 compare un vero fondo 1/f. Tetto superato (0,74).
- **Conseguenza**: un GA con α come gene.

### 7. Giro 4 (con la membrana)
- **Obiettivo**: trovare il compromesso tra guadagno, α e caos.
- **Perché**: il test 6 mostrava una zona buona ma stretta.
- **Risultato**: **la ricetta** (guadagno 18–33, α ≈ 0,3, inibizione 65%) con β 1,3–2 e
  **stati up/down**, come la corteccia nel sonno. Ma è fragile sui semi, e alcune reti
  "perfette" hanno una gobba invece di un 1/f.
- **Conseguenza**: correggere la fitness (terzo imbroglio sospetto) e verificare la
  robustezza.

### 8. Fitness v4
- **Obiettivo**: una fitness che non scambi una gobba per un 1/f.
- **Perché**: il sospetto del giro 4.
- **Risultato**: la v4 aggiunge la pendenza sotto il picco. La ricetta regge, ma solo
  **5 run su 20** con semi diversi sono davvero da EEG: è fragile.
- **Conseguenza**: servono run su più semi e più lunghi, quindi una simulazione più
  veloce.

### 9. Velocità
- **Obiettivo**: rendere possibili esperimenti 10 volte più grandi.
- **Perché**: un giro evolutivo sul Pi durava già ore.
- **Risultato**: backend Numba 5–7 volte più veloce; il Mac M1 8–9 volte più del Pi.
- **Conseguenza**: il GA robusto su 4 semi a 32³ diventa fattibile (sul Mac).

### 10. Giro 5, "GA robusta" a 32³
- **Obiettivo**: una ricetta da EEG che regga su 4 semi, a 32³.
- **Perché**: la fragilità dell'esperimento 8.
- **Risultato**: nessuna rete robusta. A 32³ la ricetta è troppo caotica e perde gli
  stati up/down; il transitorio dura ~4.000 cicli; il "migliore" è una **rampa lenta**
  (**quarto imbroglio**).
- **Conseguenza**: la fitness ha bisogno di una penalità per le derive (v5, ancora da
  fare). Ma soprattutto: prima di insistere sulla robustezza dello spettro, **conviene
  verificare se le reti "da EEG" sanno fare qualcosa**. Cambio di obiettivo.

## Terza parte: la capacità di apprendere (3–4 dicembre)

### 11. Memory capacity
- **Obiettivo**: le reti "da EEG" ricordano meglio gli ingressi?
- **Perché**: la teoria del reservoir computing dice che il bordo del caos è il regime
  migliore per ricordare e calcolare; volevamo verificarlo sul nostro modello.
- **Come**: un ingresso casuale nel 20% dei neuroni; un lettore lineare deve ricostruire
  gli ingressi passati dall'attività di 1.000 neuroni; MC = somma degli r² sui ritardi.
- **Risultato**: la memoria **cala con il caos**: massima nelle reti ordinate ma vive
  (MC ≈ 25), minima nella ricetta EEG (MC 3–5).
- **Conseguenza**: forse la memoria lineare non è il compito giusto; il caos potrebbe
  servire per i compiti non lineari.

### 12. Compiti non lineari
- **Obiettivo**: con compiti che richiedono calcolo (capacità quadratica, XOR ritardato,
  NARMA-10) il massimo si sposta verso il caos?
- **Perché**: in letteratura spesso succede.
- **Risultato**: no. Anche il calcolo è massimo nelle reti ordinate ma vive; la ricetta
  EEG è tra le peggiori.
- **Conseguenza**: spettro da EEG e capacità di calcolo sembrano in conflitto. Esiste
  una rete che abbia entrambi?

### 13. Giro 6 e mappa: EEG e memoria insieme
- **Obiettivo**: trovare una rete con spettro da EEG **e** memoria.
- **Perché**: la tensione emersa negli esperimenti 11–12.
- **Come**: un GA con fitness EEG × memoria, poi una mappa regolare di 728 run su
  guadagno × α × inibizione.
- **Risultato**: le due proprietà occupano **zone disgiunte**. Il GA, senza gradiente,
  ritrova le rampe (**quinto imbroglio**). La mappa trova che la memoria convive con un
  **ritmo** (oscillazione regolare) ma non con il fondo 1/f.
- **Ipotesi**: **sincronia contro diversità**. L'EEG è una media: fluttua solo se molti
  neuroni si muovono insieme. La memoria vuole neuroni diversi che tengano tracce
  distinte. Ogni grande fluttuazione collettiva cancella la traccia degli ingressi.
- **Conseguenza**: due strade. (a) Cambiare approccio: smettere di inseguire lo spettro
  "a riposo", ottimizzare i compiti e guardare l'EEG mentre la rete lavora (proposta di
  Daniele). (b) Trovare un modo di avere un fondo 1/f **senza sincronia**: costanti di
  tempo diverse per ogni neurone (effetto McWhorter).

## Quarta parte: prestazioni prima, EEG sotto carico (4 dicembre)

### 14. Prova pilota "EEG sotto carico"
- **Obiettivo**: le reti che eseguono meglio i compiti hanno, **mentre lavorano**, uno
  spettro più da EEG?
- **Perché**: la strada (a). I compiti si misurano su dati mai visti e non si imbrogliano
  facilmente; e un cervello non è mai senza ingresso. Prima del GA, una prova grezza
  sulla stessa griglia della mappa (364 run).
- **Risultato**: **nessuna correlazione** tra prestazioni ed EEG (−0,10 sotto carico).
  Le prestazioni le predice invece **la distanza dal bordo del caos sotto carico**
  (|λ|, correlazione −0,76). Le reti migliori (MC fino a 28) spesso sono congelate a
  riposo e si portano al bordo solo con l'ingresso; il loro spettro è piatto. Sotto
  carico compaiono fondi 1/f anche in reti ferme a riposo, ma ricordano poco.
- **Conseguenza**: la strategia "prima le prestazioni" funziona (gradiente vero, niente
  imbrogli), ma con i geni attuali un GA troverebbe solo reti dallo spettro piatto.
  Servono geni che possano dare un fondo 1/f senza sincronia: la strada (b).

### 15. α eterogeneo
- **Obiettivo**: dare alle reti che lavorano bene un fondo 1/f senza sincronia.
- **Perché**: l'ipotesi dell'esperimento 13 e la conclusione del 14. Una somma di filtri
  con costanti di tempo distribuite su più scale dà 1/f (McWhorter 1957); nel modello è
  un nuovo parametro, `neuron.membrane_alpha_min`: ogni neurone ha un suo α
  log-uniforme tra α_min e α_max.
- **Risultato** (240 run): l'idea funziona a metà.
  - Lo spettro sotto carico si inclina davvero verso 1/f (β da −1,25 a ≈ +1).
  - In più l'eterogeneità **porta le reti al bordo del caos**: reti a guadagno alto, caotiche
    con α omogeneo, diventano ordinate ma vive e rendono meglio.
  - Ma le fluttuazioni della media diventano minuscole (CV 0,0002–0,001): forma da EEG,
    ampiezza da rete silenziosa. È il prezzo dell'assenza di sincronia, perché la media
    cancella fluttuazioni indipendenti.
  - Forma da EEG e prestazioni restano in leggero conflitto (−0,31), e il miglior
    compromesso (forma 0,79, MC 17) vale per un seme solo.
- **Conseguenza**: la tensione "sincronia contro diversità" si sposta: ora la forma c'è,
  manca l'ampiezza. Un EEG vero è grande proprio perché grandi popolazioni sono un po'
  sincronizzate. Prossimi passi possibili:
  - aggiungere una sincronia **lenta e debole** sopra la dinamica asincrona (moduli
    accoppiati debolmente, o un ingresso comune lento come il talamo);
  - un GA sulle prestazioni con α_min e α_max come geni, che registri la forma dello
    spettro.

### 16. Talamo: una corrente comune lenta
- **Obiettivo**: riportare l'ampiezza delle fluttuazioni (persa con l'α eterogeneo) senza
  perdere la memoria.
- **Perché**: nel cervello la corteccia riceve dal talamo un ingresso condiviso, una delle
  sorgenti principali dell'EEG. Era l'opzione più "biologica" (scelta con Daniele).
- **Risultato** (192 run):
  - Un talamo debole e lento riporta l'ampiezza. Sulla rete migliore nei compiti dà EEG
    0,87 con prestazione 0,86 e MC 26 (senza talamo 0,87 e 27): per la prima volta EEG
    alto e prestazioni alte nella stessa rete. Il costo cresce con l'intensità del talamo.
  - Però lo spettro da EEG è soprattutto quello dell'ingresso: la "copia del talamo" è
    0,5–0,98. La rete aggiunge un ritmo (il suo picco di risonanza) sopra il fondo.
  - Con un talamo quasi bianco, solo le reti con α eterogeneo danno al segnale uno spettro
    che scende (β 0,5–0,9), e non abbastanza.
- **Conseguenza**: sincronia e memoria convivono **se la sincronia arriva da fuori ed è
  debole**. Il problema era la sincronia generata dalla rete stessa, che sovrascrive lo
  stato. Per un risultato più forte la rete dovrebbe produrre da sola il fondo 1/f a
  partire da un ingresso senza struttura. Prossimo passo: un GA sulle prestazioni con α
  eterogeneo e un talamo quasi bianco, registrando EEG e "copia del talamo".

### 17. Talamo 2: robustezza, talamo su una parte dei neuroni, anello chiuso
- **Obiettivo**: finire i test con il talamo esterno prima di toccare il modello
  (decisione di Daniele): il risultato della prova 16 regge su più semi? Costa meno se il
  talamo arriva solo a una parte dei neuroni? Se il talamo ascolta la corteccia, il fondo
  lo genera il sistema?
- **Perché**: la prova 16 aveva 2 semi soli e uno spettro in gran parte copiato
  dall'ingresso.
- **Risultato** (280 run):
  - La ricetta regge: la rete migliore nei compiti (g 4 α 1) con talamo k 0,05 e τ 20 ha
    EEG ≥ 0,7 in 8 semi su 8, con prestazione 0,76 e MC 22 (senza talamo 0,85 e 25).
  - Con il talamo su **metà dei neuroni** costa meno della metà: EEG ≥ 0,7 in 4 semi su
    4, prestazione 0,81, MC 24. È il miglior compromesso finora. Più canali su fette
    diverse invece costano di più.
  - Il talamo quasi bianco non basta: su 8 semi nessuna rete eterogenea arriva a 0,7.
  - Anello chiuso: inibitorio spegne le fluttuazioni (EEG 0, prestazioni intatte);
    eccitatorio genera da solo fluttuazioni lente (copia del rumore 0,02–0,2), ma è
    un'oscillazione regolare con periodo fissato dalla media mobile con cui
    standardizzavo l'attività, cioè un artefatto dell'anello, e costa molta memoria.
- **Conseguenza**: il talamo esterno su metà dei neuroni è la migliore "condizione
  ambientale" trovata. Il fondo resta copiato dall'esterno. Prossimo passo proposto: il
  GA sulle prestazioni con quel talamo fisso, oppure prima i ritardi di conduzione della
  proposta [bRain](proposte/2017-bRain.md).

### 18. GA sulle prestazioni (giro 7)
- **Obiettivo**: premiare solo le reti che eseguono meglio i compiti, nell'ambiente
  migliore trovato (talamo esterno sul 50% dei neuroni), e guardare il loro EEG.
- **Perché**: era la strada concordata dopo la prova 14 (prima le prestazioni, poi la
  somiglianza); le prove 16–17 avevano fissato l'ambiente.
- **Risultato** (15 generazioni, 882 run):
  - Il GA converge sulla rete di riferimento leggermente ritoccata: la migliore è
    g 3,88 inh 0,62 α 1, prestazione 0,85, MC 27, al bordo del caos (λ ≈ 0).
  - L'α eterogeneo sparisce dalla popolazione: per i compiti l'α omogeneo vince.
  - La maggior parte delle reti brave ha EEG ≥ 0,7 (163 run su 207), ma tra le reti buone
    prestazione ed EEG sono in leggero conflitto (−0,29), e nella zona migliore l'EEG
    varia molto tra vicini (0,55–0,85).
- **Conseguenza**: la ricetta per i compiti è chiara e stretta; l'EEG alto viene
  soprattutto dall'ambiente (il talamo). Prossimo passo: verificare se la ricetta regge a
  32³ e 48³ (esperimento 19, lanciato per la notte).

### 19. Scala: la ricetta del GA a 32³ e 48³
- **Obiettivo**: verificare se la ricetta delle prestazioni (prova 18) e l'EEG sotto
  talamo reggono su reti più grandi.
- **Perché**: nella prova 10 una ricetta trovata a 16³ cambiava regime a 32³; prima di
  costruire altro sulla ricetta bisognava sapere se dipende dalla dimensione.
- **Risultato** (76 run, 5 reti, 4 semi, 15.000 cicli):
  - La ricetta regge e la memoria cresce con la rete: MC 24–27 a 16³, 30–35 a 32³,
    33–36 a 48³. L'ordine tra le reti resta, ma il vantaggio della migliore del GA sul
    riferimento si riduce (+3,2 di MC a 16³, +1,0 a 48³).
  - Il talamo sul 50% costa sempre 2–2,5 di MC.
  - Senza talamo l'EEG è sempre 0: nelle reti grandi l'attività media è quasi piatta.
  - Con il talamo l'EEG è 0,95–1,00, ma il talamo spiega l'88–98% dell'attività: più la
    rete è grande, più l'EEG misura l'ingresso e non la rete.
- **Conseguenza**: con un ingresso esterno comune l'EEG v4 non dice più niente della
  rete. Per un fondo generato dalla rete serve una sorgente interna di fluttuazioni lente
  correlate. Le candidate: i ritardi di conduzione (proposta bRain) o un anello
  talamo–corteccia con un punto di lavoro fisso.

**Baseline 2 (5 dicembre).** Abbiamo fissato lo stato con il tag `baseline-2026-12-05`
(sintesi in [`esperimenti/README.md`](esperimenti/README.md#la-baseline-2-5-dicembre-2026)).
Il modello calcola bene al bordo del caos (MC fino a ~35 a 48³) ma non genera da solo un
EEG mentre calcola: senza ingresso comune l'attività media è piatta, con il talamo è
l'ingresso copiato. Il passo successivo cambia il modello: i ritardi di conduzione.

### 20. Compiti lunghi
- **Obiettivo**: la baseline di tutti i compiti, vecchi e nuovi. I nuovi durano centinaia
  di cicli: accumulo di evidenze, memoria di lavoro con distrattori, ritmo con
  continuazione, contesto nascosto. Reti di tipo diverso, l'EEG misurato come conseguenza.
- **Perché**: Daniele ha chiesto di tenere l'EEG come conseguenza e non come obiettivo; i
  compiti di prima guardavano indietro al massimo ~50 cicli (0,1–0,2 s), mentre i ritmi del
  cervello servono su tempi più lunghi.
- **Risultato** (140 run, 5 reti, 4 semi, più due controlli):
  - Tutte le reti ricordano gli eventi per centinaia di cicli, molto oltre la loro MC; il
    controllo del caso è pulito.
  - Sui tempi lunghi la classifica si ribalta: vincono le reti con α eterogeneo (memoria di
    lavoro 0,92–0,97 a 400–700 cicli, accumulo r² 0,80–0,87 su 800 cicli), che sui compiti
    brevi perdevano. Memoria breve e lunga sono in conflitto.
  - La memoria lunga non sta nei pesi (con Hebb congelato resta quasi uguale: la mia prima
    ipotesi era sbagliata) ma nelle variabili lente dei singoli neuroni. Nella rete delle
    prestazioni la sola soglia adattiva porta tutta l'informazione: la regola moltiplicativa
    dell'originale è quasi un integratore. Nelle reti eterogenee contribuisce anche la
    membrana lenta.
  - EEG come conseguenza: ancora no. Le reti migliori sui tempi lunghi hanno EEG 0–0,26.
- **Conseguenza**: i prossimi GA devono premiare insieme compiti brevi e lunghi; la soglia
  adattiva è un meccanismo di memoria da documentare nel modello. Per l'EEG servono
  coordinazione tra parti lontane o una struttura che la permetta (ritardi, moduli).

## Lezioni di metodo, in ordine di apparizione

1. **Guardare le tracce prima di annunciare un vincitore** (esp. 2; cinque imbrogli in
   sei giri).
2. Calibrare ogni fitness su segnali sintetici con risposta nota (esp. 3).
3. Ogni report dichiara versione del programma e hardware (esp. 5).
4. Verificare sempre su più semi: un singolo run inganna (esp. 7–8).
5. Scartare il transitorio, che a 32³ dura ~4.000 cicli (esp. 10).
6. Una fitness a prodotto o a minimo, quando vale quasi sempre 0, non dà direzione al GA
   (esp. 10, 13).
7. Prima di un GA, una mappa regolare: senza fitness da aggirare mostra com'è fatto lo
   spazio (esp. 13–14).
