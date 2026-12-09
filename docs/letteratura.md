# AutCell e la letteratura

Che cosa è già noto, esperimento per esperimento, e che cosa suggerisce. Scritto il 9 dicembre
2026, dopo l'esperimento 36, su richiesta di Daniele ("sto facendo qualcosa di nuovo?").

I riferimenti con un link sono stati verificati con una ricerca (titolo, rivista, anno);
quelli senza link sono citati a memoria e vanno controllati prima di usarli. I riassunti
vengono dagli abstract, non dalla lettura completa degli articoli. Per le proposte che ne
derivano vedi [`proposte/2026-12-09-oltre.md`](proposte/2026-12-09-oltre.md).

## In breve

AutCell, come lo usiamo dall'esperimento 11, è un **reservoir**: una rete ricorrente non
addestrata più un lettore lineare. Quasi ogni scoperta dei 36 esperimenti ha un precedente,
a volte molto vicino; le riscoperte indipendenti sono una conferma che il modello si comporta
come i modelli noti e come il cervello. Quello che è più nostro: il modello specifico (automa a
tasso deterministico su griglia 3D, soglia moltiplicativa, apoptosi, nato nel 2002), la
richiesta di avere **nella stessa rete** un'attività da EEG e la capacità di calcolo, e il
metodo (controlli contro gli imbrogli, calibrazione su sintetici, conferme su semi nuovi).

## 1. Il quadro: reservoir computing

- **Maass, Natschläger e Markram (2002)**, "Real-Time Computing Without Stable States",
  *Neural Computation* 14(11): 2531–2560 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/12433288/)).
  La **Liquid State Machine**: una rete ricorrente come "liquido" le cui perturbazioni
  transitorie contengono l'informazione sugli ingressi passati, letta da neuroni di uscita.
  Usa colonne 3D di neuroni con connessioni dipendenti dalla distanza e ritardi: il precedente
  più simile ad AutCell, dello stesso anno della prima versione in QuickBASIC.
- **Jaeger (2001, 2002)**, Echo State Networks e memoria a breve termine (rapporti tecnici
  GMD 148 e 152; a memoria). La stessa idea per reti a tasso; la memory capacity (MC) dei
  nostri esperimenti 11–36 è la sua.
- **Dambre, Verstraeten, Schrauwen e Massar (2012)**, "Information Processing Capacity of
  Dynamical Systems", *Scientific Reports* 2: 514 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3400147)).
  Misura generale della capacità di calcolo; trovano un **compromesso universale fra memoria
  e non linearità**, e che il rumore riduce la capacità. → Esperimenti 11–12 (la memoria
  lineare cala con il caos); e lo strumento giusto per misurare quanta parte della rete è
  davvero usata (proposta §5).

## 2. Bordo del caos e criticità

- **Langton (1990)**, "Computation at the Edge of Chaos", *Physica D* 42: 12–37
  ([OSTI](https://www.osti.gov/biblio/7264125)). Sugli **automi cellulari**: il calcolo emerge
  vicino alla transizione fra ordine e caos. È la radice dell'obiettivo "debolmente caotiche"
  di AutCell. Mitchell, Hraber e Crutchfield (1993, "Revisiting the edge of chaos") mostrano
  però che un GA non porta per forza al bordo del caos: dipende dalla fitness. → Esperimenti
  1–10.
- **Bertschinger e Natschläger (2004)**, "Real-Time Computation at the Edge of Chaos in
  Recurrent Neural Networks", *Neural Computation* 16(7): 1413–1436
  ([PubMed](https://pubmed.ncbi.nlm.nih.gov/15165396/)). Reti di soglie guidate da un ingresso:
  solo vicino al confine critico fanno calcoli complessi. La versione NIPS 2004 (con
  Legenstein) aggiunge una regola di scala sinaptica per arrivarci da sole.
- **Beggs e Plenz (2003)**, "Neuronal Avalanches in Neocortical Circuits", *J. Neurosci.*
  23(35): 11167–11177 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6741045)). Le valanghe
  neuronali con distribuzione a legge di potenza: l'origine dell'idea di cervello critico.
- **Wilting e Priesemann (2019)**, "Between Perfectly Critical and Fully Irregular",
  *Cerebral Cortex* ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6519697)). Nelle
  registrazioni (macaco, gatto, ratto) la corteccia non è né critica né asincrona, ma in uno
  stretto regime **"riverberante"**, leggermente subcritico, con scale di tempo intrinseche
  da 80 ms a 2 s. → È proprio dove stanno le nostre reti migliori: "ordinate ma vive",
  λ ≈ 0 (esperimenti 11–19, baseline 2–5).
- **Cramer e colleghi (2020)**, "Control of criticality and computation in spiking
  neuromorphic networks with plasticity", *Nature Communications* 11
  ([Nature](https://www.nature.com/articles/s41467-020-16548-3)). La capacità è massima alla
  criticità, ma **solo i compiti complessi ne beneficiano; i semplici peggiorano**; si passa
  da un regime all'altro con la forza dell'ingresso. → Spiega perché i nostri compiti brevi
  preferiscono reti ordinate e perché non esiste una rete migliore in tutto (esperimento 21,
  conflitto fra brevi e lunghi).
- **Zierenberg, Wilting e Priesemann (2018)**, "Homeostatic Plasticity and External Input
  Shape Neural Network Dynamics", *Physical Review X* 8: 031018
  ([arXiv](https://arxiv.org/abs/1807.01479)). Con plasticità omeostatica, **la forza
  dell'ingresso esterno** sposta la rete da raffiche (come in vitro) a fluttuazioni
  riverberanti a attività irregolare (come in vivo). → La baseline 5 senza ingresso si
  congela (esperimento 36): nel modello manca l'ingresso di fondo che il cervello ha sempre.

## 3. Soglia adattiva, plasticità, scale di tempo

- **SORN: Lazar, Pipa e Triesch (2009)**, "SORN: a self-organizing recurrent neural network",
  *Frontiers in Computational Neuroscience* 3: 23
  ([Frontiers](https://www.frontiersin.org/articles/10.3389/neuro.10.023.2009/full)). Rete
  ricorrente eccitatoria/inibitoria con STDP, **plasticità intrinseca (soglie adattive)** e
  normalizzazione sinaptica: tutte e tre servono; batte i reservoir statici. È il modello
  più vicino ad AutCell come insieme di regole (soglia moltiplicativa + Hebb). → Esperimenti
  20–22 (la memoria lunga sta nella soglia e nei pesi). Triesch (2005, plasticità
  intrinseca; a memoria) è il precedente della soglia adattiva.
- **Perez-Nieves, Leung, Dragotti e Goodman (2021)**, "Neural heterogeneity promotes robust
  learning", *Nature Communications* 12: 5791 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8490404)).
  Costanti di tempo diverse per neurone migliorano l'apprendimento, soprattutto nei compiti
  temporali; le distribuzioni apprese somigliano a quelle misurate nel cervello. → α
  eterogeneo (esperimenti 15, 20, baseline 3–5).
- **Murray e colleghi (2014)**, "A hierarchy of intrinsic timescales across primate cortex",
  *Nature Neuroscience* (a memoria) e **Chaudhuri, Knoblauch, Gariel, Kennedy e Wang (2015)**,
  "A Large-Scale Circuit Mechanism for Hierarchical Dynamical Processing in the Primate
  Cortex", *Neuron* 88(2) ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC4630024)). Le aree
  sensoriali sono veloci, quelle associative lente e integrative; la gerarchia nasce da un
  **gradiente** di eccitazione ricorrente fra le aree, e le aree lente pesano di più sulla
  dinamica globale. → Baseline 5 (modulo veloce + modulo lento, esperimenti 31–35).
- **Rodriguez, Izquierdo e Ahn (2019)**, "Optimal modularity and memory capacity of neural
  reservoirs", *Network Neuroscience* 3(2): 551–566 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6497001)).
  La memoria è massima a una **modularità intermedia** (equilibrio fra connessioni locali e
  globali). → Esperimenti 34–35: forma e numero dei moduli contano poco; la variabile da
  esplorare è la forza dei collegamenti fra moduli.

## 4. Ritmi, ritardi, EEG

- **Brunel (2000)**, "Dynamics of sparsely connected networks of excitatory and inhibitory
  spiking neurons", *J. Computational Neuroscience* 8: 183–208
  ([PubMed](https://pubmed.ncbi.nlm.nih.gov/10809012/)). Stati sincroni, asincroni e oscillanti
  al variare dell'ingresso e del bilancio eccitazione/inibizione; due tipi di oscillazione,
  con frequenza fissata dalle costanti sinaptiche o di membrana. → Esperimento 23 (con i
  ritardi la rete genera un ritmo collettivo di 4–5 cicli).
- **Jansen e Rit (1995)**, "Electroencephalogram and visual evoked potential generation in a
  mathematical model of coupled cortical columns", *Biological Cybernetics* 73: 357–366
  ([Springer](https://link.springer.com/doi/10.1007/BF00199471)). Il modello di massa neurale
  standard per l'EEG (piramidali, interneuroni eccitatori e inibitori): genera alfa e beta.
  L'EEG si modella di solito così, a livello di popolazioni, non con neuroni singoli. →
  Esperimenti 2–19: la nostra difficoltà a ottenere un EEG da una rete di neuroni è attesa.
- **Gao, Peterson e Voytek (2017)**, "Inferring synaptic excitation/inhibition balance from
  field potentials", *NeuroImage* 158: 70–78 ([PDF](https://voytekresearch.github.io/assets/pdfs/posts/Gao-NeuroImage2017.pdf)).
  La pendenza 1/f dipende dal rapporto fra eccitazione e inibizione (più inibizione, spettro
  più ripido). Attenzione: uno studio del 2025 (Chakravarty e colleghi, *Communications
  Biology*) conclude che la pendenza **non è un indicatore affidabile** del bilancio. →
  L'inibizione è la nostra manopola principale (giri 1–6).
- **Donoghue e colleghi (2020)**, "Parameterizing neural power spectra into periodic and
  aperiodic components", *Nature Neuroscience* 23: 1655–1665
  ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8106550)). **FOOOF / specparam**: separa lo
  spettro in una componente aperiodica (1/f^χ) e picchi periodici, senza bande fissate a
  priori; codice su [GitHub](https://github.com/fooof-tools/fooof). → È lo strumento standard
  per quello che le nostre fitness EEG v1–v4 cercavano di fare (proposta §3).

## 5. Il tempo e il ritmo nel silenzio (esperimento 36)

- **Karmarkar e Buonomano (2007)**, "Timing in the Absence of Clocks: Encoding Time in Neural
  Network States", *Neuron* 53(3): 427–438 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC1857310)).
  Reti "dipendenti dallo stato": **il tempo trascorso si legge dalla traiettoria transitoria**
  della rete, senza oscillatori, anche senza attività in corso; funziona fino a ~0,5–1 s. → È
  esattamente l'"orologio" che il lettore sfruttava nell'esperimento 36.
- **Laje e Buonomano (2013)**, "Robust timing and motor patterns by taming chaos in recurrent
  neural networks", *Nature Neuroscience* 16(7): 925–933 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3753043)).
  Le reti ricorrenti con guadagno alto generano attività propria ma sono sensibili al rumore;
  **allenando i pesi ricorrenti** (non solo il lettore) si ottengono "attrattori dinamici" che
  tengono il tempo anche con molto rumore. → La strada per far passare il ritmo v2 (proposta §2).
- **Sussillo e Abbott (2009)**, "Generating Coherent Patterns of Activity from Chaotic Neural
  Networks", *Neuron* 63(4): 544–557 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC2756108)).
  **FORCE**: con l'uscita riportata nella rete (retroazione) e un apprendimento rapido, una
  rete caotica genera funzioni periodiche e sequenze in modo autonomo.

## 6. Apprendere senza retropropagazione

- **Frémaux e Gerstner (2016)**, "Neuromodulated Spike-Timing-Dependent Plasticity, and Theory
  of Three-Factor Learning Rules", *Frontiers in Neural Circuits* 9: 85
  ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC4717313/)). La teoria delle regole a tre
  fattori (pre, post, neuromodulatore) e delle tracce di eleggibilità. → La nostra proposta
  [`2026-12-05-tre-fattori.md`](proposte/2026-12-05-tre-fattori.md).
- **Hoerzer, Legenstein e Maass (2014)**, "Emergence of complex computational structures from
  chaotic neural networks through reward-modulated Hebbian learning", *Cerebral Cortex* 24:
  677–690 ([PDF](https://igi-web.tugraz.at/PDF/214.pdf)). Hebb modulato da premio
  (regola "esplorativa") addestra reti caotiche; la memoria di lavoro emerge se serve al
  compito. Limite: richiede un premio continuo a ogni istante.
- **Miconi (2017)**, "Biologically plausible learning in recurrent neural networks reproduces
  neural dynamics observed during cognitive tasks", *eLife* 6: e20899
  ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5398889)). Regola hebbiana modulata da un
  **premio ritardato e raro**, vicina a REINFORCE; impara associazioni dipendenti dal
  contesto e memoria. → La versione più adatta alla nostra proposta a tre fattori.
- **Bellec e colleghi (2020)**, "A solution to the learning dilemma for recurrent networks of
  spiking neurons" (**e-prop**), *Nature Communications* 11: 3625
  ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC7367848)). Tracce di eleggibilità locali per
  un segnale di apprendimento dall'alto: si avvicina alla retropropagazione nel tempo senza
  propagare all'indietro.

## 7. Metodo: le fitness si aggirano

- **Lehman, Clune, Misevic e molti altri (2020)**, "The Surprising Creativity of Digital
  Evolution", *Artificial Life* 26(2) ([arXiv](https://arxiv.org/abs/1803.03453)). Decine di
  casi in cui l'evoluzione digitale ha sfruttato difetti della fitness o del simulatore: i
  nostri sei imbrogli (CLAUDE.md, "Regole di lavoro") sono la norma, non un incidente.
- Alternative al GA a fitness unica (a memoria): **novelty search** (Lehman e Stanley, 2011)
  e **MAP-Elites** (Mouret e Clune, 2015, "Illuminating search spaces by mapping elites"),
  che invece di un vincitore costruiscono una mappa delle soluzioni migliori per ogni
  combinazione di comportamenti. → La nostra lezione "prima di un GA, una mappa regolare"
  (esperimenti 13–14), resa sistematica (proposta §6).

## Tabella: esperimento → letteratura

| esperimenti | scoperta | precedenti |
|---|---|---|
| 1–10 | calcolo e vita al bordo del caos | Langton 1990; Bertschinger e Natschläger 2004 |
| 2–19 | lo spettro da EEG è difficile da ottenere da una rete di neuroni | Jansen e Rit 1995 (l'EEG si modella a livello di popolazioni); Donoghue 2020 |
| 2–10, 36 | ogni fitness viene aggirata | Lehman e colleghi 2020 |
| 11–12 | la memoria cala con il caos; compromesso memoria/non linearità | Jaeger 2002; Dambre e colleghi 2012 |
| 11–19 | le reti migliori sono "ordinate ma vive" | Wilting e Priesemann 2019 (regime riverberante); Cramer e colleghi 2020 |
| 15, 20 | α eterogeneo, memoria lunga | Perez-Nieves e colleghi 2021 |
| 16–19 | un talamo esterno dà l'EEG ma lo copia | Zierenberg e colleghi 2018 (l'ingresso decide il regime) |
| 20–22 | memoria lunga nella soglia adattiva e nei pesi | SORN (Lazar e colleghi 2009) |
| 21 | conflitto fra compiti brevi e lunghi | Cramer e colleghi 2020; Dambre e colleghi 2012 |
| 23–24 | i ritardi danno un ritmo collettivo regolare | Brunel 2000 |
| 31–35 | due popolazioni, veloce e lenta, si sommano | Chaudhuri e colleghi 2015; Murray e colleghi 2014; Rodriguez e colleghi 2019 |
| 36 | il "ritmo nel silenzio" era un orologio transitorio | Karmarkar e Buonomano 2007; Laje e Buonomano 2013 |
| proposta | regola a tre fattori | Frémaux e Gerstner 2016; Hoerzer e colleghi 2014; Miconi 2017; Bellec e colleghi 2020 |
