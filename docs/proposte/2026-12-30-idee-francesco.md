# Le idee di Francesco: piano (30 dicembre 2026)

Proposta scritta su richiesta di Daniele dopo i materiali caricati da Francesco Biancheri il
30 dicembre 2026. Raccoglie le sue idee, dice come portarle in AutCell.NET e in che ordine
provarle. Nessuna è ancora stata provata.

## Da dove vengono

| fonte | cosa contiene |
|---|---|
| [`2026-12-28-neuroni-frattali.md`](2026-12-28-neuroni-frattali.md) (dal suo `.doc`) | richiami di anatomia e fisiologia e tre note personali: potatura con budget energetico, consolidamento, Rall semplificato |
| [`2026-12-25-plant2.md`](2026-12-25-plant2.md) (dal suo `.doc` e dal commento a mano) | PLANT2 (1987), un L-system che fa crescere rami di piante o neuroni |
| messaggio vocale del 30 dicembre (trascritto qui sotto) | sovrapposizione fra colonne funzionali, da mettere nel GA |
| PR #71: Hu, Glatz e Palmer (2026), "Local processors: Active dendrites and artificial intelligence", *Current Research in Neurobiology* 11: 100169, [doi:10.1016/j.crneur.2026.100169](https://doi.org/10.1016/j.crneur.2026.100169), open access CC BY 4.0 | review sui dendriti attivi: errore locale fra compartimento apicale e basale, plasticità strutturale contro la dimenticanza catastrofica, codice sparso, segnale locale + neuromodulatore globale |

Il messaggio vocale, trascritto:

> C'è un problema con le cellule a canestro. Ogni cellula a canestro governa e inibisce gli assoni
> di 100 cellule piramidali. Ora, quando la rete, giocando sull'autonomia energetica e la
> ricompensa, ne può produrre altre 100 di cellule piramidali, ognuna di esse è governata da una
> cellula a canestro e da varie cellule di Martinotti, cellule SST e cellule PV. Quello che io non
> so è qual è l'overlapping ottimale fra le varie colonne funzionali, e probabilmente nessuno lo
> sa. Occorrerebbe sottoporre ad algoritmo genetico questo tipo di variabile, cioè quanto è
> conveniente fare un accavallamento fra due colonne diverse di cellule piramidali, ognuna composta
> da 100 cellule piramidali, perché in questo modo la rete o è focalizzata sulla risoluzione di un
> problema oppure riesce a spaziare fra la risoluzione di più problemi e associare più concetti.

## Il punto di partenza

- **Il cubo sa più di quanto la lettura usa.** Nella prova 62 un decodificatore lineare ideale
  ricava dagli stati tutti gli otto compiti a tre stimoli (100%), mentre la lettura che impara
  dal premio per perturbazione dei nodi ne impara cinque. Il limite oggi è la regola d'uscita.
- **Conseguenza per questo piano.** Ogni idea che cambia il cubo va misurata due volte: con il
  decodificatore ideale (che cosa sa il cubo) e con la lettura che impara (che cosa riesce a
  usare). Con la sola lettura un miglioramento del cubo rischia di non vedersi.
- **Che cosa c'è già nel modello** (`docs/model.md`):
  - neuroni a tasso su una griglia 3D, ciascuno con i vicini entro il raggio `lv`, con un
    ritardo per livello di distanza (§1–2);
  - segno per neurone (principio di Dale), con circa il 55% di inibitori nella baseline 7;
  - popolazioni con parametri propri, anche solo inibitorie (§5.1);
  - Hebb con dimenticanza uguale per tutte le sinapsi (§4.1), tre fattori (§4.6), apoptosi
    (§3.4);
  - strato d'uscita fuori dal cubo (§4.8).

  Non ci sono colonne, dendriti con una forma propria, né un bilancio energetico.

## I passi

In ordine dal più economico e più utile al più impegnativo. Ogni passo è una prova con i soliti
controlli, README, DIARIO e indice.

### 0. Prova 63: errore locale nella lettura (in corso)

**Idea** (review, sezioni 3 e 7; note sui due compartimenti nel `.doc`): ogni unità d'uscita
confronta la sua attività ("basale") con un insegnante ("apicale") e corregge i pesi con la
differenza, cioè la regola delta. In un compito a due scelte l'insegnante si ricava dal premio
e dalla scelta: se il premio è positivo la scelta era giusta, altrimenti era giusta l'altra.
Variante a tre fattori: si aggiorna solo quando il premio è negativo.

**Misura**: gli stessi stati, feature e compiti della prova 62. Il confronto è con la lettura
a premio e con il decodificatore ideale.

**Perché prima**: se il divario si chiude, tutte le prove successive hanno una lettura che
mostra davvero che cosa cambia nel cubo.

### 1. Prova 64: Rall semplificato

**Idea** (nota di Francesco): l'attenuazione lungo il dendrite come ordine di grandezza,
`base^livello`, con la base nel GA, partendo da 1,1.

**In AutCell**: il "livello" di una sinapsi è la sua distanza nell'intorno (1, 2 o 3). Il peso
efficace diventa `w · base^(−livello)`, che equivale a un guadagno per livello. Un'opzione nuova
in `[synapse]`, spenta per default.

**Misura**:
1. una scansione della base (1; 1,1; 1,3; 1,6; 2) su memoria, compiti della batteria e
   decodificatore a tre stimoli;
2. poi la base come gene in un GA breve.

**Costo**: poco codice e poche ore di Pi. **Rischio**: con la normalizzazione omeostatica
(§4.5) l'attenuazione potrebbe venire in parte compensata; va misurata con e senza.

### 2. Prova 65: consolidamento

**Idea** (nota di Francesco): se un ramo è saturo e l'errore resta basso, la dimenticanza va a
zero e il ramo non dimentica più.

**In AutCell**:
- la dimenticanza diventa per sinapsi: `λ_i = λ · (1 − c_i)`;
- `c_i` cresce quando la sinapsi è vicina al massimo e il premio medio recente è alto, e cala
  altrimenti;
- si prova prima sui pesi d'uscita (dove c'è il premio), poi sul cubo con i tre fattori (§4.6).

**Misura**: i cambi di regola delle prove 56–61 con il ritorno alla prima regola (A → B → A).
- Dimenticanza catastrofica: quanto resta di A dopo B, misurato subito dopo il ritorno ad A.
- Quanto velocemente si impara B, perché il consolidamento può bloccare l'apprendimento nuovo.

**Letteratura**: EWC e consolidamento sinaptico (citati nella review, sezione 4).

### 3. Prova 66: potatura con budget energetico

**Idea** (nota di Francesco): si pota un ramo se il suo peso è sotto `V / E`.
- `V` parte dal 20% del peso massimo ed è un gene.
- `E` è la riserva di energia della rete:
  - sale con le risposte giuste e scende con gli errori;
  - cala in proporzione al numero e alla lunghezza dei rami;
  - se arriva a zero la rete muore.

**In AutCell**, in due tappe:
1. sulle unità dell'espansione della lettura, dove la scultura della prova 60 (potatura a quota
   fissa) è il confronto diretto;
2. sulle sinapsi del cubo: il costo di una sinapsi cresce con il suo livello, cioè la lunghezza
   del ramo.

**Misura**:
- accuratezza e numero di connessioni nel tempo;
- se la rete muore e in quali compiti;
- confronto con la potatura a quota fissa e con nessuna potatura.

**Rischio**: un circolo vizioso (pochi rami → errori → meno energia → più potatura). È proprio
quello che la misura deve mostrare. Serve un limite inferiore di energia nei primi passi, o
un periodo di grazia.

### 4. Prova 67: sovrapposizione delle colonne

**Idea** (messaggio vocale): colonne di circa 100 piramidali, ciascuna governata dai suoi
interneuroni. La sovrapposizione fra colonne decide se la rete si concentra su un problema o
spazia fra più problemi. Nessuno conosce il valore migliore, quindi va nel GA.

**In biologia** (a memoria, da verificare): le cellule a canestro PV+ contattano centinaia di
piramidali vicine con poca selettività, e ogni piramidale riceve da molte PV (Packer e Yuste
2011). Le colonne non sono quindi separate: l'inibizione fa da arbitro fra colonne vicine.

**In AutCell**:
- il cubo diviso in colonne di circa 100 neuroni eccitatori (per esempio prismi verticali);
- in ogni colonna una popolazione di interneuroni inibitori (§5.1);
- un parametro `s` fra 0 e 1, la frazione delle sinapsi inibitorie verso le colonne vicine:
  - `s = 0`: ogni colonna si inibisce da sola;
  - `s = 1`: l'inibizione non vede i confini;
- si realizza con una maschera sui pesi inibitori (un peso nullo resta nullo con Hebb);
- con l'intorno di oggi l'inibizione arriva solo ai vicini, quindi servono anche le connessioni
  lontane (§1.1) o un raggio più grande per gli interneuroni.

**Misura**: due famiglie di compiti, scelte per mostrare il compromesso descritto nel messaggio:
- **focalizzata**: un compito difficile, per esempio XOR 1-2 o la parità della prova 62;
- **spaziare**: più compiti letti insieme dagli stessi stati, oppure il cambio di regola.

Prima una scansione di `s`, poi `s` nel GA con gli altri geni. Le prove 32–35 (moduli con
connessioni eccitatorie) sono il confronto: lì isolare i moduli costava poco (0,883 contro 0,893).

**Ipotesi**: vince una sovrapposizione intermedia, diversa fra le due famiglie di compiti.

**Costo**: è il cambiamento più grosso al modello, 1–2 giorni di codice più i GA.

### 5. Dopo: crescita

- **Colonne dormienti** accese quando l'energia lo permette e spente quando manca. Simulano il
  "produrre altre 100 piramidali" su una griglia di dimensione fissa. Unisce i passi 3 e 4.
- **Dendriti da PLANT2.** Invece di prendere tutti i vicini entro `lv`, ogni neurone riceve solo
  dai punti toccati da un albero generato da una sequenza L (per esempio `1S0)1D0)0`). La
  sequenza, gli angoli e il modulo diventano geni. Porta in AutCell il programma del 1987 e il
  punto 4 della proposta bRain (connessioni asimmetriche e irregolari).

## Criteri

- Le capacità sono lo scopo principale; l'EEG viene dopo, ma ogni prova riporta anche lo spettro
  se cambia il cubo.
- Ogni meccanismo nuovo è spento per default, documentato in `docs/model.md` con il perché e il
  come, e confrontato con la baseline 7 sugli stessi semi.
- Prima di costruire si cerca se esiste già in letteratura (lezione 16 del DIARIO).

## Letteratura

- Hu, Glatz e Palmer (2026), sopra: la cornice di tutti i passi.
- Urbanczik e Senn (2014), *Neuron*; Sacramento e colleghi (2018), *NeurIPS*: errore locale a
  due compartimenti (a memoria).
- Kirkpatrick e colleghi (2017), *PNAS*, "Overcoming catastrophic forgetting in neural
  networks" (EWC): consolidamento (a memoria).
- Packer e Yuste (2011), *Journal of Neuroscience*: connettività densa e poco selettiva degli
  interneuroni PV (a memoria).
- Rall (1959–1967): teoria del cavo dendritico (a memoria).
- Lindenmayer (1968): L-system (a memoria).
