# Esperimento 20, "compiti lunghi": la baseline di tutti i compiti, 5 dicembre 2026

Versione: `ed610e6` (branch `claude/compiti-lunghi`), backend Numba, EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura). Compiti nuovi in
`autcell/analysis/long_tasks.py`.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 140 run in circa 2 ore: i primi 3 con 4 processi, poi rilanciato con 3
processi perché con 4 la RAM non bastava durante il calcolo del lettore (circa 800 MB per
processo). Versione e hardware sono in ogni riga di `lunghi/lunghi.jsonl`.

## Perché

Daniele ha chiesto di tenere l'EEG come **conseguenza**, non come obiettivo, e se le reti
brave nei compiti abbiano un EEG da cervello reale. Finora no (prove 14, 18, 19), ma tutti i
compiti guardavano indietro al massimo ~50 cicli: se 1 ciclo vale 3–5 ms, appena 0,1–0,2 s,
mentre il cervello lavora di continuo su 0,5–10 s ed è proprio lì che si pensa servano i
ritmi e le dinamiche lente. Abbiamo quindi aggiunto **compiti di tempi lunghi** a quelli di
sempre e fatto la baseline su reti di tipo diverso: quella delle prestazioni e quelle con
dinamiche lente, che sui compiti brevi perdevano sempre.

## Impostazione (`lunghi.py`)

- Reti (16³, 4 semi, nessun talamo, geni come nella prova 18):

  | rete | guadagno | inibizione | α | da dove viene |
  |---|---|---|---|---|
  | prestazioni | 3,88 | 0,62 | 1 | la ricetta della baseline 2 (prove 18–19) |
  | ritmo | 6 | 0,5 | 0,5 | il punto "ritmo + memoria" della mappa (prova 13) |
  | EEG sotto carico | 22 | 0,65 | 0,35 | il massimo di EEG sotto carico (prova 14) |
  | α 0,1–1 | 8 | 0,65 | 0,1–1 per neurone | la migliore eterogenea (prove 15–17) |
  | α 0,03–1 | 6 | 0,65 | 0,03–1 per neurone | l'altra eterogenea |

- Un run separato per compito, sempre senza talamo:
  - **base**: i compiti di sempre (MC, QC, XC, NARMA-10), λ sotto carico ed EEG, come nelle
    prove 17–19 (10.000 cicli);
  - **accumulo di evidenze**: clic a sinistra e a destra (10% + 10% dei neuroni, probabilità
    0,04 per ciclo); il lettore stima la differenza dei clic negli ultimi W cicli, W da 25 a
    800 (30.000 cicli);
  - **memoria di lavoro con distrattori**: uno fra 4 simboli (5% dei neuroni ciascuno, 5
    cicli) ogni 300–700 cicli, con il rumore bianco del compito base sul 20% come
    distrattore; il lettore dice qual è l'ultimo simbolo (50.000 cicli);
  - **ritmo con continuazione**: battiti di 2 cicli sul 10% dei neuroni, periodo P 20, 60
    o 200, 5 battiti e 3 periodi di silenzio per blocco; il lettore stima la fase del ritmo
    anche nel silenzio (aggancio di fase R: 1 perfetto, 0 nessuna informazione);
  - **contesto nascosto**: clic sul 10% con frequenza 0,01 o 0,03 che cambia ogni 200–800
    cicli, più il rumore bianco sul 20%; il lettore dice in quale regime si è (40.000
    cicli).
- Lettore lineare (ridge) su 500 neuroni senza ingresso, allenato sul primo 70% del run e
  provato sul restante 30%; primi 2.000 cicli scartati. Classificazioni con **accuratezza
  bilanciata** (caso 0,5 o 0,25 anche con poche prove).
- **Controllo del caso** per ogni compito: lo stesso lettore sugli stati spostati di mezzo
  run rispetto ai bersagli. Esce sempre al livello del caso (r² ≤ 0,02, accuratezze
  0,24–0,26 e 0,48–0,53): i punteggi non vengono dalla lentezza dei bersagli.
- EEG v4 sugli ultimi 5.000 cicli dell'attività media dei neuroni senza ingresso, durante
  ogni compito.

## Risultati

![sintesi](lunghi_sintesi.png)

Tabelle complete in [`risultati.txt`](risultati.txt). Medie su 4 semi:

| rete | MC | accumulo r², W 400 / 800 | memoria di lavoro a 200–400 / 400–700 cicli | ritmo nel silenzio, P 20 / 60 / 200 | contesto | EEG medio |
|---|---|---|---|---|---|---|
| prestazioni | **29,1** | 0,83 / 0,66 | 0,86 / 0,59 | 0,40 / 0,18 / 0,05 | 0,75 | 0,02 |
| ritmo | 16,3 | 0,40 / 0,16 | 0,29 / 0,29 | **0,84** / 0,17 / 0,07 | 0,70 | 0,18 |
| EEG sotto carico | 5,8 | 0,70 / 0,40 | 0,90 / 0,68 | 0,46 / 0,57 / 0,11 | 0,70 | **0,39** |
| α 0,1–1 | 18,0 | 0,89 / 0,80 | **1,00 / 0,92** | **0,84 / 0,86 / 0,40** | 0,75 | 0,14 |
| α 0,03–1 | 12,0 | **0,92 / 0,87** | **1,00 / 0,97** | 0,39 / 0,46 / 0,34 | 0,74 | 0,03 |

1. **Le reti ricordano gli eventi per centinaia di cicli**, molto più di quanto dica la
   memoria lineare: la rete delle prestazioni, con MC 29 (memoria che si azzera dopo ~50
   cicli di rumore bianco), riconosce ancora il simbolo 400–700 cicli dopo nel 59% dei casi
   (caso 25%) e accumula clic su 400 cicli con r² 0,83.
2. **Sui tempi lunghi vincono le reti con α eterogeneo**, che sui compiti brevi perdevano:
   memoria di lavoro quasi perfetta fino a 700 cicli (0,92–0,97), accumulo su 800 cicli
   r² 0,80–0,87, e la rete α 0,1–1 mantiene la fase del ritmo nel silenzio (R 0,84–0,86 con
   P 20 e 60). Memoria breve e memoria lunga sono **in conflitto**: il primo grafico sotto
   mostra che l'MC alto non predice i compiti lunghi.
3. Il **contesto nascosto** non distingue le reti (0,70–0,75): tutte lo riconoscono dopo
   ~100 cicli dal cambio.
4. La rete "ritmo" (α 0,5, λ +0,06) è la peggiore sui tempi lunghi, tranne il ritmo veloce
   (P 20), vicino alla sua oscillazione propria.

![EEG come conseguenza](lunghi_eeg.png)

5. **L'EEG come conseguenza: ancora no.** Le reti migliori sui compiti lunghi (α
   eterogeneo) hanno EEG 0–0,26; l'EEG più alto è quello della rete "EEG sotto carico", che
   sui compiti lunghi è a metà classifica e ha la memoria breve più bassa. Gli EEG ≥ 0,7
   compaiono quasi solo durante il ritmo a P 20, cioè quando l'ingresso stesso è periodico.

![tracce](lunghi_tracce.png)

Le tracce (sopra) mostrano perché: la rete α 0,1–1 durante il ritmo resta quasi ferma
in un punto fisso, interrotto dalle risposte ai battiti; l'attività media della rete delle
prestazioni è un rumore rapido con due risonanze strette. La memoria lunga non viene da
fluttuazioni collettive lente.

### Da dove viene la memoria lunga: due controlli

**1. Non dai pesi** (`controllo_hebb.py`; seme 0; 5.000 cicli di riscaldamento, poi il
compito con Hebb acceso o con i pesi congelati). Con i pesi congelati la memoria resta
quasi uguale: memoria di lavoro a 400–700 cicli 0,47 → 0,42 (prestazioni) e 0,96 → 0,85
(α 0,1–1), accumulo e ritmo invariati. La mia prima ipotesi (Hebb dimentica con un tempo
di ~575 cicli, proprio la scala osservata) era sbagliata.

**2. In buona parte dalla soglia adattiva** (`controllo_soglia.py`; memoria di lavoro,
seme 0, 30.000 cicli). La regola della soglia è quella dell'originale,
`θ ← θ · (1 + y/0,9 − 1/pr)`: il logaritmo della soglia **somma nel tempo** quanto il
neurone è stato più o meno attivo del suo valore di riferimento, cioè è quasi un
integratore con un richiamo debole (l'omeostasi).

| rete | decodifica da | 5–50 | 100–200 | 200–400 | 400–700 |
|---|---|---|---|---|---|
| prestazioni | attività | 0,94 | 0,77 | 0,63 | 0,42 |
| prestazioni | **sola soglia θ** | 0,94 | 0,85 | 0,65 | 0,45 |
| α 0,1–1 | attività | 0,93 | 1,00 | 1,00 | 0,91 |
| α 0,1–1 | **sola soglia θ** | 0,97 | 0,79 | 0,68 | 0,52 |

- Nella rete delle prestazioni la sola soglia porta **tutta** l'informazione che porta
  l'attività: la memoria lunga è nella soglia.
- Nella rete α 0,1–1 la soglia ne porta una parte; il resto è nella membrana lenta dei
  neuroni con α piccolo (α 0,1 = costante di tempo di circa 10 cicli per il singolo neurone).
- Bloccando la soglia al suo valore medio la memoria crolla anche a breve termine (0,44–0,51
  già a 5–50 cicli): togliere la soglia cambia il regime della rete, quindi questo terzo
  test conferma poco da solo. La prova pulita è la decodifica dalla sola soglia.

## Conclusioni

1. Con i compiti di tempi lunghi la classifica delle reti **si ribalta**: la ricetta della
   baseline 2 è la migliore sui compiti brevi (MC 29), ma su centinaia di cicli vincono le
   reti con α eterogeneo, con MC 12–18. Il GA sulle prestazioni della prova 18, che ha
   eliminato l'α eterogeneo, guardava solo una parte delle capacità.
2. La memoria lunga **non** sta nei pesi e **non** in fluttuazioni collettive lente: sta in
   variabili lente **dei singoli neuroni**, la soglia adattiva e la membrana. Nel cervello
   esistono meccanismi analoghi (adattamento della frequenza di scarica, correnti lente,
   plasticità intrinseca), proposti anch'essi come supporto della memoria di lavoro.
3. Per questo i compiti lunghi **non fanno comparire l'EEG**: una memoria tenuta neurone
   per neurone non produce sincronia. La risposta alla domanda resta "no" anche su tempi
   lunghi, ma ora sappiamo meglio perché.
4. Conseguenze pratiche:
   - i prossimi GA dovrebbero premiare **insieme** compiti brevi e lunghi (la batteria
     completa di questa prova), non solo i brevi;
   - la soglia adattiva è un ingrediente di memoria sottovalutato: va descritta in
     `docs/model.md` e, se serve, resa regolabile (la velocità del richiamo omeostatico);
   - se l'EEG deve emergere, servono compiti che richiedano **coordinazione** tra parti
     lontane della rete, o una struttura che la renda possibile (ritardi di conduzione,
     moduli).

## Riproduzione

```
python lunghi.py lunghi 3                # ~2 ore sul Pi 4 con 3 processi (riprende da sola)
python controllo_hebb.py controllo 3     # ~20 minuti
python controllo_soglia.py controllo     # ~10 minuti
python grafici.py > risultati.txt        # la tabella del secondo controllo è aggiunta a mano da controllo_soglia.jsonl
```

Le tracce dell'attività media (ultimi 5.000 cicli di ogni run) sono in
`lunghi/tracce.npz`.
