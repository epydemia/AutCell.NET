# Esperimenti: sintesi di tutto il lavoro

Questo documento riassume tutti gli esperimenti sul modello Python di AutCell, in ordine
cronologico: perché sono stati fatti, cosa hanno trovato e come hanno cambiato il
modello o il metodo. Ogni cartella contiene il report dettagliato (README con versione
del programma e hardware), gli script, i dati grezzi e i grafici. Le macchine sono
descritte in `CLAUDE.md` ("Macchine").

Il racconto del perché di ogni esperimento, e di come sono cambiati gli obiettivi, è nel
[diario](../DIARIO.md).

Le sigle delle tabelle (S v2, L, MC300, C2, NARMA, accumulo, memoria di lavoro, ritmo,
EEG, picco...) sono spiegate nel [glossario dei punteggi](../model.md#73-punteggi-glossario-delle-tabelle)
(`docs/model.md` §7.3).

Tag git: `originale-2015` (codice VB.NET di partenza), `baseline-2026-12-03` (modello ed
esperimenti prima di qualsiasi modifica alla dinamica).

| # | data | esperimento | macchina | domanda |
|---|---|---|---|---|
| 1 | 2 dic | [`2026-12-02-sweep-griglia`](2026-12-02-sweep-griglia/README.md) | Pi 4 | quali parametri danno una rete viva e al bordo del caos? |
| 2 | 2 dic | [`2026-12-02-evolutivo-eeg`](2026-12-02-evolutivo-eeg/README.md) | Pi 4 | un algoritmo genetico trova un'attività "da EEG"? |
| 3 | 2–3 dic | [`2026-12-03-evolutivo-eeg-giro2`](2026-12-03-evolutivo-eeg-giro2/README.md) | Pi 4 | e con una fitness onesta e il caos vincolato? |
| 4 | 3 dic | [`2026-12-03-evolutivo-eeg-giro3`](2026-12-03-evolutivo-eeg-giro3/README.md) | Pi 4 | la soglia additiva sblocca le fluttuazioni lente? |
| 5 | 3 dic | [`2026-12-03-scala-32-48`](2026-12-03-scala-32-48/README.md) | Pi 4 | le reti migliori reggono su griglie più grandi? |
| — | 3 dic | [**baseline**](#la-baseline-3-dicembre-2026) | | cosa sa fare il modello senza modifiche |
| 6 | 3 dic | [`2026-12-03-membrana-test`](2026-12-03-membrana-test/README.md) | Pi 4 | la membrana con memoria porta l'1/f? |
| 7 | 3 dic | [`2026-12-03-evolutivo-membrana`](2026-12-03-evolutivo-membrana/README.md) | Pi 4 | giro evolutivo con la membrana; robustezza sui semi |
| 8 | 3 dic | [`2026-12-03-fitness-v4`](2026-12-03-fitness-v4/README.md) | Mac M1 | una fitness che non scambi una gobba per un 1/f |
| 9 | 3 dic | [`2026-12-03-velocita`](2026-12-03-velocita/README.md) | Pi 4, Mac M1 | quanto si può accelerare la simulazione? |
| 10 | 3 dic | [`2026-12-03-ga-robusta`](2026-12-03-ga-robusta/README.md) | Mac M1 | una ricetta robusta su 4 semi, a 32³? |
| 11 | 3 dic | [`2026-12-03-memoria`](2026-12-03-memoria/README.md) | Pi 4 | le reti "da EEG" ricordano meglio gli ingressi? (memory capacity) |
| 12 | 3 dic | [`2026-12-03-nonlineare`](2026-12-03-nonlineare/README.md) | Pi 4 | con compiti non lineari (NARMA-10, XOR ritardato) il massimo si sposta verso il caos? |
| 13 | 3 dic | [`2026-12-03-eeg-memoria`](2026-12-03-eeg-memoria/README.md) | Pi 4 | esiste una rete con spettro da EEG **e** memoria? (giro 6 e mappa) |
| 14 | 4 dic | [`2026-12-04-carico`](2026-12-04-carico/README.md) | Pi 4 | sotto carico, le reti che eseguono meglio i compiti hanno uno spettro più da EEG? |
| 15 | 4 dic | [`2026-12-04-alfa-eterogeneo`](2026-12-04-alfa-eterogeneo/README.md) | Pi 4 | un α diverso per ogni neurone dà un fondo 1/f senza sincronia? |
| 16 | 4 dic | [`2026-12-04-talamo`](2026-12-04-talamo/README.md) | Pi 4 | una corrente comune lenta ("talamo") riporta l'ampiezza senza perdere la memoria? |
| 17 | 4 dic | [`2026-12-04-talamo-2`](2026-12-04-talamo-2/README.md) | Pi 4 | il talamo regge su 8 semi? costa meno su una parte dei neuroni? un anello talamo–corteccia genera il fondo? |
| 18 | 4 dic | [`2026-12-04-ga-prestazioni`](2026-12-04-ga-prestazioni/README.md) | Pi 4 | un GA che premia solo i compiti, con talamo sul 50%: che reti trova e che EEG hanno? |
| 19 | 4–5 dic | [`2026-12-04-scala-talamo`](2026-12-04-scala-talamo/README.md) | Pi 4 | la ricetta del GA e l'EEG sotto talamo reggono a 32³ e 48³? |
| 20 | 5 dic | [`2026-12-05-compiti-lunghi`](2026-12-05-compiti-lunghi/README.md) | Pi 4 | sui compiti di tempi lunghi (centinaia di cicli) vincono reti diverse? e l'EEG compare come conseguenza? |
| — | 5 dic | [**baseline 2**](#la-baseline-2-5-dicembre-2026) | | cosa sa fare il modello con la membrana, prima di aggiungere i ritardi |
| 21 | 5–6 dic | [`2026-12-05-ga-batteria`](2026-12-05-ga-batteria/README.md) | Pi 4 | un GA sulla batteria completa trova reti brave sui compiti brevi e lunghi insieme? |
| 22 | 6 dic | [`2026-12-06-soglia`](2026-12-06-soglia/README.md) | Pi 4 | la soglia adattiva è la causa della memoria lunga? |
| — | 6 dic | [**baseline 3**](#la-baseline-3-6-dicembre-2026) | Pi 4 | cosa sa fare il modello prima dei ritardi di bRain |
| 23 | 6 dic | [`2026-12-06-ritardi`](2026-12-06-ritardi/README.md) | Pi 4 | i ritardi di conduzione fanno nascere ritmi collettivi propri? |
| 24 | 6 dic | [`2026-12-06-ritardi-compiti`](2026-12-06-ritardi-compiti/README.md) | Pi 4 | i ritardi aiutano o danneggiano i compiti brevi e lunghi? |
| 25 | 6 dic | [`2026-12-06-sequenze`](2026-12-06-sequenze/README.md) | Pi 4 | le reti a 1 livello ricordano l'ordine di una sequenza? |
| 26 | 6–7 dic | [`2026-12-06-lontane`](2026-12-06-lontane/README.md) | Pi 4 | poche connessioni lontane con ritardo migliorano l'ordine e i compiti? |
| 27 | 7 dic | [`2026-12-07-ritardi-var`](2026-12-07-ritardi-var/README.md) | Pi 4 | ritardi diversi per sinapsi danno la memoria breve senza perdere quella lunga? |
| — | 7 dic | [**baseline 4**](#la-baseline-4-7-dicembre-2026) | Pi 4 | cosa sa fare il modello con i ritardi eterogenei |
| 28 | 7 dic | [`2026-12-07-mc-lunga`](2026-12-07-mc-lunga/README.md) | Pi 4 | quanta memoria breve hanno davvero le reti, con un metro più lungo (ritardi fino a 300, fino a 4.000 neuroni letti)? |
| 29 | 7 dic | [`2026-12-07-ga-ritardi`](2026-12-07-ga-ritardi/README.md) | Pi 4 | con i geni dei ritardi e il punteggio breve v2, un GA trova reti migliori della baseline 4? |
| 30 | 7–8 dic | [`2026-12-07-ga-ritardi`](2026-12-07-ga-ritardi/README.md#conferma-esperimento-30-8-dicembre) | Pi 4 | le reti del GA reggono su semi nuovi e a 32³? |
| 31 | 8 dic | [`2026-12-08-due-popolazioni`](2026-12-08-due-popolazioni/README.md) | Pi 4 | una popolazione veloce e una lenta nello stesso cubo prendono il meglio di entrambe? |
| 32 | 8 dic | [`2026-12-08-moduli-scala`](2026-12-08-moduli-scala/README.md) | Pi 4 | come cambiano i moduli con la quota di neuroni veloci, e reggono a 32³? |
| 33 | 8 dic | [`2026-12-08-conferma-moduli`](2026-12-08-conferma-moduli/README.md) | Pi 4 | i moduli 50/50 a 32³ reggono su semi nuovi? E i moduli 25? |
| — | 8 dic | [**baseline 5**](#la-baseline-5-8-dicembre-2026) | Pi 4 | cosa sa fare la rete a due popolazioni in moduli |
| 34 | 8–9 dic | [`2026-12-08-moduli-isolati`](2026-12-08-moduli-isolati/README.md) | Pi 4 | i due moduli si aiutano attraverso il confine? Che cosa porta ciascuno? |
| 35 | 9 dic | [`2026-12-09-moduli-piccoli`](2026-12-09-moduli-piccoli/README.md) | Pi 4 | contano il numero e la forma dei moduli, a parità di quota? |
| 36 | 9 dic | [`2026-12-09-ritmo-orologio`](2026-12-09-ritmo-orologio/README.md) | Mac (MLX) | come fa una rete ferma a tenere un ritmo? |
| 37 | 9 dic | [`2026-12-09-ga-popolazioni`](2026-12-09-ga-popolazioni/README.md) | Kaggle (2 × T4, JAX) | evolvendo insieme i geni delle due popolazioni e la quota si batte la baseline 5? |
| 38 | 9 dic | [`2026-12-09-rumore`](2026-12-09-rumore/README.md) | Pi 4 (Numba, 16³) | un rumore di fondo per neurone fa muovere la baseline 6 a riposo, e a che prezzo? |
| 39 | 9 dic | [`2026-12-10-varianti`](2026-12-10-varianti/README.md) | Pi 4 (Numba, 16³) | che cosa fa ciascuna aggiunta del modello (STP, normalizzazione, lontane per neurone, NMDA) da sola alla baseline 6? |
| 40 | 9–10 dic | [`2026-12-10-premio`](2026-12-10-premio/README.md) | Pi 4 (Numba, 16³) | la regola a tre fattori (M6) fa imparare alla baseline 6 un'associazione solo con il premio? |
| 41 | 10 dic | [`2026-12-10-stp-compensata`](2026-12-10-stp-compensata/README.md) | Pi 4 (Numba, 16³) | la STP serve, se si riporta il guadagno effettivo a quello della baseline 6? |
| 42 | 10 dic | [`2026-12-10-combinazioni`](2026-12-10-combinazioni/README.md) | Pi 4 (Numba, 16³) | normalizzazione, NMDA e lontane per neurone insieme sommano i vantaggi? |
| 43 | 10 dic | [`2026-12-10-biforcazione`](2026-12-10-biforcazione/README.md) | Pi 4 (Numba, 16³) | dove nasce l'oscillazione propria della STP che facilita, e c'è un ritmo debole con la memoria intatta? |
| 44 | 10 dic | [`2026-12-10-uscita`](2026-12-10-uscita/README.md) | Pi 4 (Numba, 16³) | uno strato d'uscita plastico fuori dal cubo (M6b) fa imparare alla baseline 6 da un premio? |
| 45 | 10 dic | [`2026-12-10-rigidita`](2026-12-10-rigidita/README.md) | Pi 4 (Numba, 16³) | l'uscita plastica riesce a cambiare idea quando la regola si inverte? frustrazione e decadimento dei pesi |
| 46 | 10 dic | [`2026-12-10-sicurezza`](2026-12-10-sicurezza/README.md) | Pi 4 (Numba, 16³) | il decadimento dei pesi acceso solo quando il premio è prevedibile dà flessibilità senza costare sulla memoria lunga? |
| 47 | 10–11 dic | [`2026-12-10-due-scale`](2026-12-10-due-scale/README.md) | Pi 4 (Numba, 16³) | pesi d'uscita a due scale di tempo (lenti + rapidi che decadono) danno flessibilità e memoria lunga insieme? |
| 48 | 11 dic | [`2026-12-11-ripresa`](2026-12-11-ripresa/README.md) | Pi 4 (Numba, 16³) | il decadimento solo su errore si può rendere più rapido? regge con un cambio di regola ogni 150 prove? |
| 49 | 11 dic | [`2026-12-11-ga-geni-nuovi`](2026-12-11-ga-geni-nuovi/README.md) | Kaggle (2 × T4, JAX, 32³) | GA sulle aggiunte del modello completo (k, NMDA, normalizzazione, lontane per neurone, STP) sopra la baseline 6; conferma della prova 37 |
| 50 | 11 dic | [`2026-12-11-sequenze`](2026-12-11-sequenze/README.md) | Pi 4 (Numba, 16³) | l'uscita plastica impara una risposta che dipende da due stimoli in fila (secondo, primo, XOR)? |
| 51 | 11 dic | [`2026-12-11-mappa-k`](2026-12-11-mappa-k/README.md) | Kaggle (2 × T4, JAX, 32³) | il guadagno ricorrente k da 1,00 a 1,15 con la normalizzazione dei pesi, su 8 semi nuovi, per scegliere la baseline 7 |
| 52 | 11 dic | [`2026-12-11-direzioni-deboli`](2026-12-11-direzioni-deboli/README.md) | Pi 4 (Numba, 16³) | l'uscita plastica impara il primo stimolo e lo XOR con l'ingresso normalizzato, la decisione dopo lo stimolo o R̄ comune? (banco sugli stati registrati) |
| 53 | 12–13 dic | [`2026-12-12-espansione`](2026-12-12-espansione/README.md) | Pi 4 (16³, banco) | uno strato di espansione fisso fra cubo e uscita fa imparare lo XOR? |
| 54 | 12 dic | [`2026-12-12-sequenze-32`](2026-12-12-sequenze-32/README.md) | Kaggle (2 × T4) | a 32³ la traccia del primo stimolo è più forte e lo XOR prende una direzione propria? |
| 56 | 13 dic | [`2026-12-13-cambio-regola`](2026-12-13-cambio-regola/README.md) | Pi 4 (16³, banco) | con l'espansione l'uscita sa cambiare regola? quanto piccola può essere? come leggere insieme cubo ed espansione? |
| 57 | 13 dic | [`2026-12-13-cambio-pesato`](2026-12-13-cambio-pesato/README.md) | Pi 4 (16³, banco) | la lettura cubo ×c + espansione sa cambiare regola? |
| 58 | 13 dic | [`2026-12-13-peso-adattivo`](2026-12-13-peso-adattivo/README.md) | Pi 4 (16³, banco) | peso del cubo piccolo (0,1) o adattivo: rapidi sulle regole lineari e flessibili sullo XOR? |
| 59 | 14 dic | [`2026-12-14-risalita-lenta`](2026-12-14-risalita-lenta/README.md) | Pi 4 (16³, banco) | il peso adattivo con risalita lenta evita la ricaduta dello XOR? |
| 60 | 14 dic | [`2026-12-14-scultura`](2026-12-14-scultura/README.md) | Pi 4 (16³, banco) | ricablare le unità di espansione inutili aiuta lo XOR e il cambio di regola? |
| 61 | 15 dic | [`2026-12-15-combinata`](2026-12-15-combinata/README.md) | Pi 4 (16³, banco) | la scultura migliora la lettura di riferimento (c adattivo + espansione)? |
| 62 | 15 dic | [`2026-12-15-difficolta`](2026-12-15-difficolta/README.md) | Pi 4 (16³, stati nuovi) | con tre stimoli, cosa c'è negli stati del cubo e cosa impara la lettura a premio? |
| 63 | 30 dic | [`2026-12-30-regola-locale`](2026-12-30-regola-locale/README.md) | Pi 4 (16³, stati della 62) | con un errore locale (regola delta, insegnante dal premio) la lettura impara quello che il cubo sa? |
| 64 | 31 dic | [`2026-12-31-rall`](2026-12-31-rall/README.md) | Pi 4 (16³, stati nuovi) | un'attenuazione dendritica `base^(−g)` per generazione del ramo (Rall semplificato) cambia le capacità del cubo? con quale base? |
| 65 | 1 gen | [`2027-01-01-consolidamento`](2027-01-01-consolidamento/README.md) | Pi 4 (16³, stati della 62 e della 64) | un consolidamento per peso (Francesco) protegge la lettura dalla dimenticanza senza bloccare l'apprendimento nuovo? |
| — | 11 dic | [**baseline 7**](#la-baseline-7-11-dicembre-2026) | Kaggle (2 × T4) | la baseline 6 con la normalizzazione e k 1,12 |
| — | 9 dic | [**baseline 6**](#la-baseline-6-9-dicembre-2026) | Kaggle (2 × T4) | il vincitore del GA sulle due popolazioni, con il ritmo v2 |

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

Poi verificare che queste reti sappiano davvero apprendere.

## In breve

| fase | cosa abbiamo imparato |
|---|---|
| esperimenti 1–5 (modello originale) | reti vive e debolmente caotiche sì, **spettro 1/f no**: nel modello non c'è nessun processo lento |
| esperimenti 6–7 (membrana con memoria) | con α ≈ 0,3 e un guadagno più alto compare un **vero fondo 1/f** con stati up/down |
| esperimento 8 (fitness v4) | la ricetta regge, ma è **fragile**: solo 5 run su 20 con semi diversi hanno uno spettro da EEG |
| esperimento 9 (velocità) | backend Numba 5–7 volte più veloce; il Mac M1 è 8–9 volte più veloce del Pi 4 |
| esperimento 10 (GA robusta a 32³) | **nessuna rete robusta**: a 32³ la ricetta è troppo caotica e perde gli stati up/down; il transitorio dura ~4.000 cicli e la fitness v4 premia rampe e derive (quarto imbroglio) |
| esperimento 11 (memory capacity) | la memoria degli ingressi **cala con il caos**: massima nelle reti ordinate ma vive (MC ≈ 25), minima nella ricetta EEG (MC 3–5) |
| esperimento 12 (compiti non lineari) | anche capacità quadratica, XOR ritardato e NARMA-10 sono **massimi nelle reti ordinate ma vive** e calano con il caos: il massimo non si sposta |
| esperimento 13 (giro 6 e mappa, EEG × memoria) | **nessuna rete con entrambe**: le reti da EEG hanno MC ≤ 6,5, quelle con MC ≥ 10 non hanno un fondo 1/f; il "migliore" del GA è di nuovo una rampa (quinto imbroglio). La mappa (728 run) trova che la memoria convive con un **ritmo** (oscillazione a ~0,1 cicli⁻¹, MC 11–19) ma non con il fondo 1/f. Ipotesi: sincronia (EEG) contro diversità (memoria) |
| esperimenti 14–15 (EEG sotto carico, α eterogeneo) | le prestazioni le predice **\|λ\| sotto carico**, non lo spettro; α eterogeneo dà un fondo quasi 1/f ma con fluttuazioni minuscole (manca la sincronia) |
| esperimenti 16–17 (talamo) | una corrente comune lenta e debole sul 50% dei neuroni dà **EEG ≥ 0,7 su tutti i semi** con poca perdita di memoria, ma il fondo è **copiato dall'ingresso**; l'anello talamo–corteccia semplice crea un'oscillazione artificiale |
| esperimenti 18–19 (GA sulle prestazioni, scala) | ricetta stretta e robusta per i compiti: **g ≈ 3,9, inh ≈ 0,62, α 1, λ ≈ 0**; regge a 32³ e 48³ e la memoria cresce (MC 27 → 35). Senza talamo l'EEG è 0, con il talamo è l'ingresso copiato (88–98%) |
| esperimento 20 (compiti lunghi) | su centinaia di cicli la classifica **si ribalta**: vincono le reti con α eterogeneo (memoria di lavoro ~1 a 700 cicli), la ricetta della baseline 2 è a metà. La memoria lunga sta nella **soglia adattiva** e nella membrana dei singoli neuroni, non nei pesi; l'EEG non compare |
| esperimento 21 (GA sulla batteria completa) | premiando insieme brevi e lunghi il GA **non supera** la rete α 0,1–1 della prova 20: il conflitto breve/lungo è duro con questi geni. Scoperta: la ricetta delle prestazioni con **α 0,91** tiene quasi tutta la memoria breve (MC 28) e porta la memoria di lavoro a 700 cicli da 0,59 a 0,86. L'EEG non compare |
| esperimento 22 (soglia come causa) | la memoria lunga ha **due magazzini ridondanti**: la soglia adattiva e i pesi di Hebb. Se la soglia dimentica (perdita λ 1/20) la tengono i pesi (fino a 0,89 a 400–700 cicli); togliendo entrambi va al caso. η 2 rende le reti caotiche; η 0,5 tiene MC 29 e alza la memoria lunga. L'EEG non compare |
| esperimento 23 (bRain, ritardi) | con i ritardi di conduzione la rete genera da sola un **ritmo collettivo** (periodo 4–5 cicli, a 3 livelli χ² 0,94, MC 15); senza ritardi lo stesso intorno dà solo l'alternanza a periodo 2. È un orologio regolare, non un EEG. Indizio: a 2 livelli un fondo a raffiche sotto carico (EEG 0,52, MC 24) senza talamo |
| esperimento 24 (bRain, ritardi e compiti) | a parità di vicini i ritardi **aiutano** (MC più alta, niente periodo 2), ma l'intorno denso di 2 livelli **peggiora tutto** rispetto a 1 livello ((S+L)/2 0,61 contro 0,71 e 0,78), soprattutto il ritmo nel silenzio e la memoria lunga. Per bRain: intorno piccolo più poche connessioni lontane con ritardo |
| esperimento 25 (bRain, sequenze) | le reti a 1 livello ricordano l'**ordine** di 4 simboli sopra il caso (0,44–0,59 contro 0,25) ma solo agli estremi: curva a U della posizione seriale (primo e ultimo 0,55–0,90, quelli in mezzo 0,26–0,40), svanisce in 150–300 cicli. Il secondo ordine (A B A C) è troppo facile (~1 per tutte). EEG alto solo per il ritmo dei simboli. Banco di prova delle connessioni lontane con ritardo |
| esperimento 26 (bRain, connessioni lontane) | poche connessioni lontane (M 4–16 per neurone, distanza 4–7) **peggiorano l'ordine** (posizioni 2–3 da 0,40 a 0,32–0,37, terzo ordine da 0,98 a 0,75–0,85) ma, con il ritardo vero, **alzano molto la memoria breve** (MC 29 → 49 nella rete delle prestazioni, quasi il tetto della misura; con ritardo 1 nessun guadagno). Il prezzo è la memoria lunga (0,93 → 0,46–0,59): di nuovo il conflitto breve/lungo, (S+L)/2 non migliora |
| esperimento 27 (bRain, ritardi eterogenei) | con un ritardo diverso per sinapsi (1–3 cicli) la rete α 0,1–1 alza la memoria breve (MC 17,6 → 27) **tenendo quasi tutta quella lunga** (0,93 → 0,87): (S+L)/2 da 0,76 a **0,84**, con M 4 lontane **0,85**, su tutti i 3 semi; record della batteria, sopra la α 0,1–1 a 32³ (0,81). Il conflitto breve/lungo non è duro. La rete delle prestazioni invece perde la memoria lunga. L'ordine non migliora; compare un ritmo collettivo di periodo ~16 cicli, non un EEG. **Confermato** su 3 semi nuovi (0,84 contro 0,74) e a 32³ (**0,86** contro 0,79, nuovo record); M 4 J 2 invece è fragile (crolla su un seme). Ricetta adottata: α 0,1–1 J 2 |
| esperimento 28 (bRain, MC lunga) | con ritardi fino a 300 la memoria breve della rete delle prestazioni con J 2 è **64,5** (49 con la misura vecchia) e quella della baseline 4 a 32³ **56,2** (39). Due forme: memoria a scalino (prestazioni: ricordo perfetto fino a ~50 cicli, poi niente) e coda lunga (reti α). Il limite è la rete, non il lettore (da 1.000 a 4.000 neuroni +4–13%). I ritardi aggiungono capacità lineare e non lineare insieme. Il punteggio S va rivisto: conta la MC solo fino a 25 |
| esperimenti 29–30 (bRain, GA con i ritardi e conferma) | punteggio breve v2 (MC300, C2, NARMA). Il GA con i geni J e M trova tre famiglie: **lunga** (α basso, η 0,58, J 4 M 5; L 0,94), **breve** (prestazioni J 4 M 2; C2 180) ed **equilibrata** (J 3 M 5). Sui semi nuovi **tutte e tre battono la baseline 4 su ogni seme** (0,79–0,81 contro 0,74); a 32³ la lunga fa **0,818** contro 0,789, record v2. Il conflitto breve/lungo si sposta ma resta. Le connessioni lontane portano oscillazioni collettive su alcuni semi (α M4 J2 crolla di nuovo sul seme 3) |
| esperimento 31 (bRain fase B, due popolazioni) | la rete breve e la rete lunga del GA nello stesso cubo, con un solo lettore: **ogni miscela batte entrambe le reti pure** (moduli 50/50 **0,856**, mista 25% veloci 0,847, contro 0,80). Con il 25% di neuroni veloci la memoria breve sale (S2 0,66 → 0,75) e la lunga resta 0,94. La frazione veloce è una manopola fra breve e lunga; due moduli separati rendono più dell'impasto. La miscela spegne le oscillazioni della rete lenta. EEG 0 |
| esperimento 32 (bRain fase B, moduli e scala) | **a 32³ i moduli 50/50 fanno 0,893**, record della batteria (S2 0,86, L 0,93, MC300 64), contro 0,818 della rete lunga pura e 0,789 della baseline 4. Con la scala i moduli guadagnano il doppio delle reti pure. I moduli battono i neuroni sparsi a ogni quota; fra 25 e 75% di veloci la quota conta poco (moduli 25 il più stabile a 16³, 0,864). Nessuna oscillazione, EEG 0 |
| esperimento 33 (bRain fase B, conferma dei moduli) | **moduli 50/50 confermati a 32³**: 0,900 e 0,891 sui semi nuovi, **0,894 su 4 semi** (tutti fra 0,890 e 0,900), +0,074–0,083 sulla rete lunga pura a ogni seme. Il guadagno è nella memoria breve (S2 0,69 → 0,86, L 0,95 → 0,93). A 32³ i moduli 25 fanno peggio (0,857) e su un seme oscillano (periodo ~120, 53% della potenza). Candidata baseline 5: moduli 50/50 |
| esperimento 34 (bRain fase B, moduli isolati) | **il confine conta poco**: isolare i moduli (tagliare tutte le sinapsi fra veloce e lenta) costa 0,010 (0,893 → 0,883), non più che tagliare lo stesso numero di sinapsi a caso (0,878). Letti da soli, il modulo veloce ha la memoria breve migliore (S2 0,91, L 0,77) e quello lento la lunga (S2 0,75, L 0,95); insieme fanno 0,893. Il guadagno viene da due magazzini letti insieme. Il confine passa il ritmo alla lastra veloce e memoria breve a quella lenta, ma pesa poco sul punteggio |
| esperimento 35 (bRain fase B, moduli piccoli) | a parità di quota (50%) **la forma dei moduli conta poco**: 2 lastre 0,893, 4 lastre 0,889, 8 cubi 16³ 0,883, 64 cubi 8³ 0,883. Più contatto fra veloce e lenta (4% → 22%) non aiuta; cala appena la memoria lunga. Le 2 lastre restano la baseline 5 |

## Prima parte: il modello originale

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

**Risultati**: fitness da 0,74 a 0,95, ma **la fitness era stata aggirata** (primo
imbroglio). Gli spettri vincenti erano quasi bianchi e le reti fortemente caotiche
(λ ≈ +3: una perturbazione si moltiplica per 20 a ogni ciclo). Scoperta collaterale: il
comando `autcell lyapunov` **non era valido** in modalità frequenza e con la
retrodiffusione, perché non rinormalizzava `conc` né riallineava i contatori. Negli
script abbiamo usato un metodo corretto; il comando è stato corretto il 3 dicembre
([`model.md`](../model.md) §7.1).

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

## La baseline (3 dicembre 2026)

Lo stato del modello originale dopo i primi cinque esperimenti, fissato dal tag
`baseline-2026-12-03`.

**Le configurazioni di riferimento** (16³, punteggio 0,55, λ circa 0,12–0,15):

| famiglia | guadagno | pendenza | inibizione | refrattario | note |
|---|---|---|---|---|---|
| A | 6,0 | 3,27 | 65% | 2,61 | soglia moltiplicativa, solo Hebb |
| B | 3,57 | 2,2–2,7 | 42% | 4,3–4,9 | soglia moltiplicativa, Hebb lento |

I parametri esatti sono in
[`2026-12-03-evolutivo-eeg-giro3/migliori.json`](2026-12-03-evolutivo-eeg-giro3/migliori.json).

**Cosa sa fare**: reti vive e debolmente caotiche, con un ritmo collettivo, spettro
largo e ampiezza che va e viene.

**Cosa non sa fare**: lo spettro 1/f. Con una fitness onesta nessuna combinazione dei
parametri, a nessuna dimensione, dà più potenza alle frequenze lente. La causa
probabile è strutturale: nel modello tutto avviene su scale di 1–5 cicli (ritardi di 1
ciclo, soglia con costante `refractory`, uscita istantanea del neurone). Non esiste
nessun processo lento, mentre nel cervello ci sono la costante di tempo della membrana,
le correnti di adattamento e molte scale spaziali. Da qui la
[proposta dei processi lenti](../proposte/2026-12-03-processi-lenti.md).

## Seconda parte: la membrana con memoria

Dal 3 dicembre il modello ha un processo lento opzionale: il potenziale di membrana è un
integratore con perdita, `V = (1 − α)·V_prec + α·net` (`neuron.membrane_alpha`; con
α = 1 il modello è identico alla baseline). Formula e motivazione in
[`model.md`](../model.md) §3.2, paralleli biologici in [`membrana.md`](../membrana.md).

### 6. Primo test della membrana

**Perché**: verificare se un processo lento porta l'1/f che la baseline non trovava.

**Risultati**:
- con i parametri della baseline la membrana **spegne la dinamica** (oscillazione pura
  o rete congelata): il filtro riduce il guadagno effettivo dell'anello di retroazione;
- con un **guadagno 2–4 volte più alto** α regola la pendenza dello spettro: α = 1 →
  β ≈ −1,3; α = 0,5 → β 0,6–1,1; α = 0,2 → β 2,5–3 (troppo ripido);
- il tetto di 0,55 della baseline è superato (0,74 con caos nel range);
- con α = 0,2 compaiono per la prima volta **pause quiete interrotte da raffiche**.

### 7. Algoritmo genetico, giro 4 (con la membrana)

**Perché**: trovare il compromesso tra guadagno, α e caos, con α come gene, e poi
verificare se le reti migliori reggono con semi casuali diversi.

**Risultati**:
- 24 reti su 82 a fitness ≥ 0,99 (v3); **la ricetta**: guadagno 18–33, α 0,29–0,35
  (`τ_m` ≈ 3 cicli), inibizione 65%, refrattario 2,6, pendenza ~3,3, solo Hebb,
  modalità ampiezza, soglia moltiplicativa → β 1,3–2,0, λ 0,07–0,15. L'evoluzione ha
  scartato Kandel, retrodiffusione, modalità frequenza e soglia additiva;
- le reti migliori mostrano **stati up/down**: raffiche alternate a lunghe pause quiete,
  come la corteccia nel sonno a onde lente;
- la zona buona è stretta: piccoli spostamenti di refrattario, α, inibizione o
  pendenza portano a caos forte o a una rete congelata;
- con semi casuali diversi λ varia da 0,003 a 0,50 e circa 1 rete su 4 si spegne
  lentamente (il seme 4 le uccide tutte);
- guardando gli spettri di robustezza emerge un sospetto: alcune reti con punteggio
  1,00 hanno una "gobba" larga con il fondo piatto, non un 1/f.

### 8. Fitness v4

**Perché**: il sospetto del giro 4 si conferma come terzo imbroglio. Il fit robusto
del fondo scarta i punti sopra la retta, e così una gobba larga con il fondo piatto
alle basse frequenze veniva letta come 1/f.

**Risultati**:
- la v4 aggiunge **β_basso**, la pendenza sotto il picco (0,003–0,03 cicli⁻¹), come
  fattore moltiplicativo. Sui segnali sintetici le gobbe passano da 0,99 a 0, gli EEG
  sintetici restano invariati;
- rivalutando il giro 4 (tracce rigenerate: il modello è deterministico): reti a
  fitness ≥ 0,99 da 24 a **13**, tutte sulla ricetta, che quindi regge;
- ma sui semi diversi i run con un vero spettro da EEG sono **5 su 20** (la v3 ne
  contava 13): **la ricetta è fragile**;
- limite: con 3.500 cicli utili β_basso è rumoroso per gli stati up/down più lenti;
  servono run più lunghi.

## Terza parte: la velocità

### 9. Ottimizzazione della velocità

**Perché**: i prossimi esperimenti richiedono molti più run (ogni individuo su 3–4
semi, run 2–3 volte più lunghi, reti più grandi), e sul Pi 4 un giro evolutivo durava
già 1–2 ore.

**Risultati** (dettagli in [`prestazioni.md`](../prestazioni.md)):
- il backend NumPy è **limitato dalla banda di memoria**: ~70% del tempo va in Hebb e
  nell'applicazione di Δw, e ogni operazione vettoriale rilegge tutti i pesi. Il passo
  1 (presinaptici con alone, `weight_stats_every`) guadagna il 4–16% con risultati
  identici bit per bit; riscrivere Hebb "in place" non dà nulla;
- il passo 2 è un **backend Numba** che fa un ciclo completo in un kernel compilato e
  parallelo: 5–7 volte più veloce di NumPy con 4 thread. Non è identico bit per bit,
  ma le statistiche coincidono (rete migliore del giro 4 con 3 semi: punteggio EEG
  1,000/0,887/0,940 contro 1,000/0,883/0,912 con NumPy). Supporta solo Hebb;
- sul **Mac M1** tutto è 8–9 volte più veloce che sul Pi 4: con Numba e 4 thread
  0,21 / 1,11 / 3,6 / 8,4 ms/ciclo da 16³ a 64³. Per l'algoritmo genetico conviene
  usare 8 processi da 1 thread (~1.150 cicli/s a 32³).

## Quarta parte: robustezza a 32³

### 10. Algoritmo genetico, giro 5 ("GA robusta")

**Perché**: rendere robusta la ricetta del giro 4 (oggi 5 run su 20 con semi diversi
hanno un vero spettro da EEG), già alla dimensione di 32³. Ogni individuo valutato su 4
semi, fitness = minimo sui semi; 32³, 10.000 cicli, backend Numba, 8 processi.

**Risultati**:
- nessun individuo ha 3 semi buoni su 4; il miglior minimo è 0,31. Solo 8 run su 360
  hanno fitness del seme ≥ 0,8;
- **a 32³ la ricetta del giro 4 è troppo caotica**: λ ha mediana 0,36, e solo il 12% dei
  run cade in 0,02–0,2. Il GA frena il caos alzando l'inibizione fino al limite del
  gene (0,75);
- guardando le tracce, il "migliore" è una rete quasi ferma che **deriva lentamente**
  (una rampa da 0,04 a 0,08): la fitness toglie solo il trend lineare e la curvatura
  della rampa passa per uno spettro ripido. È il **quarto imbroglio**;
- **a 32³ il transitorio dura ~4.000 cicli** (mediana), non 1.500: in 19 dei 31 run con
  punteggio EEG ≥ 0,8 la salita iniziale cade nella finestra di misura e fa la parte
  "1/f" dello spettro. Le reti stazionarie a 32³ non mostrano gli stati up/down del 16³;
- finché tutti i minimi sono vicini a 0, la fitness = minimo non dà direzione al GA.

## Quinta parte: la capacità di apprendere

### 11. Memory capacity ([`2026-12-03-memoria`](2026-12-03-memoria/README.md))

**Perché**: l'obiettivo non è solo un'attività da EEG ma una rete che sappia apprendere.
Primo passo: quanta informazione sugli ingressi passati conserva la rete, e se le reti
"da EEG" sono migliori delle altre.

**Impostazione**: corrente esterna (`Simulation.ext`) su un 20% dei neuroni, segnale
casuale indipendente a ogni ciclo; readout lineare (ridge) da 1.000 neuroni che
ricostruisce l'ingresso di k cicli prima; MC = Σ r²(k), k = 1…50. 12 reti × 3 semi × 2
ampiezze, 16³, Numba, Pi 4.

**Risultati**:
- la memoria **cala in modo netto con il caos**: MC ≈ 20–25 nelle reti ordinate ma vive
  (A, guadagno 3–4, λ ≈ −0,01), 8–14 con caos debole, 2–7 con caos forte;
- la **ricetta EEG** del giro 4 (guadagno 18, α 0,35) ha MC 3–5: ricorda bene solo gli
  ultimi 1–3 cicli; a parità di λ la membrana non aiuta;
- è il risultato classico del reservoir computing: la memoria lineare è massima appena
  dal lato ordinato del bordo del caos. **Spettro da EEG e memoria sembrano in
  tensione.**

### 12. Compiti non lineari ([`2026-12-03-nonlineare`](2026-12-03-nonlineare/README.md))

**Perché**: nel reservoir computing i compiti non lineari spesso spostano il massimo
verso il bordo del caos; le reti "da EEG" potrebbero avere un vantaggio che la memoria
lineare non vede.

**Risultati** (stesse reti e impostazione dell'esperimento 11): capacità quadratica e
incrociata, XOR ritardato e NARMA-10 sono tutti **massimi nelle reti A ordinate ma
vive** (guadagno 4: QC 12,5, XOR 10, NARMA-10 con errore 0,25) e calano con il caos;
la ricetta EEG è tra le peggiori (QC 2–3, NARMA 0,77). Le reti ordinate sono anche le
più non lineari: basta la parte curva della sigmoide, non serve il caos. **Il massimo
non si sposta**: la tensione tra spettro da EEG e capacità di calcolo vale anche qui.

### 13. EEG e memoria insieme ([`2026-12-03-eeg-memoria`](2026-12-03-eeg-memoria/README.md))

**Perché**: cercare una rete con spettro da EEG **e** memoria, prima con un GA (fitness
EEG v4 × cancello largo sul caos × MC/20), poi con una mappa regolare guadagno × α ×
inibizione (728 run) senza fitness da aggirare.

**Risultati**: le due proprietà occupano **zone disgiunte**. Le reti da EEG (EEG ≥ 0,8)
hanno MC al massimo 6,5; nessuna rete con MC alta ha un fondo 1/f. Il GA, senza
gradiente, ha perfezionato di nuovo le rampe lisce (quinto imbroglio: la v5 deve
penalizzare la deriva). La mappa trova che la memoria **convive con un ritmo** (guadagno
6, α 0,5, inibizione 0,5: oscillazione a ~0,1 cicli⁻¹, MC 11–19) ma non con il fondo
aperiodico, che qui nasce solo da grandi fluttuazioni collettive. Ipotesi: **sincronia
(EEG) contro diversità (memoria)** in una rete omogenea; idee da provare: costanti di
tempo eterogenee, spettro durante l'ingresso, modularità.

### 14. EEG sotto carico ([`2026-12-04-carico`](2026-12-04-carico/README.md))

**Perché**: cambio di approccio, premiare le prestazioni nei compiti (difficili da
imbrogliare) e verificare l'EEG durante l'ingresso. Prova pilota senza GA sulla griglia
della mappa (364 run).

**Risultati**: **nessuna correlazione** tra prestazioni ed EEG (Spearman −0,10 sotto
carico, −0,09 a riposo). Il predittore delle prestazioni è **|λ| sotto carico** (−0,76):
le reti migliori (MC fino a 28) sono al bordo del caos con l'ingresso acceso, spesso
congelate a riposo, e hanno uno spettro piatto. Sotto carico compaiono fondi 1/f anche in
reti ferme a riposo, ma con poca memoria. Per un GA sulle prestazioni servono geni nuovi
(α eterogeneo, moduli) perché la verifica dell'EEG dica qualcosa.

### 15. α eterogeneo ([`2026-12-04-alfa-eterogeneo`](2026-12-04-alfa-eterogeneo/README.md))

**Perché**: un fondo 1/f senza sincronia (McWhorter): ogni neurone con il suo α,
log-uniforme tra α_min e α_max (nuovo parametro `neuron.membrane_alpha_min`), sulle reti
migliori della prova 14 (240 run).

**Risultati**: lo spettro sotto carico si inclina verso 1/f (β da −1,25 a ≈ +1) e le reti
vanno al bordo del caos (le reti a guadagno alto smettono di essere caotiche e rendono
di più). Ma le fluttuazioni della media diventano minuscole (CV 0,0002–0,001, sotto la
soglia della v4): forma da EEG senza ampiezza, perché senza sincronia la media cancella
tutto. Forma e prestazioni restano in leggero conflitto (−0,31); il miglior compromesso
(guadagno 8, inibizione 0,65, α 0,1–1: forma 0,79, MC 17) vale per un seme solo.

### 16. Talamo ([`2026-12-04-talamo`](2026-12-04-talamo/README.md))

**Perché**: riportare l'ampiezza persa con l'α eterogeneo con un ingresso comune lento a
tutti i neuroni, come quello del talamo (192 run).

**Risultati**: con un talamo debole e lento la rete migliore ha EEG 0,87 e prestazione 0,86
(MC 26, quasi come senza talamo): EEG alto e prestazioni alte nella stessa rete. Ma lo
spettro è per lo più una copia dell'ingresso (r² 0,5–0,98); la rete aggiunge un ritmo.
Sincronia e memoria convivono se la sincronia arriva da fuori ed è debole.

### 17. Talamo 2 ([`2026-12-04-talamo-2`](2026-12-04-talamo-2/README.md))

**Perché**: verificare il talamo esterno della prova 16 su 8 semi, provarlo su una parte
dei neuroni e chiudere l'anello talamo–corteccia (280 run).

**Risultati**: la ricetta regge (g 4 α 1, k 0,05, τ 20: EEG ≥ 0,7 in 8 semi su 8,
prestazione 0,76, MC 22). Con il talamo su metà dei neuroni costa meno della metà
(prestazione 0,81, MC 24, EEG ≥ 0,7 in 4 semi su 4). Il fondo resta copiato dal talamo.
L'anello inibitorio spegne le fluttuazioni; quello eccitatorio diventa un oscillatore di
rilassamento (artefatto della standardizzazione) e costa memoria.

### 18. GA sulle prestazioni ([`2026-12-04-ga-prestazioni`](2026-12-04-ga-prestazioni/README.md))

**Perché**: premiare solo i compiti, con il talamo sul 50% dei neuroni come ambiente, e
guardare l'EEG delle reti migliori (15 generazioni, 882 run).

**Risultati**: il GA converge su g 3,9 inh 0,62 α 1 (prestazione 0,85, MC 27, λ ≈ 0),
vicina alla rete di riferimento; l'α eterogeneo sparisce. La maggior parte delle reti brave
ha EEG ≥ 0,7, ma tra le reti buone prestazione ed EEG sono in leggero conflitto (−0,29).

### 19. Scala ([`2026-12-04-scala-talamo`](2026-12-04-scala-talamo/README.md))

**Perché**: verificare se la ricetta della prova 18 e l'EEG sotto talamo reggono a 32³ e
48³ (76 run, 4 semi, 15.000 cicli).

**Risultati**: la ricetta regge e la memoria cresce con la rete (MC 33–36 a 48³); il
vantaggio della migliore del GA sul riferimento si riduce (+3,2 di MC a 16³, +1,0 a 48³).
Il talamo costa sempre 2–2,5 di MC. Senza talamo l'EEG è 0; con il talamo è 0,95–1,00 ma il
talamo spiega l'88–98% dell'attività.

### 20. Compiti lunghi ([`2026-12-05-compiti-lunghi`](2026-12-05-compiti-lunghi/README.md))

**Perché**: l'EEG come conseguenza; i compiti di prima guardavano indietro al massimo ~50
cicli. Quattro compiti nuovi su centinaia di cicli (`autcell/analysis/long_tasks.py`), più
quelli di sempre, su 5 reti × 4 semi.

**Risultati**: tutte le reti ricordano gli eventi per centinaia di cicli; vincono le
reti con α eterogeneo (memoria di lavoro 0,92–0,97 a 400–700 cicli), mentre sui compiti
brevi vince la ricetta della baseline 2 (MC 29). Due controlli: la memoria lunga non sta
nei pesi (Hebb congelato) ma nella soglia adattiva e nella membrana. L'EEG non compare (le
reti migliori sui tempi lunghi hanno EEG 0–0,26).

### 21. GA sulla batteria completa ([`2026-12-05-ga-batteria`](2026-12-05-ga-batteria/README.md))

**Perché**: il GA della prova 18 guardava solo i compiti brevi e aveva eliminato l'α
eterogeneo, il migliore sui lunghi (prova 20). Qui la fitness è (brevi + lunghi) / 2 e
l'EEG si misura soltanto.

**Risultati**: 6 generazioni, 64 reti. La rete tipica migliora (0,41 → 0,70), la migliore
quasi no (0,768 → 0,771), e su 4 semi con i run lunghi il vincitore del GA non si conferma:
resta prima la α 0,1–1 della prova 20 (0,766). Nessuna rete ha insieme brevi e lunghi
sopra 0,8. La sorpresa è la ricetta delle prestazioni con α 0,91 (0,757): MC 27,9 e memoria
di lavoro 0,86 a 400–700 cicli (contro 0,59 con α 1). EEG medio ≤ 0,14 nelle reti migliori.

### 22. La soglia come causa della memoria lunga ([`2026-12-06-soglia`](2026-12-06-soglia/README.md))

**Perché**: la prova 20 aveva visto la memoria lunga nella soglia, senza provare che ne
fosse la causa. Due parametri nuovi del modello, la velocità η e la perdita λ della soglia
(`docs/model.md` §3.3), permettono di manipolarla.

**Risultati**: con la perdita la memoria a 400–700 cicli cala fino a λ 1/100 (0,54 → 0,32
nella rete delle prestazioni), ma con λ 1/20 torna, e nella rete del GA sale a 0,89. Il
controllo con Hebb spento mostra perché: la memoria ha due magazzini ridondanti, la soglia e
i pesi; togliendo entrambi va al caso (8 prove su 8). η 2 rende le reti caotiche (memoria al
caso, MC dimezzata nella rete del GA); η 0,5 tiene MC 29 e porta la memoria lunga a 0,61.
EEG invariato.

### 23. bRain, i ritardi di conduzione ([`2026-12-06-ritardi`](2026-12-06-ritardi/README.md))

**Perché**: i ritardi, con l'inibizione, sono il meccanismo classico delle oscillazioni di
rete; il modello li aveva già, ma con 1 livello valevano tutti 1 ciclo.

**Risultati**: 1, 2 e 3 livelli con e senza ritardi (opzione nuova `grid.delays`), guadagno
ricalibrato, 2 reti, 144 run. Senza ritardi un intorno grande dà solo l'alternanza a periodo
2 di tutti i neuroni (χ² fino a 1, MC 3–9). Con i ritardi la rete genera un ritmo collettivo
di periodo 4–5 cicli, che a 3 livelli è quasi tutto sincrono (χ² 0,94) con MC 15. È un
orologio (righe strette), non un EEG (v4 0). I ritardi aiutano la memoria rispetto allo
stesso intorno senza ritardi (MC 22–24 contro 3–14), ma nessuna struttura supera 1 livello
(MC 29). Indizio da verificare: a 2 livelli, appena sotto l'accensione, un fondo a raffiche
sotto carico, EEG 0,52 su 3 semi con MC 24, senza talamo.

### 24. bRain, i ritardi e i compiti ([`2026-12-06-ritardi-compiti`](2026-12-06-ritardi-compiti/README.md))

**Perché**: dopo la baseline 3 le capacità sono l'obiettivo e l'EEG un obiettivo
secondario; la prova 23 non aveva misurato la batteria completa con i ritardi.

**Risultati**: le reti prestazioni e α 0,1–1, 1 livello contro 2 livelli con e senza
ritardi, c 1–3, 2 semi, 144 run. A parità di vicini i ritardi aiutano: MC 21–25 contro 9–14
e nessuna alternanza a periodo 2 (che senza ritardi, da c 1,5, porta il punteggio a 0,19).
Ma 1 livello vince sempre: (S+L)/2 0,71 contro al massimo 0,61 nella rete delle prestazioni,
0,78 contro 0,61 nella rete α, che a 2 livelli perde il ritmo nel silenzio (0,93 → 0,07) e
parte della memoria lunga. Il fondo a raffiche sotto carico si riproduce (EEG 0,52–0,54 in
4 run su 6) con β ≈ −2 e ampiezza dell'1%, insieme a una perdita sui compiti.

### 25. bRain, le sequenze ([`2026-12-06-sequenze`](2026-12-06-sequenze/README.md))

**Perché**: il punto 5 della proposta bRain chiedeva sequenze, e la batteria misurava solo
quale simbolo è arrivato, non in che ordine; serve il riferimento delle reti a 1 livello
prima delle connessioni lontane con ritardo.

**Risultati**: due compiti nuovi (ordine di A B C D casuale; secondo ordine A B A C), le 5
reti della baseline 3 a 16³ e α 0,1–1 a 32³, 88 run. L'ordine si ricorda sopra il caso
(0,44–0,59 contro 0,25) con la curva a U della posizione seriale: primo e ultimo simbolo
0,55–0,90, quelli in mezzo 0,26–0,40; il ricordo svanisce in 150–300 cicli. Classifica
come la memoria lunga (α 0,1–1 davanti, prestazioni ultima), 32³ non migliora. Il secondo
ordine è a ~1 per tutte: troppo facile. EEG alto solo nei run in cui lo impone il ritmo
dei simboli.

### 26. bRain, le connessioni lontane ([`2026-12-06-lontane`](2026-12-06-lontane/README.md))

**Perché**: la prova 25 aveva lasciato le posizioni centrali dell'ordine a 0,26–0,40 e la
prova 24 indicava un intorno di 1 livello più poche connessioni lontane con ritardo. Una
catena di ritardi è una memoria ordinata: ipotesi, le posizioni 2–3 salgono sopra 0,4.

**Risultati**: opzione nuova `grid.long_range` (M sinapsi lontane per neurone, distanza
4–7, ritardo = distanza oppure 1 come controllo); α 0,1–1 e prestazioni η 0,5, M 0/4/8/16,
3 semi, ordine, terzo ordine (A B C A B D, passo 100) e batteria, 216 run. L'ordine
**peggiora** con qualunque M (posizioni 2–3 0,40 → 0,32–0,37 nella rete α; terzo ordine
0,98 → 0,75–0,85), con e senza ritardo. Sorpresa: con il ritardo vero la **memoria breve
sale molto** (MC 28,8 → 49 nella rete delle prestazioni, S 0,92; con ritardo 1 resta 27–29):
le connessioni lontane lente fanno da linee di ritardo. MC 49 è vicina al tetto della
misura (51). Il prezzo è la memoria lunga (0,93 → 0,46–0,59 a 400–700 cicli) e il ritmo
nel silenzio; (S+L)/2 non migliora (α M 4 pari, 0,76). Nella rete delle prestazioni un
lettore sulla sola soglia ricorda l'ordine quanto gli stati. EEG invariato.

### 27. bRain, i ritardi eterogenei ([`2026-12-07-ritardi-var`](2026-12-07-ritardi-var/README.md))

**Perché**: la prova 26 aveva mostrato che è il ritardo a far salire la memoria breve, ma
le connessioni lontane mescolano le tracce dei neuroni e costano la memoria lunga. Un
ritardo diverso per ogni sinapsi locale potrebbe dare il guadagno senza il costo.

**Risultati**: opzione nuova `grid.delay_jitter` (ritardo di base più 0–J cicli per
sinapsi); J 2 e J 4, da soli e con M 4 connessioni lontane, sulle reti della prova 26, 144
run. Nella rete α 0,1–1, J 2 porta la MC da 17,6 a 27 e S da 0,63 a 0,80 tenendo la
memoria di lavoro a 400–700 cicli a 0,87 (0,93) e il ritmo nel silenzio a 0,93: (S+L)/2 da
0,76 a **0,84** su tutti e 3 i semi; con M 4, **0,85**, il valore più alto mai misurato
sulla batteria. Migliorano anche QC, XC e NARMA. Nella rete delle prestazioni la MC va al
tetto (47–50) ma la memoria lunga crolla: (S+L)/2 scende. L'ordine non migliora (0,36–0,39).
Nella rete α con J 4 compare un ritmo collettivo di periodo ~16 cicli (riga stretta, non
EEG). **Conferma** (52 run): sui semi nuovi 3–5 J 2 dà 0,84 contro 0,74 (6 semi su 6), a
32³ **0,86** contro 0,79 su 2 semi, il nuovo record; M 4 J 2 crolla sul seme 3 (0,65) per
un'oscillazione collettiva lenta. Ricetta adottata: α 0,1–1 J 2, senza connessioni lontane.

### 28. bRain, la memoria breve con un metro più lungo ([`2026-12-07-mc-lunga`](2026-12-07-mc-lunga/README.md))

**Perché**: la MC della batteria (ritardi 1–50, 1.000 neuroni letti, 7.000 cicli) non può
superare 50, e con i ritardi delle prove 26–27 molte reti ci erano arrivate.

**Risultati**: 30.000 cicli, ritardi fino a 300, lettori di 500–4.000 neuroni, più la
capacità non lineare di grado 2 (C2, Dambre et al. 2012); 25 run, 9 reti. Con 4.000
neuroni letti: prestazioni η 0,5 J 2 **MC300 64,5** (MC50 49), α J 4 59,6, baseline 4 a 32³
**56,2** (39), α M0 a 16³ 26,5. Le reti delle prestazioni hanno una memoria a scalino (r² ≈ 1
fino a un ritardo, poi crolla), le reti α una coda lunga (r² sopra 0,03 fino a ~200 cicli);
la scala allunga soprattutto la coda. Da 1.000 a 4.000 neuroni letti la MC sale solo del
4–13%: il limite è la rete. C2 invece cresce con i neuroni letti (α: quasi il doppio) fino
a saturare a ~225 nelle prestazioni J 2 e M 4. J 2 alza insieme MC e C2: i ritardi
aggiungono capacità, lo scambio resta con la memoria lunga. Controlli a 0,03–0,07; la
verifica ridà la MC vecchia. EEG 0,81 in un run (α J 4): l'oscillazione di periodo 16, una
riga stretta.

### 29–30. bRain, il GA con i geni dei ritardi e la conferma ([`2026-12-07-ga-ritardi`](2026-12-07-ga-ritardi/README.md))

**Perché**: le prove 26–27 hanno mostrato che i ritardi spostano il bordo fra memoria breve
e lunga, e la prova 28 che il vecchio punteggio S non vedeva più le differenze.

**Risultati**: punteggio breve v2 = media di min(MC300/60, 1), min(C2/200, 1),
1 − NARMA-10 (`short_score_v2`). GA a 16³ con 7 geni (guadagno, inibizione, α, rapporto α,
η, J, M), 6 generazioni, 496 run. Fitness = media − dev. std su 2 semi di (S v2 + L)/2.
Migliore 0,810 (g 6,4, inh 0,50, α 0,04–0,49, η 0,58, J 4 M 5; S2 0,68, L 0,94) contro 0,743
del migliore riferimento. Tutte le reti sopra 0,75 hanno J 3–4. Tre famiglie: lunga,
breve (prestazioni con J 4 M 2: S2 0,91, C2 182, ma ritmo nel silenzio 0,46) ed
equilibrata (J 3 M 5).

**Conferma** (96 run, semi nuovi 2–5): lunga 0,794, breve **0,808** (peggiore seme 0,798),
equilibrata 0,797, baseline 4 0,744. Ognuna batte la baseline 4 su ogni seme. A 32³
(semi 0–1) la lunga fa **0,818** contro 0,789, il record con il punteggio v2. Fra le
famiglie le differenze sono rumore. Sul seme 5 le due famiglie con M 5 hanno
un'oscillazione di periodo ~40 cicli che costa il ritmo nel silenzio; α M4 J2 crolla di
nuovo sul seme 3 (0,33). EEG ≈ 0 nelle reti buone.

### 31. bRain fase B, due popolazioni nello stesso cubo ([`2026-12-08-due-popolazioni`](2026-12-08-due-popolazioni/README.md))

**Perché**: il GA ha trovato una rete breve (S2 0,90, L 0,71) e una lunga (S2 0,66, L 0,94),
e nessuna con le due memorie insieme.

**Risultati**: guadagno ed η per neurone nel modello (`Simulation.gain_map`,
`th_rate_map`). Rete lunga (J 4 M 5) con una parte dei neuroni che prende i geni della
breve (guadagno, η, α, inibizione, 2 connessioni lontane su 5). Batteria completa, semi
0–5. Moduli 50/50 (due metà del cubo) **0,856**, mista 25% 0,847, mista 50% 0,842, mista
75% 0,837; reti pure 0,803 e 0,799, baseline 4 0,748. Il seme peggiore di ogni miscela
(0,807–0,825) è sopra la media delle pure. Con il 25% di veloci S2 0,75 e L 0,94 (ritmo
0,97). Dal 25 al 75% S2 sale da 0,75 a 0,86 e L scende da 0,94 a 0,81. Due moduli
separati danno più memoria breve dell'impasto (0,85 contro 0,81). La riga di periodo 42
della rete lenta (82% della potenza sul seme 5) sparisce nelle miscele (≤ 9%). EEG 0. La
rete lenta pura rifatta con il codice nuovo ridà la prova 29 identica.

### 32. bRain fase B, moduli e scala ([`2026-12-08-moduli-scala`](2026-12-08-moduli-scala/README.md))

**Perché**: dopo la prova 31, la curva dei moduli e la prova della scala.

**Risultati**: a 16³ (semi 0–5) moduli 25 **0,864** (seme peggiore 0,844, S2 0,79, L 0,94),
moduli 50 0,856, moduli 75 0,857: i moduli battono i neuroni sparsi alla stessa quota di
0,01–0,02. A 32³ (semi 0–1) moduli 50/50 **0,893** (0,897 e 0,890; S2 0,86, L 0,93, MC300
64), mista 25 0,860, lunga pura 0,818, baseline 4 0,789. Nessuna deriva, nessuna
oscillazione, EEG 0. Candidata per la baseline 5, da confermare su semi nuovi.

### 33. bRain fase B, conferma dei moduli ([`2026-12-08-conferma-moduli`](2026-12-08-conferma-moduli/README.md))

**Perché**: confermare i moduli 50/50 a 32³ su semi nuovi prima di farne la baseline 5, e
provare a 32³ i moduli 25, i migliori a 16³.

**Risultati**: a 32³ sui semi 2–3 moduli 50 **0,895** (0,900 e 0,891), moduli 25 0,857,
lunga pura 0,814. Su 4 semi i moduli 50 fanno **0,894** (0,890–0,900; S2 0,86, L 0,93,
MC300 64) e battono la lunga pura a ogni seme di +0,074–0,083. A 32³ un quarto di neuroni
veloci non basta: i moduli 25 perdono memoria breve e su un seme hanno un'oscillazione
collettiva (periodo ~120 cicli, 53% della potenza). Nessuna deriva, EEG 0. Baseline 5:
moduli 50/50.

### 34. bRain fase B, moduli isolati e lettura per modulo ([`2026-12-08-moduli-isolati`](2026-12-08-moduli-isolati/README.md))

**Perché**: capire da dove viene il guadagno della baseline 5: dalle sinapsi fra i due moduli
o dal lettore che li legge entrambi? E che cosa porta ciascun modulo?

**Risultati**: a 32³, semi 0–1, i moduli isolati (64.512 sinapsi fra veloce e lenta azzerate)
fanno 0,883 contro 0,893 degli intatti. Lo stesso numero di sinapsi tagliate a caso dentro i
moduli fa 0,878: il confine non vale più delle altre sinapsi. Letto da solo, il modulo veloce
ha S2 0,91 e L 0,77, quello lento S2 0,75 e L 0,95; insieme 0,893. Isolato, il modulo veloce
perde il ritmo (0,71 → 0,45) e quello lento un po' di memoria breve (0,75 → 0,66), ma nel
lettore unico i due effetti si compensano. Nessuna oscillazione, EEG 0.

### 35. bRain fase B, moduli più piccoli e numerosi ([`2026-12-09-moduli-piccoli`](2026-12-09-moduli-piccoli/README.md))

**Perché**: a parità di quota di neuroni veloci e di geni, contano il numero e la forma dei
moduli? Più moduli vuol dire più contatto fra veloce e lenta.

**Risultati**: a 32³, semi 0–1: 2 lastre 0,893, 4 lastre 0,889, scacchiera di 8 cubi 16³
0,883, scacchiera di 64 cubi 8³ 0,883. Il contatto sale dal 4% al 22% delle coppie di vicini
e il punteggio scende appena: la memoria breve è la stessa (S2 0,86), quella lunga cala di
0,02. Differenze vicine al rumore fra semi. Con la prova 34: la disposizione dei moduli è una
manopola poco utile; il guadagno viene dalle due popolazioni lette insieme.

### 36. Il ritmo è un orologio ([`2026-12-09-ritmo-orologio`](2026-12-09-ritmo-orologio/README.md))

**Perché**: nel visualizzatore la baseline 5 senza compito si congela, eppure aveva un ritmo
nel silenzio di 0,98. Come fa una rete ferma a tenere un ritmo?

**Risultati**: non lo tiene. Nel silenzio la fase è funzione del tempo trascorso dall'ultimo
battito, e il lettore, che normalizza ogni neurone, la ricava da variazioni di 10⁻⁵ mentre la
rete si ferma: un orologio, non un ritmo. Segue anche periodi finti (83 cicli: 1,00) e crolla
con un rumore di lettura di 0,001. Nuovo punteggio `score_rhythm_v2` (rumore 0,003 − periodo
finto), calibrato su sintetici: oscillatori 0,88–0,91, orologi e rumore 0. Rivalutazione a 32³
su MLX, 4 semi: tutte le baseline 3–5 passano da 0,98–0,99 a 0,00–0,08. Le baseline 3 e 4
senza ingresso si muovono ancora, la 5 si congela del tutto. Batteria con la v2: baseline 5 da
0,894 a 0,730, lenta pura 0,652, baseline 4 0,623; l'ordine fra le reti non cambia. Sesto imbroglio, il primo su un compito.

### 37. GA sulle due popolazioni ([`2026-12-09-ga-popolazioni`](2026-12-09-ga-popolazioni/README.md))

**Perché**: i due insiemi di geni della baseline 5 erano stati evoluti ciascuno per lavorare da
solo. Qui il GA li evolve insieme (14 geni, quota compresa), a 32³, con la batteria che usa il
ritmo v2.

**Risultati**: primo GA su Kaggle con JAX: 672 run a 32³ in 49 minuti su 2 T4 (sul Pi a 16³
circa 16 ore). La baseline 5 rifà 0,733 e 0,725, come la prova 36 su MLX. Il vincitore
(`cb5bc76a56`) fa **0,767 e 0,768** (+0,034), tutto in memoria breve: S v2 0,92, MC300 74, C2
186; L resta 0,61 perché il ritmo v2 vale 0 in tutte le reti buone (tetto 2/3). Direzione
comune delle prime quattro: popolazione lenta con guadagno più basso (4,8–5,7 invece di 6,4),
quota intorno a 0,5; il vincitore ha anche una veloce più uniforme (α 0,67–0,98). La quinta e
la settima rete oscillano sul seme 1 e sono scartate. È la baseline 6, confermata l'11 dicembre sui
semi 2–5: 0,766 contro 0,734 della baseline 5, meglio su tutti e quattro i semi.

### 38. Il rumore intrinseco ([`2026-12-09-rumore`](2026-12-09-rumore/README.md))

**Perché**: la baseline 5 senza ingresso si congela; in letteratura un ingresso casuale di
fondo porta la rete nel regime riverberante della corteccia a riposo (m ≈ 0,98–0,995). Primo
passo M1 del modello completo: `neuron.noise_sigma` e la misura di m (stimatore MR).

**Risultati**: baseline 6 a 16³ sul Pi, σ_n da 0 a 1, rumore acceso anche nei compiti. Senza
rumore 0,766 (come a 32³). **Il rumore distrugge le capacità anche al livello più basso**: σ
0,01 → 0,431, σ 0,1 → 0,192; la memoria lunga crolla per prima (L 0,59 → 0,27 → 0,03). Il
guadagno ×0,85 o ×1,15 non cambia niente. A riposo senza rumore la rete è un punto fisso (la m
≈ 1 misurata lì è la deriva lenta verso il punto fisso, non criticità); con il rumore m ≈ 0,32 a
ogni σ: la rete è fortemente contrattiva, l'attività media non si muove (CV ≤ 0,5%), nessun
EEG. Il rumore resta spento nelle baseline; serve un meccanismo interno che porti m vicino a 1.

### 39. Una aggiunta alla volta ([`2026-12-10-varianti`](2026-12-10-varianti/README.md))

**Perché**: primo sguardo alle aggiunte M3–M5 e M8 sulla baseline 6, con i valori della
letteratura presi così come sono, prima di un GA sui geni nuovi.

**Risultati**: nessuna batte la baseline 6 (0,766) in modo netto. Le due **STP** distruggono la
batteria (0,185 e 0,147): con attività ~0,27 a ogni ciclo le sinapsi vanno subito a regime, e
l'efficacia diventa 0,14 (depressione) o 1,5 (facilitazione), cioè il guadagno cambia di quei
fattori. La **facilitazione** dà la prima attività spontanea senza rumore (Δ 0,10 per ciclo, m 0,
nessuna riga spettrale): un regime asincrono irregolare, ma caotico. La **normalizzazione** porta L
a 0,62 (memoria di lavoro 0,99) e abbassa MC300 a 52 (0,752). **NMDA** porta MC300 a 69,6 ma la
memoria di lavoro a 0,72 (0,709). Le **lontane per neurone** fanno +0,005–0,009 su entrambi i semi.
Prossimo: STP con il guadagno compensato.

### 40. Imparare da un premio ([`2026-12-10-premio`](2026-12-10-premio/README.md))

**Perché**: convalida di M6. La rete finora non impara da un risultato; la regola a tre fattori
con un neuromodulatore globale (premio meno l'atteso) è il modo biologico di farlo.

**Risultati**: compito nuovo, un'associazione A→X, B→Y con due gruppi d'uscita nella rete e il solo
premio (il README spiega ogni scelta: soglia mobile, premio atteso per stimolo, esplorazione, sonde).
Aggiunta al modello la traccia `"noise"` (perturbazione dei nodi, Fiete e Seung 2006). **Nessuna
condizione impara** in 400 prove (sonde entro ±0,002, accuratezza al caso). La diagnosi trova tre
ostacoli: la soluzione ideale, messa a mano nei pesi, sposta la risposta di solo 0,006; Hebb con
l'oblio la cancella in 500–2.000 cicli; i passi casuali portano i pesi a 0 (zero assorbente con
`preserve_sign`, |w| 0,48 → 0,22). Servono scelte di modello (strato d'uscita plastico fuori dal
cubo, tre fattori al posto di Hebb sulle sinapsi modulate).
### 41. STP compensata ([`2026-12-10-stp-compensata`](2026-12-10-stp-compensata/README.md))

**Perché**: verificare la spiegazione della prova 39. La STP con i valori della letteratura cambia
il guadagno effettivo (×0,14 o ×1,5); qui il guadagno **solo ricorrente** viene moltiplicato per k
≈ 1/efficacia (ingresso dei compiti invariato), con tre valori di k per tipo.

**Risultati**: la **facilitazione** compensata torna a 0,62–0,66 (contro 0,147), con **MC300 74,5**
(record) ma memoria di lavoro 0,92 → 0,20–0,42, e a riposo si congela di nuovo. Con k 0,80 compare
un'**oscillazione propria senza rumore**: quasi periodica, periodo 6–10 cicli, EEG 0,19. È la prima
senza talamo, ma la rete ignora l'ingresso (0,30). Fra k 0,66 e 0,80 c'è una biforcazione. La
**depressione** resta a 0,18–0,19 per ogni k: con u·y·τ_d ≈ 7 la sinapsi trasmette i cambiamenti e
non i livelli, e k non lo corregge.

### 42. Combinazioni ([`2026-12-10-combinazioni`](2026-12-10-combinazioni/README.md))

**Perché**: nella prova 39 la normalizzazione alza la memoria lunga e NMDA la memoria breve;
insieme (e con le lontane λ 2) potrebbero sommare i vantaggi.

**Risultati**: non si sommano. Normalizzazione + NMDA fa crollare la memoria di lavoro (0,08) e il
totale (0,497); con NMDA ρ 0,1 il totale è 0,695. NMDA ρ 0,1 da sola fa 0,744 (meglio di ρ 0,2, 0,709).
Le lontane λ 2 sono neutre in ogni combinazione (lontane + NMDA: MC300 70,3). Nessuna batte la
baseline 6; la migliore resta lontane λ 2 da sola (0,773). Prossimo: un GA sui geni nuovi.

### 43. Biforcazione ([`2026-12-10-biforcazione`](2026-12-10-biforcazione/README.md))

**Perché**: nella prova 41 la STP che facilita passa dalla rete ferma (k 0,66) all'oscillazione
propria (k 0,80); qui si cerca il passaggio a passi fini e un eventuale ritmo debole con la memoria intatta.

**Risultati**: la biforcazione cade fra k 0,69 e 0,75 (a 0,72 dipende dal seme). Appena sotto,
**MC300 81,7** (record, bordo del caos). La memoria di lavoro però scende già prima (0,14) ed è zero
dopo, e il totale cala in modo monotono (0,58 → 0,34). Non c'è una finestra con un ritmo debole e
la memoria intatta. A k 0,72 c'è bistabilità: a riposo la rete è ferma, ma l'ingresso accende un
ciclo con periodo 5. Conferma sui semi 2–5: baseline 6 0,766, k 0,69 MC300
76,9 (contro 62,3) e totale 0,586.
### 44. Uscita plastica ([`2026-12-10-uscita`](2026-12-10-uscita/README.md))

**Perché**: nella prova 40 la regola a tre fattori dentro il cubo non impara. Qui l'apprendimento
da premio passa a due unità d'uscita fuori dal cubo (`autcell/output_layer.py`, model.md §4.8),
con la perturbazione dei nodi: rumore noto sulle uscite, traccia ξ ⊗ x, passo η·M·e/(σ²·s).

**Risultati**: la baseline 6 impara A → X, B → Y in 60–100 prove su 4 semi su 4 (sonde al 100%;
controllo η 0 al caso). Hebb nel cubo non serve; il premio ritardato di 20 cicli non costa nulla;
con la decisione 30 o 100 cicli dopo lo stimolo impara in ~230 e ~540 prove (il cubo conserva lo
stimolo). L'inversione alla prova 500 riesce su 3 semi su 4: se la rete sbaglia sempre, M va a 0
e la regola si ferma. Prossimo: esplorazione che cresce con gli errori o un limite al margine.
### 45. Rigidità ([`2026-12-10-rigidita`](2026-12-10-rigidita/README.md))

**Perché**: nella prova 44, dopo un'inversione della regola, un seme su quattro resta bloccato.
Due rimedi nuovi in `RewardOutput` (model.md §4.8): esplorazione che cresce con il premio medio
negativo ("frustrazione") e decadimento dei pesi a ogni premio.

**Risultati**: con due inversioni su 6 semi, la frustrazione (κ 4, 10) non cambia nulla (11
inversioni riprese su 12, come il riferimento): il passo va come 1/σ. Il decadimento λ 0,01 le
riprende tutte (12 su 12), quelle difficili di colpo dopo 200–300 prove. Il blocco nasce nella fase
cieca dopo l'inversione (M ≈ −2 ma passi casuali). Il decadimento costa con la decisione 100 cicli
dopo lo stimolo (κ 4 + λ 0,003: 0,70 contro 0,98).

**45b**: una media del premio più rapida (τ 5) peggiora (7 inversioni su 12): la fase cieca è una
ricerca casuale che di solito funziona. Il decadimento da solo con la decisione 100 cicli dopo: λ
0,003 0,87, λ 0,01 0,71. Scelta: λ 0,01 con τ_R 20 per i compiti che cambiano, λ piccolo per la
memoria lunga.
### 46. Decadimento legato alla sicurezza ([`2026-12-10-sicurezza`](2026-12-10-sicurezza/README.md))

**Perché**: nella prova 45 il decadimento dei pesi sblocca le inversioni ma costa sulla memoria
lunga. Qui i pesi decadono solo quando il premio è prevedibile (|R̄| ≥ 0,9), con il nuovo
argomento `gate` di `RewardOutput.reward`.

**Risultati**: λ 0,03 con il cancello riprende 12 inversioni su 12, quasi tutte in 50–75 prove (il
migliore finora). Sulla decisione 100 cicli dopo l'accuratezza sale a 0,92–0,95 e poi crolla
(0,62–0,66) appena il cancello si apre: il decadimento è più rapido dell'apprendimento di quel
compito. Prossimo: pesi a due scale di tempo.

### 47. Pesi a due scale di tempo ([`2026-12-10-due-scale`](2026-12-10-due-scale/README.md))

**Perché**: nella prova 46 il decadimento sblocca le inversioni ma cancella i pesi grandi della
memoria lunga. Qui i pesi d'uscita sono W (rapido) + W_lento (lento), con i nuovi argomenti
`rate_lento`, `gate_lento` e `consolida` di `RewardOutput`, più un controllo con un solo W.

**Risultati**: vince il controllo, **λ 0,03 solo quando R̄ ≤ −0,9** (la rete sbaglia sempre): 12
inversioni su 12 e 0,98 sulla decisione 100 cicli dopo, con il cancello aperto nell'1% delle prove.
Le due scale peggiorano (10–11 su 12, memoria lunga 0,68–0,88): la parte lenta porta il margine
vecchio. Il consolidamento è identico al controllo per costruzione.

### 48. Ripresa più rapida ([`2026-12-11-ripresa`](2026-12-11-ripresa/README.md))

**Perché**: la regola della prova 47 nel caso bloccato impiega 237 prove a riprendere, e con due
sole inversioni a 300 prove di distanza non è messa alla prova. Qui soglia −0,8 e λ 0,1, e quattro
inversioni, una ogni 150 prove, con il controllo senza decadimento.

**Risultati**: **λ 0,1 se R̄ ≤ −0,8** riprende il caso bloccato in 166 prove (contro 237), è
identica negli altri 11 e non costa nulla sulla memoria lunga (0,98, cancello mai aperto). Con
quattro inversioni la regola quasi non conta: 20 riprese su 24 contro 19 senza decadimento. Il
limite è la media del premio, che impiega 90–115 prove ad accorgersi dell'inversione.

### 49. GA sui geni nuovi ([`2026-12-11-ga-geni-nuovi`](2026-12-11-ga-geni-nuovi/README.md))

**Perché**: le aggiunte M2–M5 erano state provate una alla volta (prove 39–43); un GA a 32³ su
Kaggle cerca le intensità intermedie e le combinazioni. Nello stesso notebook la conferma della
prova 37.

**Risultati**: la baseline 6 è confermata sui semi 2–5 (0,766, contro 0,734 della baseline 5).
Il GA tiene solo **normalizzazione + k 1,03**: sui semi nuovi **0,778 contro 0,766**, con il seme
peggiore 0,773 contro 0,734. È robustezza (pari sugli altri tre semi), al costo di ~9 di MC300.
La STP è dannosa ovunque, lontane per neurone e NMDA neutre. La popolazione collassa su una rete:
serve deduplicare sul fenotipo.

### 50. Sequenze dal premio ([`2026-12-11-sequenze`](2026-12-11-sequenze/README.md))

**Perché**: il primo compito di capacità per lo strato d'uscita: una risposta che dipende da due
stimoli in fila, con un lettore ideale lineare per sapere se l'informazione c'è nel cubo.

**Risultati**: la regola del secondo stimolo si impara in 60–103 prove; quella del primo in un
seme su 6, poi persa; lo XOR mai, anche senza decadimento o con pausa 60. Il lettore ideale separa
tutte e tre le regole, ma lungo la direzione semplice (differenza delle medie) il primo stimolo
vale d′ 6–8 contro 28–66 del secondo, lo XOR ~0. La regola d'uscita trova solo la direzione
dominante: il collo di bottiglia è l'uscita, non il serbatoio.

### 51. Mappa di k con la normalizzazione ([`2026-12-11-mappa-k`](2026-12-11-mappa-k/README.md))

**Perché**: il vincitore della prova 49 (normalizzazione + k 1,03) è più robusto della baseline 6
ma perde ~9 di MC300. Si misura la curva di k con la normalizzazione su 8 semi nuovi.

**Risultati**: con la normalizzazione il punteggio è piatto da k 1,03 a 1,12 (0,772–0,774, contro
0,764 della baseline 6) e la MC300 sale da 60 a 69 (baseline 6: 70,6). Le reti normalizzate sono
più robuste (dev. std 0,007–0,012 contro 0,014) e migliori in accumulo e memoria di lavoro. k 1,03
senza normalizzazione peggiora (0,755). Senza normalizzazione alcuni semi hanno un'oscillazione
spontanea a ~17–18 cicli e fanno peggio; la normalizzazione la spegne. È la **baseline 7**:
normalizzazione con k 1,12.

### 52. Direzioni deboli ([`2026-12-11-direzioni-deboli`](2026-12-11-direzioni-deboli/README.md))

**Perché**: nella prova 50 l'uscita trovava solo la direzione dominante. Si provano tre rimedi
(`normalizza`, ingresso diviso per la deviazione standard mobile di ogni neurone; decisione dopo
lo stimolo; R̄ comune) su un banco: stati del cubo registrati una volta e uscita rigiocata sopra.

**Risultati**: il banco ridà la prova 50 sulla baseline 6 e coincide blocco per blocco con
l'anello chiuso. Sulla baseline 7 la regola del primo stimolo si impara già senza rimedi (6 su 6,
mediana 319 prove) e con `normalizza` in 115–177 prove; sulla baseline 6 `normalizza` porta da 0 a
4 su 6. Lo XOR mai: al massimo 3 sequenze su 4, il limite di una lettura lineare.

### 53. Espansione ([`2026-12-12-espansione`](2026-12-12-espansione/README.md))

**Perché**: lo XOR di due stimoli non ha una direzione propria negli stati del cubo e l'uscita
lineare si ferma su 3 sequenze su 4 (prova 52). Si mette fra cubo e uscita uno strato di
espansione fisso (`Espansione`: unità che sommano 32 neuroni a caso con segni casuali, rettificate
sopra una soglia omeostatica che le tiene accese una frazione f del tempo), sul banco della prova 52.

**Risultati**: lo XOR si impara, 6 su 6 stabili con 1.000 unità e f 20–30% (mediana 243–286
prove), tutte e quattro le sequenze giuste. Il d′ dello XOR sale da 0,2–0,7 a 5,3; il numero di
unità quasi non conta. R̄ comune no (0 su 6). Le regole del primo e del secondo stimolo restano
imparate, ma in circa il doppio delle prove.

### 54. Sequenze a 32³ ([`2026-12-12-sequenze-32`](2026-12-12-sequenze-32/README.md))

**Perché**: le prove 50–53 sono a 16³; si controlla se con 8 volte più neuroni la traccia del
primo stimolo è più forte e lo XOR diventa leggibile senza espansione. Il cubo gira in batch su
Kaggle, gli strati d'uscita imparano in parallelo ad anello chiuso.

**Risultati**: tutto come a 16³: secondo stimolo 12 su 12 (50 prove), primo 11 su 12 con
`normalizza` (143 prove), XOR mai; i d′ non crescono con la scala.

### 56. Cambio di regola e lettura pesata ([`2026-12-13-cambio-regola`](2026-12-13-cambio-regola/README.md))

**Perché**: l'espansione impara lo XOR ma rallenta le regole facili (prova 53). Sul banco della
prova 52 si prova il cambio di regola ogni 500 prove con tre letture, un'espansione più piccola, e
una lettura che affianca cubo ed espansione con un peso c sulla parte del cubo.

**Risultati**: l'espansione resta flessibile e 500 unità bastano. Con c = 1 la lettura combinata
non impara lo XOR (il cubo porta l'80% della potenza dell'ingresso); con c = 0,5 primo stimolo in
125 prove e XOR in 240, con c = 0,25 in 159 e 158: meglio di cubo ed espansione da soli.

### 57. Cambio di regola con la lettura pesata ([`2026-12-13-cambio-pesato`](2026-12-13-cambio-pesato/README.md))

**Perché**: la lettura cubo ×c + espansione è la migliore con la regola fissa (prova 56); serve
sapere se resta flessibile quando la regola cambia ogni 500 prove.

**Risultati**: con c = 0,5 lo XOR dopo un cambio non si impara più (1 e 0 casi su 6); con
c = 0,25 sì, quasi come con l'espansione da sola (terza regola 6 su 6 in 375 prove, seconda 3 su
6). Lettura di riferimento: cubo ×0,25 + espansione.

### 58. Peso del cubo piccolo o adattivo ([`2026-12-13-peso-adattivo`](2026-12-13-peso-adattivo/README.md))

**Perché**: con c fisso bisogna scegliere fra regole lineari rapide (c = 0,5) e flessibilità verso
lo XOR (c = 0,25). Un c comandato dal cancello del decadimento (0,5 di norma, giù fino a 0,1
quando una sequenza sbaglia di seguito) potrebbe dare tutte e due.

**Risultati**: con il peso adattivo le regole lineari vanno come con c = 0,5 e lo XOR dopo un
cambio arriva al 90% in 12 casi su 12 (~305 prove). Quando c risale lo XOR ricade in 3 casi su 6
(ordine primo → XOR). c = 0,1 fisso è flessibile ma lento. Lettura di riferimento: c adattivo.

### 59. Peso del cubo adattivo con risalita lenta ([`2026-12-14-risalita-lenta`](2026-12-14-risalita-lenta/README.md))

**Perché**: nella prova 58 lo XOR ricade in 3 casi su 6 quando c risale a 0,5. Qui c scende subito
ma risale con costante di tempo 200 o 500 prove.

**Risultati**: con τ 200 tutti i segmenti toccano il 90% e 35 su 36 restano stabili (58: 32). Il
caso ancora instabile perde lo XOR con c già basso. Il primo stimolo dopo il secondo rallenta un
poco (244 prove invece di 164). τ 500 non aggiunge nulla.

### 60. Espansione che si scolpisce ([`2026-12-14-scultura`](2026-12-14-scultura/README.md))

**Perché**: l'espansione è un neurone con rami fissi. Con la plasticità strutturale (ogni 50 prove
il 3% delle unità meno utili ricablato a caso) potrebbe imparare con meno unità o riadattarsi
meglio.

**Risultati**: lo XOR a regola fissa non accelera ma resta più stabile (N 250: 6 su 6 stabili
invece di 5). Dopo un cambio di regola lo XOR arriva e resta in 5 casi su 6 invece di 3 (N 500).
La scultura serve a riadattarsi.

### 61. Lettura di riferimento con espansione scolpita ([`2026-12-15-combinata`](2026-12-15-combinata/README.md))

**Perché**: unire i due risultati migliori sui cambi di regola, la lettura della prova 59 e la
scultura della prova 60.

**Risultati**: nessun guadagno (segmenti al 90% 54 → 53 su 54, stabili 51 → 50). La scultura sposta
i singoli casi nei due sensi; la flessibilità la dà già il peso c adattivo. La lettura di
riferimento resta quella della 59, con l'espansione fissa.

### 62. Scala di difficoltà con tre stimoli ([`2026-12-15-difficolta`](2026-12-15-difficolta/README.md))

**Perché**: capire se il limite è il cubo o il lettore, con otto compiti su sequenze di tre
stimoli, un decodificatore lineare ideale e la lettura a premio della prova 59.

**Risultati**: il decodificatore legge dal solo cubo tutti i compiti al 100% (parità 93%). La
lettura a premio impara quelli in cui la risposta sta in un segnale forte e fallisce maggioranza,
XOR 1-2 e parità. Il collo di bottiglia è la regola d'uscita, non il cubo.

### 63. Lettura con errore locale ([`2026-12-30-regola-locale`](2026-12-30-regola-locale/README.md))

**Perché**: chiudere il divario della prova 62 con una regola d'uscita che usa un errore locale. In
un compito a due scelte l'insegnante si ricava dal premio e dalla scelta; ogni uscita si corregge
con la regola delta (la forma a frequenze della regola a due compartimenti).

**Risultati**: casi stabili 47 su 48 contro 26 della lettura a premio. Maggioranza, XOR 1-3 e
XOR 1-2 a 6 su 6, parità 0,94 invece di 0,53; i compiti già riusciti 2–5 volte più in fretta. Senza
espansione gli XOR non si imparano online. Con le etichette mescolate resta al caso. Nuova lettura
di riferimento.

### 64. Rall semplificato ([`2026-12-31-rall`](2026-12-31-rall/README.md))

**Perché**: il passo 1 della proposta con le idee di Francesco. Ogni sinapsi riceve a caso una
generazione del ramo e pesa `base^(−g)`, normalizzato a media 1 (nuova opzione
`synapse.rall_base`, `docs/model.md` §3.8).

**Risultati**: U rovesciata con l'ottimo a 1,1–1,3. Lettura solo cubo 26 casi stabili su 48 contro
18, parità online 0,96 contro 0,94, decodificatore con poche prove più rapido; un'altra estrazione
dei rami lo conferma. Batteria alla pari (0,776–0,780 contro 0,775). Base 2 allunga MC300 (91 contro
62) e rompe la memoria di lavoro (0,44).

### 65. Consolidamento dei pesi d'uscita ([`2027-01-01-consolidamento`](2027-01-01-consolidamento/README.md))

**Perché**: il passo 2 della proposta con le idee di Francesco: un ramo saturo con errore basso non
dimentica più. Plasticità di ogni peso d'uscita η·(1 − c), c cresce sui pesi saturi o utili quando
la lettura va bene; confronto con la proiezione ortogonale (OWM).

**Risultati**: la regola delta dimentica del tutto un dominio imparato prima (1,00 → 0,01). Il
consolidamento per peso protegge solo bloccando (al meglio 0,21 con il secondo dominio imparato, o
0,65 senza). La proiezione tiene entrambi i domini (1,00 / 1,00); nei cambi di regola la
protezione forte rallenta il cambio, con α 1 no.

## La baseline 2 (5 dicembre 2026)

Lo stato del modello dopo gli esperimenti 6–19, fissato dal tag `baseline-2026-12-05`,
prima di aggiungere i ritardi di conduzione.

**Il modello**: quello della baseline 1 più la membrana con memoria
(`neuron.membrane_alpha`, e `membrane_alpha_min` per un α diverso per ogni neurone) e il
backend Numba. Ingresso del compito e talamo esistono solo negli script degli esperimenti e
nel visualizzatore (`autcell view`), non nel modello.

**La configurazione di riferimento**: [`configs/ga7-migliore.toml`](../../configs/ga7-migliore.toml),
guadagno 3,88, inibizione 0,62, α 1 (vicina alla rete di riferimento g 4 inh 0,65 α 1).
Con ingresso del compito sul 20% dei neuroni (medie su 3–4 semi):

| lato | talamo | prestazione | MC | QC | XC | NARMA-10 | λ sotto carico | EEG v4 | copia del talamo |
|---|---|---|---|---|---|---|---|---|---|
| 16³ | sul 50% (k 0,05, τ 20) | 0,85 | 27,3 | 9,8 | 9,9 | 0,25 | ≈ 0 | 0,65 | 0,60 |
| 32³ | nessuno | 0,89 | 34,8 | 10,6 | 10,6 | 0,22 | +0,01 | 0 | — |
| 32³ | sul 50% | 0,86 | 32,8 | 10,2 | 10,2 | 0,26 | +0,02 | 0,99 | 0,88 |
| 48³ | nessuno | 0,88 | 35,8 | 10,5 | 10,5 | 0,24 | +0,08 | 0 | — |
| 48³ | sul 50% | 0,85 | 33,7 | 10,0 | 10,0 | 0,27 | +0,08 | 0,99 | 0,95 |

**Cosa sa fare**: calcolare al bordo del caos. Memoria lineare (MC fino a ~35 a 48³) e
compiti non lineari, con una ricetta robusta sui semi e sulle dimensioni. Con la membrana
(α ≈ 0,3, guadagno alto) può anche avere un fondo 1/f a riposo, ma fragile e con poca
memoria (esp. 7–13).

**Cosa non sa fare**: generare da sola un'attività globale da EEG mentre calcola. Senza
ingresso comune le fluttuazioni dei neuroni si annullano nella media (attività quasi
piatta, tanto più quanto la rete è grande); con un talamo esterno l'EEG è buono ma è
l'ingresso copiato. Causa probabile: manca un meccanismo interno di **sincronia** (ritardi
di conduzione, anelli, moduli). Da qui i ritardi di conduzione della
[proposta bRain](../proposte/2017-bRain.md).

## La baseline 3 (6 dicembre 2026)

Lo stato del modello dopo gli esperimenti 20–22, fissato dal tag `baseline-2026-12-06`,
prima dei ritardi di conduzione di bRain (esperimento 23). Dettagli e tabella completa in
[`2026-12-06-baseline-3`](2026-12-06-baseline-3/README.md).

**Il modello**: quello della baseline 2 più i parametri della soglia
(`neuron.threshold_rate` η e `neuron.threshold_leak` λ, default identici all'originale) e
la batteria completa dei compiti (`autcell/analysis/long_tasks.py`: accumulo, memoria di
lavoro, ritmo, contesto). Tutte le reti con 1 livello di vicini, quindi ritardo 1 ovunque.

**Le configurazioni di riferimento**: [`configs/baseline3-alfa-eterogeneo.toml`](../../configs/baseline3-alfa-eterogeneo.toml)
(α 0,1–1, la migliore sulla batteria completa) e
[`configs/baseline3-prestazioni-a091.toml`](../../configs/baseline3-prestazioni-a091.toml)
(compiti brevi con memoria lunga). Batteria completa, run lunghi:

| rete | lato | semi | S brevi | MC | L lunghi | memoria 400–700 | ritmo P 60 | (S+L)/2 | EEG |
|---|---|---|---|---|---|---|---|---|---|
| prestazioni (α 1) | 16³ | 4 | 0,88 | 29,1 | 0,55 | 0,59 | 0,18 | 0,711 | 0 |
| prestazioni α 0,91 | 16³ | 4 | 0,86 | 27,9 | 0,65 | 0,86 | 0,19 | 0,757 | 0 |
| prestazioni η 0,5 | 16³ | 4 | 0,88 | 28,9 | 0,63 | 0,72 | 0,26 | 0,756 | 0 |
| α 0,1–1 | 16³ | 4 | 0,63 | 18,0 | 0,90 | 0,92 | 0,86 | 0,766 | 0,05 |
| **α 0,1–1** | **32³** | 2 | 0,68 | 21,6 | **0,94** | 0,90 | **0,99** | **0,810** | 0,07 |

**Cosa sa fare**: calcolare al bordo del caos e ricordare su tempi molto diversi: memoria
breve (MC fino a 29 a 16³, ~35 a 48³ dalla baseline 2), memoria di lavoro ~1 a 700 cicli,
accumulo, ritmo nel silenzio. La memoria lunga sta nella soglia adattiva, nella membrana
lenta e nei pesi di Hebb, ridondanti (prova 22). La rete eterogenea migliora con la
dimensione.

**Cosa non sa fare**: avere insieme il meglio dei compiti brevi e di quelli lunghi (nessuna
rete con S e L sopra 0,8), e produrre un segnale collettivo da EEG: ogni neurone ricorda per
conto suo e la media resta piatta. Da qui i ritardi di bRain.

## La baseline 4 (7 dicembre 2026)

Lo stato del modello dopo gli esperimenti 23–27 (i ritardi di bRain), fissato dal tag
`baseline-2026-12-07`. Nessuna run nuova: i numeri vengono dalla prova 27 e dalla sua
conferma ([`2026-12-07-ritardi-var`](2026-12-07-ritardi-var/README.md)).

**Il modello**: quello della baseline 3 più i ritardi di conduzione per livello (prova 23),
le connessioni lontane (`grid.long_range`, prova 26) e i ritardi eterogenei per sinapsi
(`grid.delay_jitter`, prova 27), tutti spenti per default. Backend a batch MLX e JAX
(senza `delay_jitter`).

**La configurazione di riferimento**: [`configs/baseline4-alfa-j2.toml`](../../configs/baseline4-alfa-j2.toml),
la α 0,1–1 della baseline 3 con `delay_jitter = 2` (ritardi di 1–3 cicli, uno per sinapsi).
Verificata campo per campo contro la configurazione usata negli esperimenti. Batteria completa:

| rete | lato | semi | S brevi | MC | L lunghi | memoria 400–700 | ritmo P 60 | (S+L)/2 | EEG |
|---|---|---|---|---|---|---|---|---|---|
| α 0,1–1 (baseline 3) | 16³ | 6 | 0,63 | 17,6 | 0,88 | 0,93 | 0,83 | 0,75 | ≤ 0,3 |
| **α 0,1–1 J 2** | 16³ | 6 | 0,81 | 28,2 | 0,88 | 0,87 | 0,87 | **0,84** | ≤ 0,3 |
| α 0,1–1 (baseline 3) | 32³ | 2 | 0,68 | 21,6 | 0,91 | 0,91 | 0,99 | 0,79 | ≤ 0,1 |
| **α 0,1–1 J 2** | **32³** | 2 | 0,81 | 32,7 | 0,90 | 0,89 | **0,99** | **0,86** | ≤ 0,1 |

(16³: semi 0–2 della prova 27, M0 dalla prova 26, più i semi 3–5 della conferma; 32³: la
conferma. La α 0,1–1 a 32³ della baseline 3, 0,810, era su una versione precedente.)

**Cosa sa fare in più**: memoria breve e memoria lunga insieme (S 0,81 e L 0,88–0,90): il
conflitto breve/lungo, che nessun GA sui 4 geni spostava, cede a un ingrediente
strutturale. Migliorano anche QC, XC e NARMA.

**Cosa non sa ancora fare**: ricordare l'ordine di una sequenza nelle posizioni centrali
(~0,4, prove 25–27), produrre un segnale collettivo da EEG. Le connessioni lontane alzano
la memoria breve ma rendono la rete fragile (M 4 J 2 crolla su un seme su sei).

## La baseline 5 (8 dicembre 2026)

Lo stato del modello dopo gli esperimenti 28–33 (GA con i ritardi, due popolazioni), fissato
dal tag `baseline-2026-12-08`. Nessuna run nuova: i numeri vengono dalle prove 30, 32 e 33
([`2026-12-08-conferma-moduli`](2026-12-08-conferma-moduli/README.md)). Da qui i punteggi
sono quelli della batteria v2 (S v2 + L, prova 29; sigle nel
[glossario](../model.md#73-punteggi-glossario-delle-tabelle)).

**Il modello**: quello della baseline 4 più guadagno ed η della soglia per neurone
(`Simulation.gain_map` e `th_rate_map`, prova 31; `None` per default, backend NumPy e
Numba).

**La rete di riferimento: moduli 50/50 a 32³.** Due popolazioni in due lastre del cubo, lungo
x:
- la **lenta** (16 piani) è la rete "lunga" del GA della prova 29 (`52d21b97b9`: guadagno
  6,43, inibizione 0,50, α 0,039–0,49, η 0,58, ritardi J 4, 5 connessioni lontane);
- la **veloce** (gli altri 16 piani) prende i geni della rete "breve" (`feb3ad04b4`:
  guadagno 3,88, inibizione 0,58, α 0,36–1, η 0,64, 2 connessioni lontane).

**Come si costruisce**: la configurazione toml non sa ancora esprimere due popolazioni.
[`configs/baseline5-moduli-lenta.toml`](../../configs/baseline5-moduli-lenta.toml) descrive la
sola popolazione lenta, verificata campo per campo contro i run (da sola è la "lenta pura").
La popolazione veloce si aggiunge con la classe `Mista` di
[`2026-12-08-due-popolazioni/popolazioni.py`](2026-12-08-due-popolazioni/popolazioni.py)
(`SPEC = ("moduli", 0.5)`): la costruzione è descritta nel README della
[prova 31](2026-12-08-due-popolazioni/README.md). Una sezione `[popolazioni]` nella
configurazione è rimandata.

| rete | lato | semi | (S v2 + L)/2 | seme peggiore | S v2 | L | MC300 | C2 | EEG |
|---|---|---|---|---|---|---|---|---|---|
| baseline 4 (α 0,1–1 J 2) | 16³ | 6 | 0,748 | 0,709 | 0,62 | 0,88 | 37,2 | 100 | ≤ 0,25 |
| lenta pura (lunga del GA) | 16³ | 6 | 0,799 | 0,742 | 0,66 | 0,94 | 51,2 | 86 | ≤ 0,57 |
| moduli 50/50 | 16³ | 6 | 0,856 | 0,821 | 0,85 | 0,86 | 57,9 | 157 | 0 |
| baseline 4 (α 0,1–1 J 2) | 32³ | 2 | 0,789 | 0,775 | 0,67 | 0,90 | 49,3 | 95 | ≤ 0,02 |
| lenta pura (lunga del GA) | 32³ | 4 | 0,816 | 0,812 | 0,69 | 0,95 | 55,0 | 87 | 0 |
| **moduli 50/50** | **32³** | 4 | **0,894** | **0,890** | 0,86 | 0,93 | 64,0 | 154 | 0 |

(16³: prova 31, reti pure dalle prove 29–30; 32³: prove 30, 32 e 33. L'EEG 0,57 della lenta
pura a 16³ è un'oscillazione su un seme, non un fondo 1/f.)

**Cosa sa fare in più**: memoria breve e lunga alte insieme (S v2 0,86 e L 0,93), che nessuna
rete del GA otteneva: ogni popolazione fa la sua parte e un unico lettore lineare le usa
entrambe. Moduli separati rendono più dell'impasto, e il vantaggio cresce con la scala. La
popolazione veloce smorza le oscillazioni collettive della lenta.

**Cosa non sa ancora fare**: produrre un segnale collettivo da EEG (0 in tutti i run).
Le due popolazioni sono state ottimizzate ciascuna da sola, non per stare insieme. Con un
quarto di neuroni veloci a 32³ l'oscillazione collettiva torna su un seme. Non sappiamo
ancora quanto conti il dialogo fra i moduli (prova 34, in corso).

## La baseline 7 (11 dicembre 2026)

Lo stato del modello dopo le prove 49 (GA sui geni nuovi) e 51 (mappa di k), scelta l'11 dicembre;
tag `baseline-2026-12-11`.

**Il modello**: lo stesso della baseline 6 più la **normalizzazione omeostatica delle afferenze**
(M4, [model.md §4.5](../model.md)), con il **guadagno ricorrente k = 1,12**. k moltiplica il
guadagno di ogni popolazione ma non la corrente d'ingresso dei compiti: la scala d'ingresso è
divisa per k.

**Come si costruisce**: [`configs/baseline7.toml`](../../configs/baseline7.toml), la rete completa
(due popolazioni). Rifà bit per bit la rete "norm., k 1,12" della prova 51 (che la costruiva
con una toppa dopo la costruzione): mappe, pesi e 600 cicli di attività identici,
[`controllo_baseline7.py`](2026-12-11-mappa-k/controllo_baseline7.py).

| rete | lato | semi | (S v2 + L)/2 | dev. std | seme peggiore | S v2 | L | MC300 | acc | mem. lavoro | attività |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline 6 | 32³ | 2–9 | 0,764 | 0,014 | 0,734 | 0,91 | 0,62 | 70,6 | 0,92 | 0,94 | 0,28 |
| **baseline 7** | **32³** | 2–9 | **0,772** | **0,012** | **0,742** | 0,91 | **0,64** | 69,2 | **0,95** | **0,96** | 0,33 |

(Prova 51, Kaggle, JAX, semi mai visti dal GA.)

**Cosa sa fare in più**: è più robusta (nessun seme crolla: la normalizzazione spegne
l'oscillazione spontanea a ~17–18 cicli che la baseline 6 ha in 3 semi su 8), accumula meglio e
tiene meglio la memoria di lavoro alle distanze lunghe (400–700 cicli: 0,94 contro 0,91), con la
stessa memoria breve.

**Cosa non sa ancora fare**: continuare un ritmo da sola, produrre un segnale da EEG, restare
attiva senza ingresso (a riposo è ancora più ferma della baseline 6). L'attività media è più alta
(0,33 contro 0,28): le prove sullo strato d'uscita (44–50) sono sulla baseline 6.

## La baseline 6 (9 dicembre 2026)

Lo stato del modello dopo gli esperimenti 34–37 (moduli, ritmo v2, GA sulle due popolazioni),
da fissare con il tag `baseline-2026-12-09` al merge della prova 37. È la prima baseline con la
batteria che usa il **ritmo v2** (prova 36): i numeri non sono confrontabili con lo 0,894 della
baseline 5 sulla v1.

**Il modello**: lo stesso della baseline 5. Cambiano i geni e il metro.

**La rete di riferimento**: il vincitore del GA della prova 37 (`cb5bc76a56`), moduli 50/50 a 32³:
- la **lenta** (16 piani): guadagno 4,77, inibizione 0,55, α 0,042–0,52, η 0,58, 5 connessioni
  lontane;
- la **veloce** (16 piani): guadagno 3,88, inibizione 0,58, α 0,67–0,98, η 0,64, 3 connessioni
  lontane;
- ritardi J 3 comuni.

**Come si costruisce**: come la baseline 5.
[`configs/baseline6-popolazioni-lenta.toml`](../../configs/baseline6-popolazioni-lenta.toml) è la
sola popolazione lenta, e la veloce si aggiunge con `Mista` (`SPEC = ("moduli", 0.5)`); i geni
completi sono in `2026-12-09-ga-popolazioni/ga10v2/generazioni.jsonl`. La sezione
`[popolazioni]` arriva con il passo M2 della
[proposta del 9 dicembre](../proposte/2026-12-09-modello-completo.md).

| rete | lato | semi | (S v2 + L)/2 | S v2 | L | MC300 | C2 | ritmo v2 | EEG |
|---|---|---|---|---|---|---|---|---|---|
| baseline 5 | 32³ | 0–1 | 0,729 | 0,86 | 0,60 | 64,0 | 156 | 0,00 | 0 |
| **baseline 6** | **32³** | 0–1 | **0,767** | **0,92** | 0,61 | 74,3 | 186 | 0,00 | 0 |

(Prova 37, Kaggle, JAX. Confermata l'11 dicembre sui semi 2–5, mai visti dal GA: 0,766, seme
peggiore 0,734, contro 0,734 della baseline 5; dettagli nel README della prova 37.)

**Cosa sa fare in più**: memoria breve più lunga e più ricca (MC300 74, C2 186) a parità di
memoria lunga.

**Cosa non sa ancora fare**: continuare un ritmo da sola (ritmo v2 0), produrre un segnale da EEG
(0), restare attiva senza ingresso. Sono i buchi che la proposta del 9 dicembre (rumore
intrinseco, plasticità a breve termine, tre fattori) vuole chiudere.

## Come si è evoluta la fitness

| versione | dove | cosa cambia | perché |
|---|---|---|---|
| v1 | giro 1 (`eegscore.py`) | somiglianza dello spettro a un EEG | primo tentativo |
| v2 | giro 2 (`eegscore2.py`) | calibrata su EEG sintetici; cancello sul caos (λ 0–0,2) | la v1 premiava rumore bianco e caos forte |
| v3 | giro 3 (`eegscore3.py`) | trend tolto, picco su tutta la banda, penalità sopra 0,3 cicli⁻¹, cancello più severo | la v2 premiava alternanze di periodo 2 con deriva |
| v4 | esperimento 8 (`eegscore4.py`) | β_basso sotto il picco come fattore moltiplicativo | la v3 premiava gobbe larghe con fondo piatto |
| ritmo v2 | esperimento 36 (`long_tasks.score_rhythm_v2`) | compito ritmo: rumore di lettura 0,003 e controllo con periodi finti | la v1 premiava un orologio del tempo trascorso, leggibile solo sotto 0,001 |
| (v5) | da fare | scarto più lungo, penalità per rampe e derive lente | la v4 premia le rampe e il transitorio a 32³ (esperimenti 10 e 13) |

## Lezioni di metodo

1. **Ogni fitness viene aggirata.** È successo quattro volte sulla fitness EEG (e una sul compito del ritmo, esp. 36) (spettro bianco con caos
   forte; alternanza di periodo 2 con deriva; gobba larga presa per 1/f; rampa lenta o
   transitorio presi per 1/f). Prima di annunciare
   un vincitore bisogna **guardare la sua traccia e il suo spettro**, a una risoluzione
   sufficiente alle basse frequenze.
2. **Calibrare la fitness su segnali sintetici noti** (EEG sintetico, rumore bianco,
   oscillazione pura, gobba AR(2), ginocchio: vedi
   [`sintetici.py`](2026-12-03-fitness-v4/sintetici.py)) prima di usarla.
3. **λ va misurato con il metodo corretto** (gemello che rinormalizza tutte le variabili
   continue e riallinea i contatori).
4. **Il punteggio ha un rumore di qualche centesimo**: dinamica caotica e
   arrotondamenti dei parametri cambiano il risultato.
5. **Il caos dipende dalla dimensione**: i parametri vanno tarati alla dimensione
   finale.
6. **Un solo seme non basta**: con gli stessi parametri lo stato iniziale cambia λ di
   due ordini di grandezza e decide se la rete vive. Una fitness valutata su un seme
   premia le reti fortunate.
7. **Con la membrana l'attività sale lentamente**: ~1.000 cicli a 16³, ma **~4.000 a
   32³** (mediana; a volte non si stabilizza in 10.000). Lo scarto va tarato sulla
   dimensione e verificato sulle tracce; le pause quiete non vanno scambiate per morte
   (criterio di congelamento su finestre lunghe).
8. **Ogni report indica versione del programma, backend, fitness e hardware**, e non si
   mescolano i backend NumPy e Numba nello stesso confronto.
9. **Fitness = minimo su più semi** premia la robustezza, ma finché tutti i minimi sono
   vicini a 0 la classifica è rumore: meglio media − deviazione standard.
11. **Anche i compiti si aggirano, non solo le fitness** (esp. 36). Un lettore che normalizza
    ogni neurone legge differenze minuscole: controllare ogni compito con un rumore di lettura
    e con un bersaglio finto (periodo, ritardo o simbolo che nell'ingresso non c'è).
10. **I run lunghi vanno resi riprendibili** (cache su disco, `--riprendi`) e lanciati con
    `caffeinate -is` sul Mac: il giro 5 si è interrotto per uno spegnimento.

## Strumenti

- `eegscore4.py` (in `2026-12-03-fitness-v4/`): fitness EEG v4 e cancello sul caos.
  **È quella da usare.**
- `ga5.py` (in `2026-12-03-ga-robusta/`): algoritmo genetico su più semi per individuo,
  backend Numba, 8 processi, cache per (individuo, seme) e ripresa con `--riprendi`;
  `analisi.py` misura transitorio e deriva nella finestra di misura.
- `ga4.py` (in `2026-12-03-evolutivo-membrana/`): algoritmo genetico con il gene α,
  transitorio di 1.500 cicli scartato e λ esteso al potenziale `V`; `ga3.py` è la
  versione precedente.
- `robust.py` (stessa cartella): rifà configurazioni date con semi diversi.
- `rigenera.py`, `rivaluta.py` (in `2026-12-03-fitness-v4/`): rigenerano le tracce di
  un giro (il modello è deterministico) e le rivalutano con un'altra fitness.
- `big.py` (in `2026-12-03-scala-32-48/`): valuta configurazioni date su più
  dimensioni, con segnali "a elettrodo".
- `bench.py`, `ref.py`, `valida.py` (in `2026-12-03-velocita/`): velocità, equivalenza
  bit per bit del backend NumPy, confronto statistico NumPy/Numba.

Gli script più vecchi si aspettano il repo in `~/dev/AutCell.NET` (variabile `REPO`):
adattala se il percorso è diverso.

## Prossimi passi

Il piano completo, deciso con Daniele il 5 dicembre, è in
[`proposte/2026-12-05-piano.md`](../proposte/2026-12-05-piano.md). In breve:

1. ~~Prova 22, la soglia come causa della memoria lunga~~: fatta. La memoria lunga ha due
   magazzini ridondanti (soglia e pesi di Hebb). η e λ sono geni nuovi da provare sulla
   batteria completa (prestazioni con η 0,5; rete del GA con λ 1/20).
2. ~~Baseline 3~~: fatta (tag `baseline-2026-12-06`, sezione "La baseline 3").
3. **bRain, i ritardi di conduzione**: prova 23 fatta (ritmi propri sì, EEG no); prova 24
   fatta (i ritardi aiutano a parità di vicini, ma l'intorno denso grande peggiora i
   compiti: resta 1 livello); prova 25 fatta (l'ordine solo agli estremi); prova 26 fatta
   (le connessioni lontane peggiorano l'ordine ma, con il ritardo, portano la MC a 49).
   Prova 27 fatta: ritardi eterogenei per sinapsi, la rete α 0,1–1 con J 2 arriva a 0,84–0,85
   sulla batteria; confermata su 6 semi e a 32³ (0,86, record; M 4 J 2 fragile). Prova 28
   fatta (MC con ritardi fino a 300, il punteggio S va rivisto). Prove 29–30 fatte: punteggio
   breve v2, GA con i geni dei ritardi, tre famiglie che battono la baseline 4 su semi nuovi
   (a 32³ 0,818). Prova 31 fatta (fase B, due popolazioni: ogni miscela batte le reti
   pure, moduli 50/50 0,856). Prova 32 fatta (moduli a 32³ 0,893, record). Prova 33 fatta
   (moduli 50/50 confermati su 4 semi, 0,894; baseline 5). Prove 34–35 fatte: il confine fra i
   moduli e la loro forma contano poco, il guadagno viene dalle due popolazioni lette insieme.
   Prova 36 fatta (il ritmo nel silenzio era un orologio; ritmo v2). Prova 37 fatta: GA sulle due
   popolazioni a 32³ su Kaggle, vincitore 0,767 contro 0,729 della baseline 5, tutto in memoria
   breve; è la baseline 6 (confermata sui semi 2–5: 0,766 contro 0,734). Fibre fra i moduli solo con compiti
   di coordinazione.
5. **Portare nel modello quello che si conosce**
   ([proposta del 9 dicembre](../proposte/2026-12-09-modello-completo.md)): M1 rumore intrinseco
   e misura m, M2 popolazioni nel nucleo, M3 plasticità a breve termine, M4 normalizzazione, M5
   connessioni lontane per neurone, M6 tre fattori; ognuna spenta per default, poi un GA sui
   geni nuovi. Prova 38 fatta (M1): il rumore additivo distrugge le capacità della baseline 6
   anche a σ 0,01 e la lascia contrattiva (m 0,32); resta spento. Prova 39 (M2–M8 sulla
   baseline 6) fatta: nessuna aggiunta batte la baseline 6 da sola; la STP che facilita dà
   attività spontanea ma caotica, la normalizzazione il massimo di L, NMDA il massimo di MC300.
   Prova 40 fatta (M6): la regola a tre fattori non fa imparare la baseline 6 da un premio; tre
   ostacoli misurati, decisioni di modello da prendere.
   Prova 41 (STP compensata) fatta: la facilitazione compensata dà MC300 74,5 ma costa memoria di
   lavoro (0,66); con un guadagno un po' più alto oscilla da sola (EEG 0,19) e ignora i compiti; la
   depressione resta dannosa.
   Prova 42 (combinazioni) fatta: normalizzazione e NMDA insieme si danneggiano (memoria di lavoro
   0,08); nessuna combinazione batte la baseline 6. Prossimo: GA sui geni nuovi.
   Prova 43 (biforcazione) fatta: appena sotto l'oscillazione propria MC300 81,7 (record), ma
   nessuna finestra con un ritmo debole e la memoria di lavoro intatta.
   Prova 44 (uscita plastica, M6b) fatta: uno strato d'uscita a tre fattori fuori dal cubo fa
   imparare alla baseline 6 un'associazione dal premio in 60–100 prove, anche con il premio
   ritardato e la decisione 100 cicli dopo; l'inversione riesce su 3 semi su 4.
   Prova 45 (rigidità) fatta: il decadimento dei pesi λ 0,01 riprende tutte le inversioni, la
   frustrazione no, e nemmeno una media del premio più rapida (45b); il decadimento costa quando
   il segnale è debole. Prova 46 fatta: il decadimento solo con il premio prevedibile (λ 0,03)
   è il più flessibile, ma sulla memoria lunga crolla appena si accende.
   Prova 47 fatta: decadere solo quando la rete sbaglia sempre (λ 0,03 se R̄ ≤ −0,9) dà 12
   inversioni su 12 e tiene 0,98 sulla memoria lunga; i pesi a due scale di tempo no.
   Prova 48 fatta: λ 0,1 se R̄ ≤ −0,8 riprende più in fretta il caso bloccato (166 prove contro
   237) senza costi; con un cambio ogni 150 prove il limite è la latenza della media del premio.
   Prova 49 fatta (GA sui geni nuovi, Kaggle): solo la normalizzazione con k 1,03 aiuta, 0,778
   contro 0,766 sui semi nuovi, togliendo il seme cattivo; candidata baseline 7.
   Prova 50 fatta (sequenze dal premio): l'uscita impara la regola del secondo stimolo ma non
   quella del primo né lo XOR, anche se il cubo contiene l'informazione; serve un'uscita che veda
   le direzioni deboli (ingresso centrato e normalizzato, prova 52).
   Prova 51 fatta (mappa di k, Kaggle): con la normalizzazione il punteggio è piatto da k 1,03 a
   1,12 e la MC300 risale a 69; è la baseline 7 (normalizzazione con k 1,12, `configs/baseline7.toml`).
   Prova 52 fatta (direzioni deboli, banco): con la baseline 7 e `normalizza` l'uscita impara la
   regola del primo stimolo in 115–177 prove; lo XOR resta fuori portata di una lettura lineare
   (prossimo: strato di espansione fisso).
   Prova 53 fatta (espansione): uno strato fisso di 1.000 unità rettificate con soglia omeostatica
   (f 20–30%) fa imparare lo XOR in 243–286 prove, 6 casi su 6; le regole facili restano ma sono
   due volte più lente (prossimo: uscita che legge cubo ed espansione insieme).
   Prova 54 fatta (sequenze a 32³, Kaggle): la scala non cambia nulla (primo stimolo 143 prove,
   XOR mai, d′ uguali); per lo XOR serve l'espansione.
   Prova 56 fatta (cambio di regola, banco): l'espansione resta flessibile e ne bastano 500
   unità; la lettura cubo ×0,25–0,5 + espansione impara il primo stimolo in 125–159 prove e lo
   XOR in 158–240, meglio di cubo ed espansione da soli.
   Prova 57 fatta (cambio di regola con la lettura pesata, banco): con c = 0,25 la lettura resta
   flessibile (XOR dopo un cambio 6 su 6 come terza regola, 3 su 6 come seconda); con c = 0,5 lo
   XOR dopo un cambio si perde. Lettura di riferimento: cubo ×0,25 + espansione.
   Prova 58 fatta (peso del cubo adattivo, banco): c comandato dal cancello del decadimento
   (0,5 ↔ 0,1) tiene le regole lineari rapide e fa arrivare lo XOR dopo un cambio in 12 casi su
   12; quando c risale lo XOR ricade in 3 casi su 6 (prossimo: risalita più lenta).
   Prova 59 fatta (risalita lenta di c, banco): c giù subito e su con τ 200 prove toglie la
   ricaduta dello XOR; 35 segmenti su 36 stabili. Lettura di riferimento.
   Prova 60 fatta (scultura dell'espansione, banco): ricablare il 3% delle unità meno utili ogni
   50 prove non accelera lo XOR, ma lo stabilizza; dopo un cambio di regola lo XOR arriva e resta
   in 5 casi su 6 invece di 3 (prossimo: scultura + lettura di riferimento).
   Prova 61 fatta (lettura di riferimento + scultura, banco): nessun guadagno, 53 segmenti su 54
   al 90% contro 54; la scultura resta utile solo con la sola espansione. Casi fragili residui
   legati al cancello a soglia che si riapre dopo lo XOR.
   Prova 62 fatta (scala di difficoltà, tre stimoli): gli stati del cubo contengono tutti gli otto
   compiti (decodificatore ideale ~100%), la lettura a premio ne impara cinque. Prossimo: una
   regola d'uscita con attribuzione del premio migliore; compiti con più storie per il cubo.
   Prova 63 fatta (errore locale, stati della 62): con la regola delta e l'insegnante ricavato dal
   premio la lettura impara 47 casi su 48 (premio 26), parità compresa al 94%. Nuova lettura di
   riferimento. Prossimo: la proposta del 30 dicembre (idee di Francesco), a partire dal Rall
   semplificato; verificare la regola delta sui cambi di regola.
   Prova 64 fatta (Rall semplificato, stati nuovi): con base 1,1–1,3 gli stati sono più facili da
   leggere (solo cubo 26 casi stabili su 48 contro 18), confermato da un'altra estrazione dei rami;
   batteria alla pari; da 1,6 in su si perde memoria di lavoro. Prossimo: la base nel GA oppure la
   prova 65 (consolidamento) con base 1,3.
   Prova 65 fatta (consolidamento, solo lettura): il consolidamento per peso non protegge senza
   bloccare; la proiezione ortogonale sugli ingressi già imparati sì (due domini in sequenza 1,00 /
   1,00). Prossimo: una versione locale della proiezione o un ingresso di contesto; poi la
   potatura con budget energetico (prova 66).
4. Dopo: moduli, apoptosi e scultura, apprendimento a tre fattori
   ([proposta](../proposte/2026-12-05-tre-fattori.md)), apprendimento motorio (equilibrio,
   canto), ecologia prede/predatori, multiverso.
