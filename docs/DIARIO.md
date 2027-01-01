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
| esp. 14–21 | reti che **eseguono bene i compiti**, e poi verificare se il loro EEG **sotto carico** è realistico | sei giri evolutivi sullo spettro "a riposo" hanno prodotto cinque imbrogli; i compiti sono più difficili da imbrogliare, e un cervello non è mai senza ingresso |

L'obiettivo di fondo non è cambiato: un modello che **somigli a un cervello** e che
**sappia apprendere**. È cambiato l'ordine: prima cercavamo la somiglianza (lo spettro) e
poi verificavamo l'apprendimento; ora partiamo dalla capacità di calcolo e verifichiamo
la somiglianza.

## Cosa abbiamo scoperto finora (5 dicembre, dopo l'esperimento 20)

Una sintesi delle scoperte, dalle più solide alle più nuove. Ogni punto rimanda agli
esperimenti che lo sostengono; i dettagli sono più sotto e nei report.

1. **Il modello originale non ha nessun processo lento** (esp. 1–5). Tutto avviene su 1–5
   cicli, quindi nessuna combinazione di parametri dà un fondo 1/f. Il limite era
   strutturale. L'inibizione è la manopola del caos. Una membrana che integra nel tempo
   (α) basta a regolare la pendenza dello spettro (esp. 6–7).
2. **Un GA che insegue uno spettro lo imbroglia sempre** (esp. 2–13: cinque imbrogli in sei
   giri). Ha trovato rumore bianco, alternanze, gobbe e rampe lente. I compiti misurati su
   dati mai visti invece danno un gradiente vero e finora non sono stati imbrogliati
   (esp. 14–20).
3. **Si calcola meglio al bordo del caos, ma sotto carico** (esp. 11–14). Memoria e calcolo
   non lineare sono massimi nelle reti ordinate ma vive. Le prestazioni le predice la
   distanza dal bordo del caos misurata mentre la rete riceve l'ingresso (correlazione
   −0,76). Molte delle reti migliori a riposo sono ferme e si "accendono" solo con
   l'ingresso.
4. **Sincronia contro diversità** (esp. 13–19). Un EEG è una media e fluttua solo se molti
   neuroni si muovono insieme. La memoria invece vuole neuroni diversi che tengano tracce
   distinte, e una grande fluttuazione collettiva le cancella. È il risultato che torna in
   tutte le prove. Una sincronia **debole e venuta da fuori** (il talamo) convive con la
   memoria, ma allora l'EEG misura l'ingresso e non la rete (fino al 98% a 48³).
   **Sfumato dalla prova 23**: con i ritardi di conduzione la rete produce da sola un ritmo
   sincrono (χ² 0,94) e tiene comunque una memoria discreta (MC 15). Il ritmo però è un
   orologio regolare, non un EEG.
5. **La diversità tra neuroni dà la forma di un EEG senza sincronia** (esp. 15). Con
   costanti di tempo diverse per ogni neurone lo spettro si inclina verso 1/f (effetto
   McWhorter) e le reti si portano da sole al bordo del caos. Ma l'ampiezza è minuscola,
   perché fluttuazioni indipendenti si cancellano nella media.
6. **La memoria cresce con la rete** (esp. 19): MC 24–27 a 16³, 30–35 a 32³, 33–36 a 48³,
   con la stessa ricetta.
   **Esteso dalla prova 26**: anche le connessioni lontane con ritardo la fanno crescere,
   senza ingrandire la rete (MC 49 a 16³), ma a spese della memoria lunga.
7. **Memoria breve e memoria lunga sono in conflitto** (esp. 20). La rete migliore sui
   compiti brevi (MC 29) è superata sui compiti di centinaia di cicli dalle reti con α
   eterogeneo, che sui compiti brevi perdevano: memoria di lavoro 0,92–0,97 a 400–700
   cicli, accumulo su 800 cicli. Un GA che guarda solo i compiti brevi butta via capacità
   utili, e uno che li premia insieme (esp. 21) non trova reti migliori in entrambi: con i
   parametri attuali il conflitto è duro.
   **Sfumato dalla prova 27**: un ritardo diverso per ogni sinapsi alza la memoria breve
   della rete α 0,1–1 (MC 17,6 → 27) quasi senza toccare quella lunga ((S+L)/2 0,76 →
   0,84–0,85). Il bordo si sposta con un ingrediente strutturale, non con i 4 geni del GA.
  **Esteso dalle prove 29–30**: con i geni dei ritardi un GA trova reti che battono la
  baseline 4 su ogni seme nuovo. La migliore, a 32³, ha memoria lunga 0,95 e MC300 55. Il
  conflitto resta, spostato più in alto: la rete più forte sulla memoria breve (C2 180) ha
  memoria lunga 0,72.
  **Superato in parte dalla prova 31**: invece di cercare una rete che faccia tutto, si
  mettono nello stesso cubo una popolazione veloce e una lenta. Con il 25% di neuroni
  veloci la memoria breve sale e quella lunga resta intatta; ogni miscela batte entrambe
  le reti pure (fino a 0,856 contro 0,80). Il conflitto stava nel singolo neurone, non nel
  cubo. Con due moduli separati a 32³ la batteria arriva a **0,893** (prova 32): memoria
  breve 0,86 e lunga 0,93 nella stessa rete.
8. **La memoria lunga sta nelle variabili lente dei neuroni o nei pesi, non nella sincronia** (esp. 20, 22).
   Con i pesi congelati resta quasi uguale. La porta in gran parte la soglia adattiva
   dell'originale, `θ ← θ·(1 + y/0,9 − 1/pr)`, che è quasi un integratore; nelle reti
   eterogenee contribuisce anche la membrana lenta. Era un ingrediente del modello
   originale di cui non conoscevamo il ruolo, e nel cervello ha analoghi (adattamento
   della frequenza di scarica, plasticità intrinseca).
   **Corretto dalla prova 22**: la soglia non è l'unico magazzino. Se la si fa dimenticare,
   la memoria la tengono i pesi di Hebb; togliendo entrambi va al caso. Sono due magazzini
   ridondanti, e il controllo della prova 20 (pesi fermi, soglia intatta) non poteva vederlo.
9. **La risposta alla domanda di fondo, per ora, è no** (esp. 14, 18–20). Le reti più brave
   nei compiti, brevi o lunghi, non hanno un EEG da cervello reale, e spingere verso l'EEG
   peggiora i compiti. L'EEG compare solo quando l'ingresso è già sincrono: un talamo
   comune, un ritmo imposto.

**Che cosa ne segue.** I punti 4, 8 e 9 dicono la stessa cosa: finché ogni neurone lavora
per conto suo, la rete calcola e ricorda ma non produce un segnale collettivo. Nel
cervello l'EEG nasce da popolazioni **coordinate** su grandi distanze. Per vederlo emergere
servono probabilmente due cose che oggi mancano:
- una struttura che renda possibile la coordinazione: i ritardi di conduzione o i moduli
  della proposta [bRain](proposte/2017-bRain.md);
- compiti che la richiedano, cioè che mettano in relazione parti lontane della rete.

In più, nei controlli della prova 20 l'apprendimento Hebb locale conta poco: la proposta
[a tre fattori](proposte/2026-12-05-tre-fattori.md) è la strada per un apprendimento
guidato da un segnale globale.

Questa sezione si riscrive quando una scoperta cambia.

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

### 21. GA sulla batteria completa
- **Obiettivo**: una rete brava insieme nei compiti brevi e in quelli lunghi, con l'EEG
  misurato come conseguenza.
- **Perché**: la prova 20 aveva mostrato che il GA della prova 18, guardando solo i compiti
  brevi, aveva scartato l'α eterogeneo, il migliore sui lunghi.
- **Risultato** (6 generazioni, 64 reti, più una conferma su 4 semi con i run lunghi):
  - il GA migliora la rete tipica (0,41 → 0,70) ma non la migliore: il suo vincitore, su 4
    semi, è dietro alla α 0,1–1 della prova 20 (0,748 contro 0,766). Il vantaggio su 2 semi
    era rumore;
  - nessuna rete ha insieme brevi e lunghi sopra 0,8: con questi 4 geni il conflitto è duro;
  - sorpresa: la ricetta delle prestazioni con α 0,91 invece di 1 tiene la memoria breve
    (MC 28) e porta la memoria di lavoro a 400–700 cicli da 0,59 a 0,86;
  - EEG ancora assente (≤ 0,14 nelle migliori; correlazione con il punteggio −0,09).
- **Conseguenza**: il bordo breve/lungo non si sposta cercando meglio, servono ingredienti
  nuovi. Prima la prova causale sulla soglia (22), poi i ritardi di bRain (23). Lezione di
  metodo confermata: un vincitore su 2 semi va sempre ricontrollato su più semi e run
  lunghi prima di adottarlo.

### 22. La soglia come causa della memoria lunga
- **Obiettivo**: capire se la soglia adattiva è la causa della memoria lunga, e non solo un
  posto dove la si legge.
- **Perché**: la prova 20 aveva visto la memoria nella soglia; la prova 21 aveva mostrato
  che con i 4 geni attuali il bordo breve/lungo non si sposta, quindi servono ingredienti
  nuovi.
- **Come**: due parametri nuovi del modello, la velocità η e la perdita λ della soglia
  (default identici all'originale); 2 reti × 7 condizioni × 4 semi × 3 compiti, più un
  controllo con Hebb spento.
- **Risultato**:
  - la perdita fa calare la memoria a 400–700 cicli fino a λ 1/100 (0,54 → 0,32 nella rete
    delle prestazioni), ma con λ 1/20 (soglia che dimentica in 20 cicli) la memoria torna, e
    nella rete del GA sale a 0,89;
  - il controllo spiega perché: con la soglia che dimentica la memoria la tengono i **pesi
    di Hebb**. Togliendo soglia **e** Hebb va esattamente al caso (8 prove su 8). Con la
    soglia intatta i pesi non servono. Due magazzini ridondanti;
  - η 2 rende le reti caotiche e toglie tutta la memoria; η 0,5 tiene MC 29 e porta la
    memoria lunga a 0,61;
  - EEG invariato (0–0,24).
- **Conseguenza**: la scoperta 8 va corretta (fatto sopra). η e λ diventano geni per i GA;
  due ricette da provare sulla batteria completa (prestazioni con η 0,5, rete del GA con
  λ 1/20). Per bRain conta che i pesi di Hebb siano un magazzino della memoria: è una
  memoria distribuita sulla rete. Lezione di metodo: un controllo che toglie un solo
  meccanismo non esclude un meccanismo ridondante; quando un risultato contraddice la
  previsione, cercare il secondo magazzino prima di concludere.

**Baseline 3 (6 dicembre).** Abbiamo fissato lo stato prima di bRain con il tag
`baseline-2026-12-06` (sintesi in [`esperimenti/README.md`](esperimenti/README.md#la-baseline-3-6-dicembre-2026)).
La rete α 0,1–1 a 32³ è la migliore mai misurata sulla batteria completa (0,810: memoria di
lavoro ~1 a 700 cicli, ritmo nel silenzio 0,99, MC 22). Le ricette nuove della prova 22:
η 0,5 vale quanto α 0,91 (0,756), λ 1/20 perde il ritmo (0,643). Il conflitto breve/lungo e
l'assenza di EEG restano: il passo successivo sono i ritardi di conduzione.

**Baseline 4 (7 dicembre).** Dopo la conferma della prova 27 abbiamo fissato la nuova
ricetta con il tag `baseline-2026-12-07` e `configs/baseline4-alfa-j2.toml`: la α 0,1–1
con ritardi eterogenei di 1–3 cicli per sinapsi. Batteria completa 0,84 a 16³ (6 semi) e
**0,86 a 32³**, contro 0,75 e 0,79 senza. Per la prima volta S e L stanno insieme sopra 0,8:
il conflitto breve/lungo non era un limite duro. Restano l'ordine e l'EEG.

### 23. bRain, primo passo: i ritardi di conduzione
- **Obiettivo**: vedere se i ritardi di conduzione fanno nascere ritmi collettivi propri,
  cioè un segnale prodotto dalla rete e non copiato da un ingresso.
- **Perché**: le scoperte 4, 8 e 9 dicono che neuroni che lavorano ciascuno per conto suo
  non producono un segnale collettivo. I ritardi con l'inibizione sono il meccanismo
  classico delle oscillazioni di rete (proposta bRain, punto 5). Il modello li aveva già,
  ma tutti gli esperimenti usavano 1 livello (ritardo 1 ovunque).
- **Come**: 1, 2 e 3 livelli (26, 124, 342 vicini), con i ritardi veri e senza (stessi vicini,
  ritardo 1: opzione nuova `grid.delays`); guadagno ricalibrato g·√(26/K)·c con c fino a 8
  (4 e 8 aggiunti a metà notte, perché fino a c 2 le reti a 2 livelli erano tutte ferme a
  riposo); 2 reti, 144 run. Misure a riposo (ritmo, sincronia χ²) e sotto carico.
- **Risultato**:
  - senza ritardi un intorno grande dà solo l'alternanza a periodo 2 di tutti i neuroni
    (χ² 0,86–1) e la memoria crolla;
  - **con i ritardi la rete genera da sola un ritmo collettivo** di periodo 4–5 cicli, che si
    allunga con i ritardi; a 3 livelli quasi tutto sincrono (χ² 0,94), con MC 15;
  - è un orologio regolare (righe strette con armoniche), non un fondo da EEG: EEG v4 0;
  - i ritardi aiutano la memoria rispetto allo stesso intorno senza ritardi (MC 22 contro
    14, 24 contro 3), ma nessuna struttura supera 1 livello (MC 29);
  - indizio: a 2 livelli con ritardi, appena sotto l'accensione, un fondo "a raffiche" sotto
    carico, con EEG 0,52 su 3 semi e MC 24, senza talamo, senza derive nelle tracce;
    ampiezza piccola (1%);
  - la rete con α eterogeneo non oscilla mai: la membrana lenta smorza.
- **Conseguenza**: bRain funziona nel senso previsto (ritmi propri), ma per un EEG manca la
  variabilità. Prossimi passi: mappa fine attorno al fondo a raffiche a 2 livelli, anche a
  32³; ritardi eterogenei per rompere l'orologio; compiti lunghi con i ritardi. Lezione di
  metodo: la scala di un parametro va controllata sui primi run e allargata subito se non
  arriva alla zona interessante, prima di spendere ore sulle strutture più costose.

### 24. bRain, secondo passo: i ritardi e i compiti
- **Obiettivo**: capire se i ritardi di conduzione aiutano o danneggiano i compiti brevi e
  lunghi. Dal 6 dicembre le capacità sono l'obiettivo, l'EEG un obiettivo secondario.
- **Perché**: la prova 23 aveva misurato ritmi e memoria breve, non la batteria completa;
  prima di costruire bRain sui ritardi bisogna sapere che cosa costano.
- **Come**: le due reti di riferimento della baseline 3 (prestazioni e α 0,1–1), 1 livello
  contro 2 livelli con e senza ritardi, c = 1–3, 2 semi, batteria della prova 21 (144 run).
- **Risultato**:
  - a parità di vicini i ritardi **aiutano**: più memoria breve (MC 21–25 contro 9–14) e
    nessuna alternanza a periodo 2, che senza ritardi azzera i compiti (punteggio 0,19);
  - ma **1 livello vince sempre**: il migliore dei 2 livelli fa 0,61 contro 0,71
    (prestazioni) e 0,61 contro 0,78 (α 0,1–1);
  - il danno più grande è il ritmo nel silenzio (0,93 → 0,05–0,08 nella rete α) e la
    memoria lunga: con 124 vicini le differenze tra neuroni si diluiscono;
  - il fondo a raffiche sotto carico si riproduce (EEG 0,52–0,54, 4 run su 6), con la
    stessa firma (β ≈ −2, ampiezza 1%) e con una perdita sui compiti.
- **Conseguenza**: i ritardi non sono un costo, l'intorno denso grande sì. Per bRain:
  intorno locale piccolo più **poche connessioni lontane con ritardo** (anticipare la
  fase B del piano), con il compito di sequenze come banco di prova.

### 25. bRain, terzo passo: le sequenze
- **Obiettivo**: il riferimento sulle sequenze delle reti a 1 livello, prima delle
  connessioni lontane con ritardo.
- **Perché**: il punto 5 della proposta bRain chiedeva sequenze; la batteria misurava
  solo **quale** simbolo è arrivato, mai **in che ordine**.
- **Come**: due compiti nuovi. Ordine: A B C D in ordine casuale, uno ogni 10 o 40 cicli,
  il lettore dice chi era in ogni posizione (caso 0,25). Secondo ordine: A B A C, dopo A
  dire B o C (caso 0,5). Le 5 reti di riferimento della baseline 3 a 16³ (4 semi) e α 0,1–1
  a 32³ (2 semi), 88 run da 60.000 cicli.
- **Risultato**:
  - tutte ricordano l'ordine sopra il caso (0,44–0,59), con la curva a U della
    **posizione seriale**: primo e ultimo simbolo bene (0,55–0,90), quelli in mezzo poco
    (0,26–0,40);
  - il ricordo dell'ordine svanisce in 150–300 cicli; simboli più distanziati aiutano;
  - classifica come la memoria lunga: α 0,1–1, η 0,5 e α 0,91 davanti, prestazioni
    ultima; 32³ non migliora;
  - il secondo ordine è a ~1 per tutte: troppo facile, basta la memoria di lavoro;
  - EEG alto solo dove lo impone il ritmo dei simboli (picco a 1/10 cicli⁻¹, ampiezza 1%).
- **Conseguenza**: la memoria a tracce dei singoli neuroni tiene i simboli ma non l'ordine
  tra di essi. Le posizioni centrali dell'ordine sono il banco di prova delle connessioni
  lontane con ritardo (prossimo passo); il secondo ordine va reso più difficile.

### 26. bRain, quarto passo: le connessioni lontane
- **Obiettivo**: alzare le posizioni centrali dell'ordine (prova 25) con poche connessioni
  lontane con ritardo sopra l'intorno di 1 livello. Criterio: posizioni 2–3 sopra 0,4.
- **Perché**: la prova 24 aveva mostrato che l'intorno denso grande costa, e una catena di
  ritardi è una memoria ordinata per costruzione.
- **Come**: opzione nuova `grid.long_range` (M sinapsi lontane per neurone, distanza 4–7,
  ritardo = distanza; controllo con ritardo 1 e le stesse sinapsi); α 0,1–1 e prestazioni
  η 0,5, M 0/4/8/16, 3 semi, ordine, terzo ordine più difficile e batteria (216 run).
- **Risultato**:
  - l'ordine **peggiora** con qualunque M, con e senza ritardo (posizioni 2–3 0,40 →
    0,32–0,37; terzo ordine 0,98 → 0,75–0,85): criterio non raggiunto;
  - sorpresa: con il ritardo vero la **memoria breve sale molto**, MC 28,8 → 41 → 48 → 49
    (M 4/8/16) nella rete delle prestazioni, S 0,92; con ritardo 1 nessun guadagno. Le
    connessioni lontane lente fanno da linee di ritardo distribuite. 49 è vicino al tetto
    della misura (51), quindi il guadagno vero può essere maggiore;
  - il prezzo è la memoria lunga (0,93 → 0,46–0,59 nella rete α) e il ritmo nel silenzio:
    (S+L)/2 non migliora, α M 4 pari (0,76);
  - nella rete delle prestazioni un lettore sulla sola soglia ricorda l'ordine quanto gli
    stati; EEG invariato.
- **Conseguenza**: le connessioni lontane non sono la strada per l'ordine, ma il ritardo è
  l'ingrediente che conta per la memoria breve. Prova 27: ritardi eterogenei per sinapsi
  (da soli e con M 4); prova 28: MC con ritardi fino a 200. Lezione di metodo: un
  confronto parziale va fatto con il riferimento della stessa prova, non con una prova
  precedente (sui primi run M 16 sembrava un miglioramento).

### 27. bRain, quinto passo: i ritardi eterogenei
- **Obiettivo**: avere il guadagno di memoria breve della prova 26 senza perdere la memoria
  lunga.
- **Perché**: nella prova 26 a far salire la MC era il ritardo, e il costo sembrava venire
  dalle sinapsi lontane che mescolano le tracce dei neuroni. Un ritardo diverso per ogni
  sinapsi locale separa le due cose.
- **Come**: opzione nuova `grid.delay_jitter` (ritardo di base più 0–J cicli, fisso per
  sinapsi); J 2 e J 4, da soli e con M 4; stesse reti, semi e compiti della prova 26
  (144 run, riferimenti M0 e M4 dalla prova 26).
- **Risultato**:
  - nella rete α 0,1–1 J 2 alza la MC da 17,6 a 27 e i compiti brevi da 0,63 a 0,80, e
    tiene la memoria lunga (0,93 → 0,87) e il ritmo nel silenzio (0,93): (S+L)/2 da 0,76 a
    **0,84**, migliore su tutti e 3 i semi; con M 4 J 2 **0,85**. È il record della
    batteria, sopra la α 0,1–1 a 32³ (0,81), con una rete 8 volte più piccola;
  - a parità di MC i ritardi locali costano molto meno delle connessioni lontane (memoria
    lunga 0,87 contro 0,59): conferma che il costo era il mescolamento;
  - nella rete delle prestazioni la MC va al tetto della misura ma la memoria lunga
    crolla: (S+L)/2 scende. I ritardi aiutano le reti con memoria lunga e breve scarsa;
  - l'ordine non migliora (posizioni 2–3 0,36–0,39);
  - con J 4 la rete α produce un ritmo collettivo di periodo ~16 cicli (riga stretta): non
    è un EEG, EEG medio 0,10–0,14;
  - **conferma** (52 run, sola batteria): sui semi nuovi 3–5 J 2 dà 0,84 contro 0,74, meglio
    su tutti e 3 (6 semi su 6 in totale); a **32³** J 2 dà **0,86** contro 0,79 su entrambi i
    semi, il nuovo record. M 4 J 2 invece crolla sul seme 3 (0,65) per un'oscillazione
    collettiva lenta che cancella la memoria lunga: le connessioni lontane rendono la rete
    fragile. Anche M0 oscilla (periodo 10) sui semi 3 e 5, e J 2 spegne quell'oscillazione.
- **Conseguenza**: il conflitto breve/lungo (scoperta 7) non è duro: un ingrediente
  strutturale sposta il bordo. Ricetta **adottata** dopo la conferma: α 0,1–1 con
  `delay_jitter` 2, senza connessioni lontane; `delay_jitter` e M diventano geni per
  un GA. Prova 28 (MC con ritardi lunghi) necessaria: troppe reti sono al tetto della misura.

### 28. bRain, sesto passo: un metro più lungo per la memoria breve
- **Obiettivo**: misurare la memoria breve oltre il tetto della batteria (50), per
  distinguere le reti con i ritardi.
- **Perché**: nelle prove 26–27 molte reti avevano MC 47–50, attaccate al tetto; e S conta
  la MC solo fino a 25.
- **Come**: stesso ingresso del compito base, 30.000 cicli, ritardi fino a 300, lettori di
  500–4.000 neuroni, capacità non lineare di grado 2 (C2); 9 reti (α e prestazioni con M0,
  J2, J4, M4, M4 J2; α M0 e J2 a 32³), 25 run, controllo e verifica sul protocollo vecchio.
- **Risultato**:
  - la classifica cambia: prestazioni J 2 **MC300 64,5** (49 con la misura vecchia), α J 4
    59,6, la baseline 4 a 32³ **56,2** (39);
  - due forme di memoria: a scalino nelle reti delle prestazioni (ricordo perfetto fino a
    ~50 cicli, poi niente), a coda lunga nelle reti α (fino a ~200 cicli); la scala
    allunga la coda (oltre il ritardo 50: 7 a 16³, 17 a 32³);
  - il limite è la rete: da 1.000 a 4.000 neuroni letti la MC sale del 4–13%, mentre C2
    cresce molto (nelle α quasi il doppio) e satura a ~225 nelle prestazioni;
  - i ritardi aggiungono capacità lineare e non lineare insieme: lo scambio delle prove
    26–27 è con la memoria lunga, non fra queste;
  - EEG 0,81 in un run, ma è l'oscillazione di periodo 16 della α J 4: una riga stretta.
- **Conseguenza**: il punteggio S della batteria va rivisto (MC fino a 25 e misurata fino
  a 50 non vede la differenza fra 30 e 64): proposta MC300 su un tetto nuovo e C2 al
  posto di QC + XC, prima del GA con i geni dei ritardi.

### 29. bRain, settimo passo: il GA con i geni dei ritardi
- **Obiettivo**: lasciare che un GA combini ritardi eterogenei (J), connessioni lontane (M)
  e i geni dei neuroni (guadagno, inibizione, α, η) per alzare memoria breve e lunga insieme.
- **Perché**: le prove 26–27 hanno mostrato che i ritardi spostano il bordo breve/lungo, ma
  solo in poche combinazioni provate a mano. La prova 28 ha mostrato che il punteggio breve
  vecchio non vedeva più le differenze.
- **Come**:
  - punteggio breve v2 = media di MC300/60, C2/200 e 1 − NARMA (`short_score_v2`).
    Rivalutate con questo punteggio, le reti delle prove 26–28 cambiano poco in testa, ma
    la rete delle prestazioni J 2 non è più penalizzata;
  - GA a 16³ con 7 geni, popolazione 14, 6 generazioni. La generazione 0 contiene le 6 reti
    di riferimento. Fitness = media − dev. std su 2 semi di (S v2 + L)/2; 496 run, 10,5 ore.
- **Risultato**:
  - migliore **0,810** (α 0,04–0,49, η 0,58, J 4 M 5): memoria lunga 0,94 (memoria di
    lavoro 0,96, ritmo 0,98), MC300 52. Il migliore riferimento si ferma a 0,743, la
    baseline 4 a 0,709;
  - tre famiglie: **lunga** (quella del vincitore), **breve** (la rete delle prestazioni con
    J 4 M 2: S2 0,91, C2 182, ma ritmo nel silenzio 0,46) ed **equilibrata** (J 3 M 5);
  - tutte le reti sopra 0,75 hanno J 3–4. Le connessioni lontane convivono con la memoria
    lunga se α è basso e η ~0,55;
  - nessuna rete ha S2 e L sopra 0,8 insieme (correlazione −0,33 fra le reti buone);
  - EEG alto (fino a 0,85) solo nelle reti che calcolano poco.
- **Conseguenza**: prima di adottare qualcosa serve la conferma su semi nuovi (lezione
  della prova 21). Si conferma una rete per famiglia, perché le prime tre erano quasi
  identiche.

### 30. Conferma del GA con i ritardi
- **Obiettivo**: verificare che le reti del GA reggano su semi nuovi e a 32³.
- **Perché**: un vincitore su 2 semi può essere rumore (prova 21). La rete con connessioni
  lontane della prova 27 era crollata su un seme nuovo.
- **Come**: le reti lunga, breve ed equilibrata, più la baseline 4 e α M4 J2, a 16³ sui
  semi 2–5; la lunga e la baseline 4 anche a 32³ (semi 0–1). 96 run, 4 ore e 46 minuti.
- **Risultato**:
  - **tutte e tre le famiglie battono la baseline 4 su ogni seme**: breve 0,808 (la più
    stabile, peggiore 0,798), equilibrata 0,797, lunga 0,794, baseline 4 0,744;
  - a 32³ la lunga fa **0,818** contro 0,789, meglio su entrambi i semi: il record con il
    punteggio v2, con memoria lunga 0,95 e MC300 55;
  - l'ordine fra le famiglie cambia rispetto al GA: le loro differenze (0,014) sono rumore;
  - le due famiglie con M 5 oscillano sul seme 5 (periodo ~40 cicli): perdono soprattutto
    il ritmo nel silenzio, ma non crollano. α M4 J2 crolla di nuovo sul seme 3 (0,33), come
    nella prova 27. Le reti con M 0–2 non oscillano mai;
  - EEG ≈ 0 nelle reti buone.
- **Conseguenza**: i ritardi trovati dal GA sono un passo vero, il terzo dopo l'α eterogeneo
  e J 2. Da decidere la baseline 5. Le connessioni lontane vanno tenute sotto controllo con
  una misura delle oscillazioni. L'EEG resta assente nelle reti che calcolano bene.

### 31. Due popolazioni nello stesso cubo (bRain, fase B)
- **Obiettivo**: mettere insieme la rete breve e la rete lunga del GA in un solo cubo, con
  un solo lettore.
- **Perché**: il GA (prove 29–30) ha trovato due famiglie che si dividono il lavoro, la
  breve (S2 0,90, ritmo 0,45) e la lunga (L 0,94, S2 0,66). Nessuna rete aveva le due
  memorie insieme. Nel cervello convivono circuiti veloci e lenti.
- **Come**:
  - il modello ora accetta guadagno ed η per neurone (`Simulation.gain_map`,
    `th_rate_map`), come già α;
  - la rete parte dalla lunga (J 4 M 5); una parte dei neuroni prende i geni della breve
    (guadagno, η, α, inibizione, solo 2 connessioni lontane su 5);
  - quattro varianti: 25, 50 e 75% di neuroni veloci sparsi a caso, e 50% in due metà
    del cubo ("moduli"); batteria completa, semi 0–5, 97 run in 2 ore e mezza.
- **Risultato**:
  - **ogni rete mista batte entrambe le reti pure**: moduli 50 **0,856**, mista 25 0,847,
    mista 50 0,842, mista 75 0,837, contro 0,803 (breve) e 0,799 (lunga). Il seme
    peggiore di ogni mista è sopra la media delle pure;
  - con solo il 25% di neuroni veloci la memoria breve sale (S2 0,66 → 0,75) e quella
    lunga resta intatta (L 0,94, ritmo 0,97);
  - la frazione veloce sposta il compromesso quasi in linea retta (S2 0,75 → 0,86, L 0,94 →
    0,81) senza cambiare molto il punteggio;
  - due moduli separati rendono più di un impasto alla stessa quota (S2 0,85 contro 0,81);
  - la miscela spegne le oscillazioni della rete lenta (riga al massimo il 9% della
    potenza contro l'82%); EEG 0;
  - il controllo con la rete lenta pura ridà la prova 29 fino all'ultima cifra.
- **Conseguenza**: è il passo più grande dopo l'α eterogeneo. La baseline 5 sarà una rete a
  due popolazioni. Da provare: moduli al 25%, la scala 32³, un GA sui due insiemi di geni.

### 32. Moduli e scala
- **Obiettivo**: la curva dei moduli (25, 50, 75% di neuroni veloci) e le due popolazioni
  a 32³.
- **Perché**: nella prova 31 i moduli 50/50 avevano la media più alta. Restava da vedere se
  il guadagno regge con la scala, dove la rete lunga pura fa 0,818.
- **Come**: moduli 25 e 75 a 16³ (semi 0–5); moduli 50 e mista 25 a 32³ (semi 0–1);
  le altre reti dalle prove 29–31. 64 run, 4 ore.
- **Risultato**:
  - **a 32³ i moduli 50/50 fanno 0,893**, nuovo record della batteria (0,897 e 0,890):
    memoria breve 0,86, lunga 0,93, MC300 64. La lunga pura fa 0,818, la baseline 4 0,789;
  - con la scala i moduli guadagnano il doppio delle reti pure (+0,037 contro +0,019);
  - i moduli battono i neuroni sparsi a ogni quota (+0,01–0,02 a 16³, +0,03 a 32³);
  - nei moduli la quota conta poco (0,856–0,864); moduli 25 è la rete più stabile a 16³
    (seme peggiore 0,844);
  - nessuna oscillazione, EEG 0.
- **Conseguenza**: la baseline 5 sono due popolazioni in moduli. Va confermata su semi
  nuovi (a 32³ solo 2 semi). Poi: un GA sulle due popolazioni insieme, moduli più piccoli e
  numerosi, fibre fra i moduli.

### 33. Conferma dei moduli
- **Obiettivo**: confermare i moduli 50/50 a 32³ su semi nuovi, e provare a 32³ i moduli 25.
- **Perché**: il record della prova 32 (0,893) veniva da 2 soli semi. Le baseline precedenti
  sono state fissate solo dopo una conferma su semi nuovi.
- **Come**: moduli 50, moduli 25 e rete lunga pura a 32³, semi 2 e 3. 24 run, 4,5 ore.
- **Risultato**:
  - **i moduli 50/50 reggono**: 0,900 e 0,891 sui semi nuovi, 0,894 su 4 semi, con tutti i
    semi fra 0,890 e 0,900;
  - battono la rete lunga pura a ogni seme, di +0,074–0,083. Il guadagno è nella memoria
    breve (S2 0,69 → 0,86); la lunga cala appena (0,95 → 0,93);
  - a 32³ i moduli 25 fanno peggio (0,857): meno memoria breve, e sul seme 3
    un'oscillazione collettiva di periodo ~120 cicli con il 53% della potenza. Con metà dei
    neuroni veloci lo spettro resta largo;
  - nessuna deriva, nessun neurone fermo, EEG 0.
- **Conseguenza**: la baseline 5 è la rete a moduli 50/50. Per fissarla serve un modo di
  scrivere due popolazioni nella configurazione toml, che oggi non lo permette. Intanto è
  partita la prova 34: i moduli isolati (si aiutano attraverso il confine?) e la lettura
  di un solo modulo (cosa porta ciascuno?).

### 34. Moduli isolati e lettura per modulo
- **Obiettivo**: capire da dove viene il guadagno della baseline 5.
- **Perché**: i due moduli sono collegati. Il guadagno poteva venire dal loro dialogo
  attraverso il confine, oppure solo dal lettore che legge tutti e due.
- **Come**: moduli 50/50 a 32³, semi 0–1, in tre versioni: intatti, isolati (tutte le sinapsi
  fra veloce e lenta azzerate) e taglio casuale (lo stesso numero di sinapsi azzerate dentro i
  moduli). In ogni run, oltre al lettore solito, un lettore solo sulla lastra veloce e uno solo
  sulla lenta. 24 run, 7 ore. Un processo è stato ucciso per memoria piena: rifatto il run
  perso, poi 2 processi invece di 3.
- **Risultato**:
  - isolati 0,883 contro 0,893, e il taglio casuale 0,878: **il confine non vale più delle
    altre sinapsi**;
  - **ogni modulo ha il suo mestiere**: da solo il veloce ha S2 0,91 e L 0,77, il lento S2
    0,75 e L 0,95; letti insieme 0,893;
  - il confine passa qualcosa (il ritmo alla lastra veloce, memoria breve a quella lenta), ma
    nel lettore unico pesa poco;
  - nessuna oscillazione, EEG 0.
- **Conseguenza**: la baseline 5 funziona come due magazzini affiancati letti insieme. Le fibre
  fra i moduli hanno poco margine sui compiti di oggi.

### 35. Moduli più piccoli e numerosi
- **Obiettivo**: vedere se, a parità di quota e di geni, contano il numero e la forma dei moduli.
- **Perché**: nella corteccia i moduli sono tanti e piccoli, la baseline 5 ne ha due. Più
  moduli vogliono dire più contatto fra veloce e lenta: l'opposto della prova 34.
- **Come**: metà dei neuroni veloci a 32³, semi 0–1, in 4 lastre, in una scacchiera di 8 cubi
  16³ e in una di 64 cubi 8³. Il contatto passa dal 4% al 22% delle coppie di vicini. 24 run, 6
  ore, partiti da soli alla fine della 34.
- **Risultato**:
  - 2 lastre 0,893, 4 lastre 0,889, 8 cubi 0,883, 64 cubi 0,883: **la forma conta poco**;
  - la memoria breve è identica, la lunga cala appena con più contatto;
  - nessuna oscillazione, EEG 0.
- **Conseguenza**: la baseline 5 resta a 2 lastre. La disposizione è una manopola poco utile;
  il prossimo passo è un GA sui geni delle due popolazioni e sulla quota.

### 36. Il ritmo è un orologio

- **Obiettivo**: capire come la baseline 5 tenga un ritmo nel silenzio (0,98) se, guardata nel
  visualizzatore, senza compito si ferma.
- **Perché**: Daniele ha notato nel visualizzatore che "senza compito" l'attività si ferma.
  Misurata: la rete non muore, si congela a un punto fisso (attività 0,29, variazione 0) in
  ~50 cicli dopo l'ultimo ingresso.
- **Come**: analisi del lettore sul compito ritmo P 60 (periodi finti, rumore di lettura),
  calibrazione di un punteggio nuovo su sintetici, rivalutazione di 5 reti delle baseline 3–5
  a 32³ su 4 semi, con il backend MLX (portato per l'occasione alle due popolazioni).
- **Risultato**:
  - il "ritmo nel silenzio" è un **orologio**: la fase nel silenzio dipende solo dal tempo
    trascorso dall'ultimo battito, e il lettore lo ricava da variazioni di 10⁻⁵ mentre la rete
    si ferma (normalizza ogni neurone). Segue anche ritmi finti; crolla con rumore 0,001;
  - nuovo `score_rhythm_v2` (rumore 0,003 − periodo finto): oscillatori sintetici 0,9, orologi 0;
  - **tutte** le baseline 3–5 scendono da ~0,99 a 0,00–0,08. Con i battiti presenti il lettore
    funziona (0,95–0,97): seguire un ritmo sì, continuarlo da sole no;
  - le baseline 3 e 4 senza ingresso si muovono ancora (Δ ~10⁻³), la baseline 5 si congela.
- **Conseguenza**: la v2 sostituisce la v1 da qui in avanti. I punteggi delle prove 21–35 sono
  gonfiati di circa 0,16 (baseline 5 0,730 invece di 0,894, misurato rifacendo il ritmo), ma l'ordine fra le reti non
  cambia. Il ritmo nel silenzio diventa un obiettivo vero, non raggiunto da nessuna rete; come
  l'EEG, richiede attività propria della rete.

### 37. GA sulle due popolazioni

- **Obiettivo**: evolvere insieme i geni della popolazione veloce, della lenta e la quota,
  invece di accostare due reti evolute ciascuna da sola (baseline 5).
- **Perché**: le prove 34–35 hanno mostrato che conta leggere le due popolazioni insieme; i loro
  geni però non erano mai stati scelti per stare insieme. Con il ritmo v2 (prova 36) la
  batteria non premia più l'orologio.
- **Come**: GA a 14 geni, 32³, semi 0–1, 8 generazioni da 14 reti. Il primo giro sul Pi a 16³
  (con il ritmo v1) è stato fermato; il GA è passato su **Kaggle** con JAX
  (`BatchSimulation.from_simulations`), 2 T4: 672 run in 49 minuti.
- **Risultato**:
  - controllo: la baseline 5 rifà 0,733 e 0,725, come su MLX nella prova 36;
  - il vincitore fa 0,767 e 0,768 (+0,034), tutto in memoria breve (S v2 0,92, MC300 74);
  - direzione comune: popolazione lenta con guadagno più basso, quota intorno a 0,5;
  - L ferma a 0,61: il ritmo v2 vale 0 in tutte le reti buone;
  - due reti fra le prime sette oscillano sul seme 1, scartate guardando le tracce.
- **Conseguenza**: il vincitore diventa la **baseline 6** (provvisoria fino alla conferma sui
  semi 2–5). Vicino alla baseline 5 lo spazio dei geni è piatto: per andare oltre serve
  cambiare il modello, non i geni. Daniele decide di portare nel modello quello che si conosce
  in letteratura ([proposta del 9 dicembre](proposte/2026-12-09-modello-completo.md)).

### 38. Il rumore intrinseco

- **Obiettivo**: far muovere la rete senza ingresso con un rumore di fondo per neurone (passo
  M1 della proposta del 9 dicembre) e misurarne il regime con m.
- **Perché**: la baseline 5 a riposo si congela; in letteratura il rumore di fondo porta la
  rete nel regime riverberante della corteccia (m ≈ 0,98–0,995).
- **Come**: baseline 6 a 16³ sul Pi, semi 0–1, σ_n da 0 a 1 (più guadagno ×0,85 e ×1,15),
  batteria della prova 37 con il rumore acceso più 15.000 cicli di riposo.
- **Risultato**:
  - senza rumore 0,766, come a 32³;
  - con σ 0,01 il punteggio scende a 0,431, con σ 0,1 a 0,192; la memoria lunga sparisce per
    prima;
  - a riposo con il rumore m ≈ 0,32 a ogni σ: la rete spegne le perturbazioni in un ciclo e
    l'attività media resta piatta; nessun EEG;
  - la m ≈ 1 senza rumore è un artefatto della deriva lenta verso il punto fisso.
- **Conseguenza**: la baseline 6 calcola con una dinamica deterministica e contrattiva; il
  rumore additivo la rende sorda, non viva. Il rumore resta spento; l'attività spontanea va
  cercata in un meccanismo interno (prova 39: STP, NMDA, normalizzazione, connessioni per
  neurone).

### 39. Una aggiunta alla volta

- **Obiettivo**: vedere che cosa fa ciascuna aggiunta del modello (STP, normalizzazione,
  connessioni lontane per neurone, NMDA) da sola alla baseline 6.
- **Perché**: prima di un GA sui geni nuovi serve sapere quali aggiunte cambiano qualcosa e in
  che direzione.
- **Come**: baseline 6 a 16³ sul Pi, semi 0–1, valori tipici della letteratura (tempi presi come
  cicli), batteria v2 più 15.000 cicli di riposo.
- **Risultato**:
  - nessuna aggiunta batte la baseline 6 (0,766) in modo netto;
  - le due STP distruggono la batteria, perché con l'attività della rete (~0,27 per ciclo) le
    sinapsi vanno a regime e cambiano il guadagno effettivo (×0,14 depressione, ×1,5
    facilitazione);
  - la STP che facilita dà la **prima attività spontanea senza rumore**, asincrona e irregolare,
    ma caotica;
  - la normalizzazione porta L a 0,62 (record con il ritmo v2) a spese della memoria breve; NMDA
    fa il contrario (MC300 69,6); le lontane per neurone aiutano appena.
- **Conseguenza**: i valori della letteratura vanno riportati alla scala di AutCell. Prossima
  prova: STP con il guadagno compensato, per vedere se l'attività spontanea può convivere con la
  memoria.

### 40. Imparare da un premio

- **Obiettivo**: vedere se la regola a tre fattori (M6) fa imparare alla rete un compito solo con il
  premio, senza un lettore addestrato.
- **Perché**: è il pezzo che manca perché la rete *impari* e non solo ricordi; è il modo in cui la
  dopamina guida l'apprendimento.
- **Come**: un'associazione A→X, B→Y (due stimoli, due gruppi d'uscita nella rete), premio ±1 meno
  l'atteso per stimolo, esplorazione sulle uscite o rumore intrinseco, 400 prove, semi 0–1, 16³.
  Aggiunta la traccia `"noise"` (perturbazione dei nodi). Più una diagnosi con pesi cambiati a mano.
- **Risultato**:
  - nessuna condizione impara: le sonde restano al livello del controllo;
  - il premio segue l'esplorazione (il segnale c'è), ma i pesi si muovono nella direzione sbagliata
    o si svuotano;
  - anche la soluzione ideale messa a mano sposta la risposta di poco (0,006), e Hebb con l'oblio la
    cancella in 500–2.000 cicli.
- **Conseguenza**: M6 nella rete così com'è non basta. **Proposta da decidere con Daniele**:
  1. uno strato d'uscita piccolo, fuori dal cubo, con sinapsi plastiche dal cubo e senza soglia
     omeostatica, dove la regola ha leva (Hoerzer e colleghi 2014);
  2. sulle sinapsi modulate la regola a tre fattori al posto di Hebb, o un oblio più lento;
  3. passi che non svuotino i pesi (normalizzazione M4, o segno libero sulle sinapsi modulate).
### 41. STP compensata

- **Obiettivo**: capire se la plasticità a breve termine serve quando il suo effetto sul guadagno
  viene tolto.
- **Perché**: la prova 39 l'aveva bocciata, ma con una spiegazione di scala (efficacia a regime
  0,14 o 1,5) che andava verificata prima di scartarla.
- **Come**: guadagno solo ricorrente × k e ingresso dei compiti ÷ k, con k attorno a 1/efficacia;
  baseline 6 a 16³ sul Pi, semi 0–1, batteria v2 più riposo.
- **Risultato**:
  - la facilitazione compensata torna a 0,62–0,66 (da 0,147) e porta **MC300 a 74,5**, il massimo
    finora, ma la memoria di lavoro scende (0,20–0,42) e a riposo la rete si congela di nuovo;
  - un po' sopra la compensazione (k 0,80) la rete **oscilla da sola, senza rumore**, con righe
    spettrali nette (periodo 6–10 cicli, EEG 0,19), ma ignora l'ingresso e la batteria crolla;
  - la depressione resta dannosa per ogni k: con questi tempi la sinapsi trasmette solo i
    cambiamenti di attività, non i livelli.
- **Conseguenza**: la facilitazione è un magazzino di memoria breve vero, e vicino alla
  biforcazione dà un ritmo proprio. k, U e τ_f vanno al GA, cercando un ritmo debole con la memoria
  intatta. La depressione si mette da parte.

### 42. Combinazioni

- **Obiettivo**: vedere se le aggiunte che nella prova 39 migliorano qualcosa sommano i vantaggi.
- **Perché**: normalizzazione (memoria lunga) e NMDA (memoria breve) tirano in direzioni opposte;
  insieme potevano dare entrambe le cose.
- **Come**: sei combinazioni di normalizzazione, NMDA (ρ 0,2 e 0,1) e lontane per neurone λ 2,
  baseline 6 a 16³ sul Pi, semi 0–1, batteria v2 più riposo.
- **Risultato**:
  - normalizzazione + NMDA si danneggiano: memoria di lavoro 0,08, totale 0,497;
  - NMDA a metà forza è meglio di quella piena (0,744 contro 0,709);
  - le lontane λ 2 non cambiano nulla nelle combinazioni;
  - nessuna batte la baseline 6; la migliore resta lontane λ 2 da sola (0,773).
- **Conseguenza**: le prove a mano con i valori della letteratura sono finite. Le intensità vanno
  cercate dal GA, sui geni nuovi.

### 43. Biforcazione

- **Obiettivo**: trovare dove la rete con la STP che facilita passa da ferma a oscillante, e
  vedere se appena sopra c'è un ritmo proprio debole con la memoria intatta.
- **Perché**: la prova 41 aveva trovato il passaggio fra k 0,66 e 0,80, ma a 0,80 l'oscillazione
  copre l'ingresso.
- **Come**: stessa compensazione della 41, k 0,69, 0,72, 0,75, 0,78; baseline 6 a 16³ sul Pi,
  semi 0–1, batteria v2 più riposo.
- **Risultato**:
  - il passaggio cade fra k 0,69 e 0,75, a 0,72 dipende dal seme;
  - appena sotto, **MC300 81,7**: il record di memoria breve, al bordo dell'instabilità come
    prevede la letteratura;
  - la memoria di lavoro scende già prima e dopo è zero: il totale cala sempre con k, e non c'è
    una finestra con un ritmo debole e la memoria intatta;
  - a k 0,72 c'è bistabilità: a riposo la rete è ferma, ma lo stimolo accende un ciclo.
- **Conseguenza**: la facilitazione porta la rete al bordo dell'instabilità, ma l'oscillazione che
  nasce è troppo forte. Per un ritmo di fondo che conviva con i compiti serve qualcosa che la tenga
  piccola (retroazione lenta, STP solo su una parte delle sinapsi).
- **Conferma (43b, semi 2–5)**: baseline 6 0,766, confermata; k 0,69 MC300 76,9 (contro 62,3) ma
  memoria di lavoro 0,11 e totale 0,586. Su due semi su quattro lo stimolo accende già il ciclo: la
  biforcazione cambia da rete a rete.

### 44. Uscita plastica

- **Obiettivo**: far imparare alla baseline 6 un'associazione dal solo premio, con
  l'apprendimento spostato su uno strato d'uscita fuori dal cubo (passo M6b).
- **Perché**: la prova 40 aveva mostrato che la regola a tre fattori dentro il cubo non può
  funzionare (poca leva, Hebb con l'oblio, zero assorbente dei pesi).
- **Come**: nuovo `autcell/output_layer.py`: due unità d'uscita leggono tutto il cubo con pesi a
  tre fattori nella forma della perturbazione dei nodi (rumore noto sulle uscite, tenuto per i 10
  cicli della decisione; ingresso centrato; passi normalizzati). Stesso compito della prova 40,
  1.000 prove, 8 condizioni, baseline 6 a 16³ sul Pi, semi 0–3.
- **Risultato**:
  - impara su 4 semi su 4 in 60–100 prove, sonde al 100%; il controllo con η 0 resta al caso;
  - funziona anche senza Hebb nel cubo, con il premio ritardato di 20 cicli e con la decisione
    30 o 100 cicli dopo lo stimolo (~230 e ~540 prove): il cubo tiene lo stimolo per 100 cicli
    in forma leggibile;
  - l'inversione della regola alla prova 500 riesce su 3 semi su 4: quando la rete sbaglia
    sempre, premio meno media va a 0 e la regola si ferma.
- **Conseguenza**: il modello ha la prima capacità di apprendimento da premio. Da correggere la
  rigidità dopo l'apprendimento (esplorazione che cresce con gli errori, o un limite al margine),
  poi compiti più difficili (più stimoli, sequenze, premio raro).

### 45. Rigidità

- **Obiettivo**: rendere l'uscita plastica capace di cambiare idea quando la regola cambia.
- **Perché**: nella prova 44, dopo un'inversione, un seme su quattro sbaglia sempre e la regola
  si ferma.
- **Come**: due rimedi nuovi in `RewardOutput`: esplorazione che cresce quando il premio medio è
  negativo ("frustrazione", κ 4 e 10) e decadimento dei pesi a ogni premio (λ 0,003 e 0,01). Due
  inversioni (prove 400 e 700), baseline 6 a 16³ sul Pi, semi 0–5; più un controllo del costo con
  la decisione 100 cicli dopo lo stimolo.
- **Risultato**:
  - la frustrazione non cambia nulla: più esplorazione dà più risposte giuste ma passi più
    piccoli (il passo va come 1/σ);
  - il decadimento λ 0,01 riprende 12 inversioni su 12 (il riferimento 11), anche quelle bloccate,
    di colpo dopo 200–300 prove;
  - il blocco nasce nella fase cieca subito dopo l'inversione: M ≈ −2 per una ventina di prove, ma
    i passi sono casuali; a volte spingono il margine dalla parte sbagliata;
  - il decadimento costa quando il segnale è debole: decisione 100 cicli dopo, 0,70 contro 0,98.
- **Conseguenza**: stabilità e flessibilità sono in conflitto; λ si sceglie per compito. Da provare
  una media del premio più rapida per accorciare la fase cieca.
- **45b**: la media del premio più rapida (τ 5) peggiora: 7 inversioni su 12. La fase cieca è una
  ricerca casuale con passi grandi che di solito riporta la rete alla soluzione; accorciarla la
  toglie. Il decadimento da solo, con la decisione 100 cicli dopo, costa in proporzione a λ (λ 0,003
  0,87, λ 0,01 0,71, contro 0,98). Scelta: λ 0,01 con τ_R 20 per i compiti che cambiano, λ piccolo
  per la memoria lunga; in futuro un decadimento legato alla sicurezza o λ come gene.

### 46. Decadimento legato alla sicurezza

- **Obiettivo**: avere la flessibilità del decadimento senza perdere la memoria lunga.
- **Perché**: nella prova 45 il decadimento dei pesi sblocca le inversioni ma costa quando servono
  pesi grandi (decisione 100 cicli dopo lo stimolo).
- **Come**: i pesi decadono solo quando il premio è prevedibile (|R̄| ≥ 0,9: la rete ha sempre
  ragione o sbaglia sempre), λ 0,01 e 0,03; nuovo argomento `gate` in `RewardOutput.reward`. Due
  inversioni (6 semi) e decisione 100 cicli dopo (4 semi), baseline 6 a 16³ sul Pi.
- **Risultato**:
  - λ 0,03 con il cancello riprende 12 inversioni su 12, quasi tutte in 50–75 prove, il migliore
    finora; λ 0,01 con il cancello è troppo debole (10 su 12);
  - sulla memoria lunga l'accuratezza sale come senza decadimento (0,92–0,95) e poi crolla
    (0,62–0,66) appena il cancello si apre: λ dimezza i pesi in 25–70 prove, il compito ne chiede
    500 per costruirli.
- **Conseguenza**: il problema è la scala dei tempi, non il momento. Prossima prova: pesi a due
  scale di tempo (lenti stabili più rapidi che decadono).

### 47. Pesi a due scale di tempo

- **Obiettivo**: un'uscita plastica flessibile sulle inversioni che non perda la memoria lunga.
- **Perché**: nella prova 46 il decadimento con il cancello sblocca le inversioni, ma cancella i
  pesi grandi che servono alla decisione 100 cicli dopo lo stimolo.
- **Come**: pesi W + W_lento in `RewardOutput` (`rate_lento`, `gate_lento`, `consolida`; default
  spenti). Quattro varianti: due scale con η_lento 0,01 e 0,02 (decade solo la rapida, se
  |R̄| ≥ 0,9); un solo W che decade solo se R̄ ≤ −0,9 (controllo); consolidamento quando R̄ ≥ 0,9.
  Due inversioni (6 semi) e decisione 100 cicli (4 semi), baseline 6 a 16³ sul Pi.
- **Risultato**:
  - il controllo vince: **λ 0,03 solo se R̄ ≤ −0,9** riprende 12 inversioni su 12 e tiene 0,98
    sulla memoria lunga, con il cancello aperto nell'1% delle prove;
  - le due scale peggiorano (10–11 inversioni su 12): la parte lenta porta il margine vecchio e
    blocca la rete; sulla memoria lunga 0,68–0,88;
  - il consolidamento è identico al controllo per costruzione (la somma dei pesi ha la stessa
    dinamica): un errore di progetto che andava visto prima di lanciare.
- **Conseguenza**: la regola consigliata è decadere solo quando la rete sbaglia sempre. È la
  prima che risolve entrambi i compiti; è un po' più lenta a riprendere (50–94 prove contro 50–75).

### 48. Ripresa più rapida

- **Obiettivo**: rendere più rapida la ripresa dopo un'inversione, senza perdere la memoria lunga,
  e provare la regola con cambi di regola frequenti.
- **Perché**: la regola della prova 47 (λ 0,03 se R̄ ≤ −0,9) funziona, ma nel caso bloccato
  impiega 237 prove; e con due inversioni a 300 prove di distanza c'è sempre tempo.
- **Come**: soglia −0,8 e/o λ 0,1; due inversioni (6 semi), quattro inversioni una ogni 150 prove
  (6 semi, con i controlli senza decadimento e con la regola della prova 47), decisione 100 cicli
  (4 semi). Baseline 6 a 16³ sul Pi, 60 run.
- **Risultato**:
  - nessun costo: sulla memoria lunga il cancello non si apre mai, 0,98 per tutte;
  - con due inversioni il cancello si apre solo nel caso bloccato (seme 4), e **λ 0,1 se
    R̄ ≤ −0,8** lo sblocca in 166 prove contro 237; gli altri 11 casi sono identici;
  - con quattro inversioni la regola quasi non conta: 19 su 24 anche senza decadimento, 20 con
    λ 0,1 se R̄ ≤ −0,8; le inversioni perse sono quasi le stesse in tutte le condizioni;
  - il limite è la latenza del rilevatore: R̄ (τ_R 20 per stimolo) impiega 90–115 prove per
    accorgersi dell'inversione, e con 150 prove fra un cambio e l'altro non resta tempo.
- **Conseguenza**: regola consigliata λ 0,1 se R̄ ≤ −0,8 (guadagno piccolo). Per cambi più
  frequenti servirebbe un rilevatore dell'errore più rapido, separato da R̄. Lo strato d'uscita è
  pronto per i compiti di capacità.

### 49. GA sui geni nuovi (Kaggle)

- **Obiettivo**: cercare con un GA la combinazione migliore delle aggiunte del modello completo
  (k, NMDA, normalizzazione, lontane per neurone, STP) sulla baseline 6, a 32³.
- **Perché**: le prove 39–43 le hanno provate una alla volta o in coppia, con valori fissi; un
  GA esplora le intensità intermedie. In più la conferma della prova 37 sui semi 2–5.
- **Come**: Kaggle, 2 × T4, JAX; 10 geni, popolazione 14, 15 generazioni, semi 0–1, fitness
  media − dev. std di (S v2 + L)/2; conferma delle prime 4 e della baseline 6 sui semi 2–5.
- **Risultato**:
  - **conferma della prova 37**: la baseline 6 ridà 0,766 sui semi nuovi (0,767 nel GA) e batte
    la baseline 5 su tutti e quattro i semi (+0,032);
  - il GA tiene solo **normalizzazione + k 1,03**: 0,770 contro 0,767 nel GA, **0,778 contro
    0,766** sui semi nuovi;
  - il guadagno è robustezza: pari sui semi 2, 4 e 5; sul seme 3 la baseline 6 scende a 0,734,
    il vincitore resta a 0,773; costa ~9 di MC300 (61 contro 70);
  - la STP è dannosa in tutte le combinazioni (0,19–0,55), lontane per neurone e NMDA neutre o
    peggio;
  - la popolazione collassa su una rete: le "prime 4" della conferma sono copie che
    differiscono solo in geni inerti.
- **Conseguenza**: candidata baseline 7 (baseline 6 + normalizzazione, k 1,03), da decidere. Il
  prossimo GA deve deduplicare sul fenotipo e tenere più diversità.

### 50. Sequenze dal premio

- **Obiettivo**: il primo compito di capacità per lo strato d'uscita, una risposta che dipende da
  due stimoli in fila (A o B, pausa, A o B).
- **Perché**: dopo le prove 44–48 l'uscita impara e riprende bene un'associazione semplice; ora
  deve usare la memoria del cubo.
- **Come**: Pi 4, 16³, baseline 6; tre regole (secondo stimolo, primo stimolo, XOR), più XOR
  senza decadimento e con pausa 60; 2.000 prove, 6 semi. Un lettore ideale lineare (ridge con
  validazione incrociata, più il d′) dice se l'informazione c'è negli stati del cubo.
- **Risultato**:
  - la regola del secondo stimolo si impara in 60–103 prove; quella del primo solo in un seme su 6,
    e poi si perde; lo XOR mai;
  - il lettore ideale separa tutte e tre le regole: l'informazione c'è;
  - lungo la direzione semplice (differenza delle medie) il primo stimolo pesa 4–10 volte meno del
    secondo e lo XOR quasi zero: la regola d'uscita trova solo la direzione dominante, lo stimolo
    presente, e si blocca su "X se il secondo è A/B" o su una risposta costante.
- **Conseguenza**: il collo di bottiglia è lo strato d'uscita, non il serbatoio. Prossimo: ingresso
  dell'uscita centrato e normalizzato, decisione dopo lo stimolo, R̄ comune (prova 52, sulla
  baseline 7).

### 51. Mappa di k con la normalizzazione (Kaggle)

- **Obiettivo**: scegliere la baseline 7 misurando, su più semi, la curva del guadagno ricorrente
  k per la rete con la normalizzazione dei pesi.
- **Perché**: nella prova 49 normalizzazione + k 1,03 vince per robustezza ma perde ~9 di MC300;
  i dati del GA suggerivano che con k più alto la MC300 risalga senza perdere punteggio.
- **Come**: Kaggle, 2 × T4, JAX, 32³; normalizzazione con k 1,00–1,15 a passi di 0,03, più la
  baseline 6 e k 1,03 senza normalizzazione; semi 2–9, mai visti dal GA; 320 run in 25 minuti.
- **Risultato**:
  - con la normalizzazione il punteggio è piatto da k 1,03 a 1,12 (0,772–0,774, contro 0,764
    della baseline 6) e la MC300 sale di ~3 ogni 0,03 di k: a k 1,12 è 69,2 contro 70,6;
  - tutte le reti normalizzate sono più robuste (dev. std 0,007–0,012 contro 0,014) e migliori
    in accumulo e memoria di lavoro; a k 1,15 il punteggio comincia a scendere;
  - k 1,03 senza normalizzazione peggiora (0,755): il merito è della normalizzazione;
  - senza normalizzazione 3–4 semi su 8 hanno un'oscillazione spontanea a ~17–18 cicli e in media
    fanno peggio; la normalizzazione la spegne in tutti i semi.
- **Conseguenza**: **baseline 7** = baseline 6 + normalizzazione con k 1,12, scelta l'11 dicembre
  (alternativa scartata: k 1,09, più margine ma MC300 66); è `configs/baseline7.toml`. Con la
  baseline nuova l'attività media passa da 0,28 a 0,33.

### 52. Direzioni deboli

- **Obiettivo**: far imparare allo strato d'uscita le regole della prova 50 che non imparava (il
  primo stimolo, lo XOR).
- **Perché**: la prova 50 ha mostrato che l'informazione c'è nel cubo, ma la regola d'uscita trova
  solo la direzione dominante, lo stimolo presente.
- **Come**: un **banco**: gli stati del cubo (baseline 7, 16³, Pi) registrati una volta per 1.500
  prove e 3 cubi, poi lo strato d'uscita rigiocato sopra con 8 varianti (`normalizza`, nuovo:
  ingresso diviso per la deviazione standard mobile di ogni neurone; decisione dopo lo stimolo;
  R̄ comune; combinazioni), 144 apprendimenti in un'ora. Controlli: lo stesso banco sulla
  baseline 6 e una conferma ad anello chiuso.
- **Risultato**:
  - il banco è fedele: ad anello chiuso le stesse accuratezze blocco per blocco, e sulla
    baseline 6 ridà la prova 50;
  - la regola del primo stimolo ora si impara: 6 su 6 sulla baseline 7 anche senza rimedi (mediana
    319 prove), 6 su 6 in 115–177 con `normalizza`; sulla baseline 6 da 0 su 6 a 4 su 6;
  - due effetti che si sommano: la baseline 7 tiene più in vista la traccia del primo stimolo
    (d′ 2–10 contro 0,6–3,4) e `normalizza` la rende visibile alla regola (d′ × 2–7);
  - lo XOR mai: al massimo 3 sequenze su 4, il limite di una lettura lineare quando
    l'interazione non ha una direzione propria (d′ 0,2–0,7).
- **Conseguenza**: `normalizza` accesa per i compiti nuovi; il banco diventa il metodo per lo
  strato d'uscita. Per lo XOR serve una non linearità fra cubo e uscita (prossimo: strato di
  espansione fisso, prova 53).

### 53. Espansione

- **Obiettivo**: far imparare all'uscita lo XOR di due stimoli, che nella prova 52 non imparava.
- **Perché**: lo XOR non ha una direzione propria negli stati del cubo (d′ 0,2–0,7), quindi una
  lettura lineare si ferma su 3 sequenze su 4. Serve una non linearità fra cubo e uscita.
- **Come**: uno strato di espansione fisso (`Espansione`, nuovo), come le cellule dei granuli del
  cervelletto: ogni unità somma 32 neuroni del cubo a caso con segni casuali e si accende sopra una
  soglia omeostatica che la tiene accesa una frazione f del tempo. Sopra, la stessa uscita della
  prova 52. Sul banco della prova 52: 1.000–16.000 unità × f 5–40%, fan_in 8–128, R̄ comune, e le
  regole facili; 138 apprendimenti. Poi conferma ad anello chiuso.
- **Risultato**:
  - lo XOR si impara: 6 su 6 stabili con 1.000 unità e f 20% (mediana 286 prove) o 30% (243),
    tutte e quattro le sequenze giuste; senza espansione 0 su 6;
  - il d′ dello XOR sull'espansione sale a 5,3 con f 20% (6,9 normalizzato al 30%); il numero di
    unità quasi non conta, 1.000 bastano;
  - R̄ comune di nuovo bloccato su 3 sequenze su 4; fan_in 8 troppo poco;
  - le regole facili restano imparate, ma in circa il doppio delle prove (primo 259 contro 138,
    secondo 116 contro 52).
- **Conseguenza**: l'informazione c'è nel cubo, e una non linearità fissa e locale la rende
  leggibile. Prossimo: uscita che legge sia il cubo sia l'espansione, poi compiti più lunghi.

### 54. Sequenze a 32³

- **Obiettivo**: vedere se la scala aiuta da sola: a 32³ la traccia del primo stimolo è più forte,
  e lo XOR prende una direzione propria?
- **Perché**: le prove 50–53 sono a 16³; se 8 volte più neuroni bastassero, l'espansione non
  servirebbe.
- **Come**: il compito della prova 52 su Kaggle (2 × T4, JAX), 6 cubi; il cubo gira in batch sulla
  GPU e 18 strati d'uscita per cubo imparano in parallelo sulla CPU, ad anello chiuso.
- **Risultato**: tutto come a 16³. Secondo stimolo 12 su 12 in 50 prove, primo 11 su 12 in 143
  con `normalizza`, XOR mai. I d′ non crescono (primo 3,9–11,6 normalizzato, XOR 0,17–0,35).
- **Conseguenza**: per lo XOR serve l'espansione, non la scala; i compiti di memoria si studiano a
  16³ sul Pi con il banco.

### 56. Cambio di regola e lettura pesata

- **Obiettivo**: vedere se l'uscita con l'espansione sa ancora cambiare regola, quanto può essere
  piccola l'espansione, e far funzionare una lettura che usi insieme cubo ed espansione.
- **Perché**: l'espansione impara lo XOR ma rallenta di due volte le regole facili (prova 53); una
  lettura combinata potrebbe avere il meglio delle due.
- **Come**: sul banco della prova 52, regola che cambia ogni 500 prove con tre letture;
  espansione di 250 e 500 unità; lettura combinata con la parte del cubo pesata da c dopo la
  normalizzazione. 78 apprendimenti, ~4 ore sul Pi.
- **Risultato**:
  - l'espansione resta flessibile: dopo un cambio impara anche lo XOR (6 su 6 come terza regola);
  - 500 unità bastano (XOR 6 su 6);
  - con c = 1 la lettura combinata non impara lo XOR: i 4.096 ingressi del cubo portano l'80% della
    potenza, e il passo, diviso per la potenza totale, diventa 5 volte più piccolo sulle
    direzioni dell'espansione;
  - con c = 0,5 primo stimolo in 125 prove e XOR in 240; con c = 0,25 in 159 e 158: meglio sia
    del cubo da solo sia dell'espansione da sola.
- **Conseguenza**: lettura consigliata cubo ×0,25–0,5 + espansione; quando si affiancano ingressi
  diversi bisogna bilanciarne la potenza. La prova 55 su Kaggle usa già la lettura pesata.

### 57. Cambio di regola con la lettura pesata

- **Obiettivo**: vedere se la lettura cubo ×c + espansione, la migliore con la regola fissa, resta
  capace di cambiare regola.
- **Perché**: una lettura che funziona solo con una regola fissa non serve a un agente che deve
  riadattarsi; nella prova 56 la sola espansione si riadattava, il cubo no.
- **Come**: il cambio di regola della prova 56 (ogni 500 prove, due ordini, banco della 52, stessi
  semi) con c = 0,5 e 0,25. 24 apprendimenti, 48 minuti sul Pi.
- **Risultato**:
  - con c = 0,5 lo XOR dopo un cambio si perde: 1 caso su 6 come seconda regola, 0 come terza;
  - con c = 0,25 resta: XOR come terza regola 6 su 6 (375 prove, l'espansione da sola 265), come
    seconda 3 su 6 (l'espansione 4 su 6);
  - le regole lineari restano rapide (secondo stimolo dopo un cambio in 53–77 prove).
- **Conseguenza**: lettura di riferimento cubo ×0,25 + espansione. Più peso al cubo accelera le
  regole lineari ma irrigidisce il passaggio allo XOR: dopo un cambio la parte del cubo porta
  ancora la soluzione vecchia.

### 58. Peso del cubo piccolo o adattivo

- **Obiettivo**: avere insieme la rapidità di c = 0,5 sulle regole lineari e la flessibilità verso
  lo XOR che nella prova 57 c'è solo con c = 0,25.
- **Perché**: con c fisso bisogna scegliere fra le due cose.
- **Come**: c = 0,1 fisso, e un c adattivo comandato dal cancello del decadimento: 0,5 finché
  nessuna sequenza sbaglia di seguito, giù fino a 0,1 quando succede. Tre ordini di regole (uno
  nuovo con lo XOR all'inizio), banco della 52, 48 apprendimenti, 95 minuti sul Pi.
- **Risultato**:
  - il peso adattivo è la lettura migliore finora: regole lineari rapide come con c = 0,5, XOR
    dopo un cambio al 90% in 12 casi su 12 (~305 prove; c = 0,5: 1 su 12, c = 0,25: 9 su 12);
  - ma quando lo XOR è imparato il cancello si chiude, c risale e in 3 casi su 6 lo XOR ricade;
  - c = 0,1 fisso è flessibile ma lento su tutte le regole lineari;
  - lo XOR imparato da zero non apre il cancello, quindi lì il peso adattivo va come c = 0,5.
- **Conseguenza**: lettura di riferimento con c adattivo. Prossimo ritocco: far risalire c più
  lentamente di quanto scende.

### 59. Peso del cubo adattivo con risalita lenta

- **Obiettivo**: togliere la ricaduta dello XOR della prova 58, che avviene quando c risale.
- **Perché**: il peso adattivo è la lettura migliore, ma in 3 casi su 6 perde lo XOR appena
  imparato.
- **Come**: c scende subito come prima, ma risale con costante di tempo 200 o 500 prove. Due
  ordini di regole, banco della 52, stessi semi, 24 apprendimenti, 48 minuti sul Pi.
- **Risultato**:
  - con τ 200 tutti i 36 segmenti toccano il 90% e 35 restano stabili (prova 58: 35 e 32);
  - l'unico caso ancora instabile perde lo XOR con c già basso, quindi non per colpa di c;
  - prezzo: il primo stimolo dopo il secondo arriva in 244 prove invece di 164;
  - τ 500 non aggiunge nulla e rallenta la regola successiva.
- **Conseguenza**: lettura di riferimento con c adattivo, discesa immediata e risalita τ 200.

### 60. Espansione che si scolpisce

- **Obiettivo**: vedere se la plasticità strutturale (rami inutili che si ritirano, rami nuovi che
  crescono) migliora lo strato di espansione.
- **Perché**: l'espansione è un neurone con rami dendritici fissi e casuali; nel cervello i rami
  si rimodellano. Lo spunto viene da un testo sui dendriti frattali auto-organizzanti; è anche la
  voce "apoptosi e scultura" del piano.
- **Come**: ogni 50 prove il 3% delle unità meno utili per la decisione viene ricablato a caso.
  XOR con 250, 500, 1.000 unità e cambio di regola con 500, fissa contro scolpita; banco della 52,
  48 apprendimenti, 44 minuti sul Pi.
- **Risultato**:
  - lo XOR a regola fissa non si impara più in fretta, ma resta più stabile;
  - dopo un cambio di regola lo XOR arriva e resta in 5 casi su 6 invece di 3 (meglio anche di
    un'espansione fissa grande il doppio);
  - i ricablaggi cadono sempre sugli stessi posti deboli, che fanno da vivaio di combinazioni nuove
    selezionate dalla regola del momento.
- **Conseguenza**: la scultura serve a riadattarsi, non a imparare più in fretta. Prossimo:
  combinarla con la lettura di riferimento.

### 61. Lettura di riferimento con espansione scolpita

- **Obiettivo**: vedere se la scultura dell'espansione (prova 60) migliora la lettura di
  riferimento (prova 59, cubo ×c adattivo + espansione).
- **Perché**: le due prove hanno dato i due risultati migliori sui cambi di regola, ciascuna con una
  lettura diversa; restavano casi fragili.
- **Come**: la lettura della prova 59 con l'espansione fissa o scolpita, tre ordini di regole,
  banco della 52, 36 apprendimenti, 70 minuti sul Pi. Con l'espansione fissa si riottiene la 59
  prova per prova.
- **Risultato**:
  - nessun guadagno: segmenti al 90% 54 su 54 con la fissa e 53 con la scolpita, stabili 51 e 50;
  - la scultura sposta i singoli casi nei due sensi: salva il caso fragile della 59 (XOR 0,72 →
    0,93) e ne perde altri;
  - le differenze nascono soprattutto dal cancello a soglia, che dopo lo XOR si riapre o no.
- **Conseguenza**: la lettura di riferimento resta quella della 59, con l'espansione fissa. La
  scultura serve quando la lettura è la sola espansione; qui la flessibilità la dà già il peso c.

### 62. Scala di difficoltà con tre stimoli

- **Obiettivo**: capire se il limite è il cubo o il lettore.
- **Perché**: le prove 53–61 ottimizzavano la lettura su un compito minuscolo, con differenze ormai
  di un caso su 54, senza sapere cosa sa fare il cubo.
- **Come**: stati nuovi con sequenze di tre stimoli (8 sequenze), otto compiti dal più facile
  (stimolo presente) al più difficile (parità). Per ogni compito un decodificatore lineare ideale
  offline e la lettura a premio della prova 59; 3 cubi, 48 apprendimenti, ~3,5 ore sul Pi.
- **Risultato**:
  - il decodificatore ideale legge dal solo cubo tutti i compiti al 100% (parità 93%, 100% con
    l'espansione); allo XOR fra due stimoli passati bastano 64 prove etichettate;
  - la lettura a premio impara stimolo presente, secondo, primo e XOR 2-3, ma fallisce maggioranza
    (0,63), XOR 1-2 (0,56) e parità (0,53); XOR 1-3 stabile solo in 2 casi su 6;
  - non dipende dall'essere lineare: la maggioranza è lineare e fallisce. Sbaglia dove lo stimolo
    presente, forte, va contro le due tracce passate, deboli.
- **Conseguenza**: il collo di bottiglia è la regola d'uscita (perturbazione dei nodi), non il
  cubo. Prossimo: una lettura con attribuzione del premio migliore sugli stessi stati; per trovare
  il limite del cubo servono compiti con molte più storie diverse.

### 63. Lettura con errore locale

- **Obiettivo**: vedere se una regola d'uscita con errore locale chiude il divario della prova 62
  fra quello che il cubo sa e quello che la lettura impara.
- **Perché**: la prova 62 indicava come collo di bottiglia la perturbazione dei nodi. È anche il
  passo 0 della proposta con le idee di Francesco: le prove sul cubo servono di una lettura che
  mostri le differenze.
- **Come**:
  - gli stati e le feature della prova 62;
  - l'insegnante si ricava da premio e scelta (a due scelte, se la scelta è sbagliata era giusta
    l'altra);
  - ogni uscita corregge i pesi con la regola delta normalizzata (forma a frequenze della regola a
    due compartimenti);
  - varianti "solo sugli errori" e "solo cubo"; controllo con etichette mescolate; 17 minuti sul Pi.
- **Risultato**:
  - casi stabili 47 su 48 contro 26 della lettura a premio;
  - maggioranza, XOR 1-3 e XOR 1-2 a 6 su 6, parità 0,94 (5 su 6) invece di 0,53;
  - i compiti già riusciti si imparano 2–5 volte più in fretta;
  - spariscono gli errori su AAB e BBA della maggioranza;
  - senza espansione gli XOR non si imparano online;
  - con le etichette mescolate l'accuratezza resta al caso.
- **Conseguenza**: la lettura di riferimento diventa la regola delta con l'espansione. Il limite delle
  prove 53–61 era la regola; ora la lettura online arriva quasi al decodificatore ideale. Da
  verificare sui cambi di regola, dove imparare in fretta può voler dire dimenticare in fretta.

### 64. Rall semplificato

- **Obiettivo**: vedere se un'attenuazione dendritica alla Rall, `base^(−livello)`, cambia le
  capacità del cubo, e con quale base.
- **Perché**: è il passo 1 della proposta con le idee di Francesco: approssimare l'equazione del
  cavo come ordine di grandezza, con la base nel GA a partire da 1,1.
- **Come**:
  - ogni sinapsi riceve a caso una generazione del ramo `g = 1…3` (quote 1/7, 2/7, 4/7), perché
    nella baseline 7 le sinapsi locali sono tutte a distanza 1 e la distanza non distingue nulla;
  - peso efficace `w · base^(−g)`, diviso per la media perché il guadagno non cambi; il fattore sta
    nella dinamica, così Hebb e la normalizzazione non lo cancellano;
  - basi 1; 1,1; 1,3; 1,6; 2 su 3 cubi: stati a tre stimoli, decodificatore ideale anche con poche
    prove, lettura delta della prova 63, batteria della baseline 7;
  - controllo: base 1,3 con un'altra estrazione dei rami.
- **Risultato**:
  - U rovesciata con l'ottimo a 1,1–1,3: lettura solo cubo 26 casi stabili su 48 contro 18,
    parità online 0,96–0,98 contro 0,94, decodificatore con 32 prove 0,89 contro 0,85;
  - il controllo ripete tutto questo, ma non il piccolo guadagno nella batteria (0,776 contro
    0,775);
  - base 2: MC300 da 62 a 91, memoria di lavoro da 0,98 a 0,44, batteria 0,61;
  - con 1.000 prove il decodificatore legge tutto con tutte le basi: gli stati sono più facili da
    leggere, non più ricchi.
- **Conseguenza**: base 1,3 è un candidato per la prossima baseline, senza costi nella batteria;
  resta spenta di default finché un'altra misura non la conferma. Da 1,6 in su si scambia memoria
  di lavoro con eco più lunga, come con NMDA e la STP che facilita.

### 65. Consolidamento dei pesi d'uscita

- **Obiettivo**: vedere se il consolidamento proposto da Francesco (un ramo saturo con errore basso
  non dimentica più) protegge la lettura dalla dimenticanza senza bloccare l'apprendimento nuovo.
- **Perché**: è il passo 2 della proposta con le idee di Francesco. La lettura di riferimento
  (regola delta) impara in fretta, e imparare in fretta può voler dire dimenticare in fretta.
- **Come**:
  - sugli stati delle prove 62 (base 1) e 64 (base 1,3), solo nella lettura;
  - plasticità di ogni peso η·(1 − c), con c che cresce sui pesi saturi (o utili, come nella
    synaptic intelligence) quando l'accuratezza recente è ≥ 0,9;
  - confronto con la proiezione ortogonale della letteratura (OWM), che protegge direzioni
    dell'ingresso invece di singoli pesi; controlli con η più basso;
  - due misure: lo stesso compito su due metà delle sequenze in sequenza (domini), e cambi di
    regola A → B → A; sonda a pesi fermi su prove tenute da parte.
- **Risultato**:
  - la regola delta dimentica del tutto: dopo il secondo dominio il primo passa da 1,00 a 0,01;
    con η più basso è uguale;
  - il consolidamento per peso protegge solo bloccando: al meglio 0,21 / 0,99 (primo dominio
    conservato / secondo imparato), oppure 0,65 / 0,61;
  - la proiezione con α 0,01–0,1 tiene 1,00 / 1,00 in 12 casi su 12 e impara il secondo dominio in
    fretta quanto la regola delta;
  - nei cambi di regola nessuna variante batte la regola delta nel ritorno ad A, e la proiezione
    forte rallenta il cambio (prime 50 prove 0,53 contro 0,85); con α 1 il cambio è rapido e i
    domini restano a 0,85;
  - con gli stati a base 1,3 la proiezione debole protegge di più (parità 0,92 contro 0,60).
- **Conseguenza**: proteggere il singolo peso non basta, perché la risposta della lettura è la
  somma di migliaia di pesi; va protetta la risposta agli stati già imparati. La proiezione è un
  candidato per la lettura quando i compiti si susseguono, ma non è locale: il prossimo passo è
  una versione locale, oppure un ingresso di contesto per i cambi di regola.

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
8. Un controllo che toglie un solo meccanismo non esclude un secondo meccanismo ridondante:
   quando un risultato contraddice la previsione, cercare l'altro magazzino (esp. 20, 22).
9. Controllare la scala di un parametro sui primi run e allargarla subito se non arriva
   alla zona interessante, prima di spendere ore sulle condizioni più costose (esp. 23).
10. Confermare un GA con una rete per famiglia, non con le prime N, che spesso sono quasi
    la stessa rete; e guardare il seme peggiore di ognuna, perché lì si vedono le
    oscillazioni (esp. 30). Si è ripresentato nella prova 49: le prime 4 erano copie della
    stessa rete, diverse solo in geni inerti. Un GA con geni che si spengono deve confrontare
    i genomi sul fenotipo.
11. **Anche i compiti si aggirano** (esp. 36): un lettore che normalizza ogni neurone legge
    differenze di 10⁻⁵. Ogni compito va controllato con un rumore di lettura e con un bersaglio
    finto che nell'ingresso non c'è.
12. **Prima di lanciare una variante, controllare che non sia equivalente a un'altra** (esp. 47):
    il consolidamento sposta pesi senza cambiarne la somma, e con lo stesso decadimento sulle due
    parti la dinamica di W + W_lento è identica a quella del W unico. Un minuto di algebra avrebbe
    risparmiato 10 run.
13. **Ogni variante va confrontata con "non fare nulla" nello stesso protocollo** (esp. 48): con
    quattro inversioni tutte le regole del decadimento danno 19–20 riprese su 24, ma anche senza
    decadimento sono 19. Senza quel controllo il risultato sarebbe sembrato merito della regola.
14. **Separare "l'informazione c'è" da "si impara"**: un lettore ideale sugli stessi stati, con un
    d′ lungo direzioni diverse, dice se un fallimento è del serbatoio o della regola d'uscita
    (esp. 50). L'accuratezza del lettore da sola non basta: con pochi stati quasi deterministici
    è sempre 1.
15. **Quando una parte non agisce sull'altra, registrare e rigiocare** (esp. 52): lo strato
    d'uscita non cambia il cubo, quindi gli stati registrati una volta bastano per provarne molte
    varianti, esattamente come ad anello chiuso. Prima di fidarsi, due controlli: il banco deve
    ridare un risultato vecchio e una run ad anello chiuso con gli stessi semi.
16. **Prima di costruire un meccanismo nuovo, cercare se esiste già in letteratura** (esp. 58–60):
    costa pochi minuti e cambia come si presenta il risultato. La scultura della prova 60 è, in
    pratica, il "generate and test" di Mahmood e Sutton (2013) e il "continual backprop" di Dohare
    e colleghi (2024): il risultato resta utile come verifica nel nostro contesto, ma non è una
    scoperta. I README delle prove 56–60 hanno ora una sezione "Letteratura".
