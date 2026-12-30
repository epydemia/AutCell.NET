# Neuroni e frattali (dicembre 2026): richiami anatomofisiologici e note di Francesco

Documento originale: [`Neuroni&Frattali.doc`](Neuroni&Frattali.doc) (Word, 12–28 dicembre 2026),
caricato da Francesco Biancheri il 30 dicembre 2026 (commit `5787710`). Qui sotto un indice dei
contenuti, le sue note personali parola per parola e cosa c'entrano con AutCell.NET.

## Che cos'è

È una raccolta di risposte di un assistente di intelligenza artificiale (Google; il testo contiene
"Usa il codice con cautela" e link `google.com/goto`). Francesco ha posto le domande e ha aggiunto
i suoi commenti, nell'originale in rosso ("[In rosso i miei commenti]"). Nella conversione in testo
il colore si perde; qui sotto ci sono i commenti riconoscibili perché tra parentesi quadre. Per
gli altri fa fede il `.doc`.

Le risposte dell'assistente **non sono state verificate**. In generale seguono la letteratura
nota (le citazioni a Urbanczik e Senn 2014, Sacramento e colleghi 2018, Lillicrap e colleghi
2016, Poirazi e Mel, Bak, Tang e Wiesenfeld sono lavori reali, controllati a memoria), ma in alcuni punti esagerano: per
esempio la "geometria frattale della superficie di errore" che spiegherebbe perché le reti non
restano nei minimi locali.

## Indice dei contenuti

1. **Istologia della corteccia frontale**: i 6 strati, il gradiente da agranulare (motoria) a
   granulare (prefrontale), minicolonne di 30–50 µm.
2. **Interneuroni** e loro bersagli sulla cellula piramidale, con schemi del microcircuito:
   - a canestro (PV+): soma, finestra temporale e ritmo gamma;
   - a candelabro (PV+): segmento iniziale dell'assone, "veto" sull'uscita;
   - di Martinotti (SST+): ciuffo apicale nello strato I;
   - VIP+: inibiscono le Martinotti, disinibizione.
3. **Dopamina D1 e D2** nella memoria di lavoro: D1 stabilizza contro i distrattori, D2 permette
   l'aggiornamento.
4. **Simulatori** (NEST, NEURON, Brian, Nengo e altri).
5. **Dendriti frattali e reti auto-organizzanti**: geometria dei dendriti, potatura, calcolo
   neuromorfico.
6. **Retropropagazione e regole locali**:
   - neurone a due compartimenti (basale per l'ingresso, apicale per l'insegnante);
   - regola di Urbanczik e Senn; estensione a tre compartimenti (Sacramento e colleghi 2018);
   - interneuroni SST che cancellano la predizione dall'alto ("self-predicting state");
   - costanti di tempo;
   - allineamento dei pesi di ritorno (feedback alignment, Kolen-Pollack).
7. **Regole a tre fattori**: STDP sul ramo dendritico, traccia di eleggibilità × neuromodulatore,
   plasticità strutturale (potatura e nuovi rami).
8. **Equazione del cavo di Rall** e regola dei diametri 3/2.
9. **Spike NMDA come porte logiche**: AND, e XOR con due rami.
10. **Criticità auto-organizzata e frattali nelle reti di oggi**, collegati alla tesi del 1992–93
    su AUTCELL (pagine 3–10 e appendici).

## Le note di Francesco (parola per parola)

Sulla potatura strutturale (sezione 7), dopo la regola "se la somma dei pesi di un ramo è sotto
θ, il ramo si pota":

> [nota personale: la potatura periodica potrebbe essere sostituita da una funzione che pota la
> ramificazione se essa ha un peso sinaptico inferiore a Pota=ValoreArbitrario/AutonomiaEnergetica.
> Ha un equivalente biologico: i cervelli dei bambini denutriti hanno meno sinapsi.
> - ValoreArbitrario è compreso nell'intervallo di valori ammissibile per la sinapsi (lo inizierei
>   al 20% del valore massimo) ed è soggetto ad algoritmo genetico
> - AutonomiaEnergetica è la riserva di energia della rete che aumenta quando essa risponde
>   correttamente e diminuisce quando sbaglia. Inoltre diminuisce proporzionalmente al numero ed
>   alla lunghezza delle ramificazioni nell'unità di tempo Se tende a zero, la rete scompare.]

Subito dopo, accanto alla regola "un ramo saturo con errore alto genera un nuovo ramo":

> [Se un ramo raggiunge la saturazione (tutti i pesi al massimo) e l'errore resta basso (vale a
> dire la rete ha imparato) il coefficiente di dimenticanza si riduce a zero e quel ramo non
> dimentica più.]

Sull'equazione del cavo di Rall (sezione 8):

> [nota personale: l'equazione di Rall potrebbe essere approssimata come ordine di grandezza:
> Rall= base ^livello, dove:
> - base soggetto ad algoritmo genetico, comincerei da 1,1
> - livello: livello o generazione della ramificazione dendritica]

Note brevi tra parentesi quadre nel testo: "[inibitorio]" (effetto delle cellule a candelabro),
"[inhibitory post-synaptic currents]" (spiegazione di IPSC), "[equazione del cavo di Rall, vedi
dopo]".

## Rapporto con AutCell.NET (dicembre 2026)

- **Budget energetico.** È l'ecologia della [proposta bRain del 2017](2017-bRain.md) (punto 1:
  risolvere problemi dà energia, neuroni e sinapsi la consumano) portata dentro una sola rete
  e legata alla potatura. AutCell ha già una potatura dei neuroni (apoptosi, `docs/model.md`
  §3.4) e la prova 60 ha una potatura delle unità dell'espansione a quota fissa; nessuna dipende
  da una riserva di energia.
- **Consolidamento.** In AutCell la dimenticanza di Hebb è uguale per tutte le sinapsi
  (`docs/model.md` §4.1). La nota propone di azzerarla dove la rete ha imparato: è il
  consolidamento sinaptico, la risposta biologica alla dimenticanza catastrofica.
- **Rall semplificato.** I "livelli" di AutCell sono le distanze dell'intorno (`lv`), con un
  ritardo per livello (§2). Un'attenuazione `base^(−livello)` del peso è facile da aggiungere e
  da mettere nel GA.
- **Due compartimenti e tre fattori.** La regola d'uscita di oggi impara per perturbazione dei
  nodi (§4.8). La prova 62 ha mostrato che è il collo di bottiglia; la regola a due compartimenti
  è la prova 63.

Il piano che ne deriva è nella [proposta del 30 dicembre](2026-12-30-idee-francesco.md).
