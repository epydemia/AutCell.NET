# Sweep evolutivo, giro 3 (soglia additiva, fitness v3), 3 dicembre 2026

Versione: `f92ff76` (branch `claude/keen-fermi-6c1ri5`), backend NumPy, Raspberry Pi 4, fitness `eegscore3.py`. *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Seguito di [`../2026-12-03-evolutivo-eeg-giro2`](../2026-12-03-evolutivo-eeg-giro2/README.md).

## Impostazione

- Come il giro 2 (16³, 4.000 cicli, λ con il metodo corretto, 8 generazioni da 12),
  più due geni: `threshold_rule` (moltiplicativa/additiva) e `threshold_step`
  (0,02–2, scala log).
- Generazione 0: le 5 migliori del giro 2, ciascuna in versione moltiplicativa e
  additiva (passo 0,3), più 2 casuali.

## Primo tentativo, scartato: un altro "imbroglio" della fitness

Con la fitness v2, alla generazione 2 è comparsa una rete con fitness **0,947**
(guadagno 5,39, pendenza 3,65, inibizione 62%, refrattario 5,0, soglia additiva con
passo 0,088, Kandel e retrodiffusione; `candidata_scartata_0947.json`). Non è un EEG
(`candidata_scartata_0947.png`):

- l'attività **alterna alta e bassa a ogni ciclo** (periodo 2, potenza a 0,5 cicli⁻¹),
  fuori dalla banda del fit (fino a 0,3), quindi invisibile alla fitness;
- in più c'è una **lenta discesa** iniziale (da 25% a 19% in 1.500 cicli). Senza
  togliere il trend, questa dava β = 1,01, cioè un finto 1/f;
- λ = −0,01, quindi un ciclo periodico, ma il cancello (largo 0,1) lo lasciava passare.

Il run è stato fermato e rilanciato da capo con la fitness v3.

## Fitness v3 (`eegscore3.py`)

Rispetto alla v2:
- **trend lineare tolto** prima dello spettro;
- **picco cercato su tutta la banda** fino a 0,5 cicli⁻¹, estrapolando il fondo;
- **penalità moltiplicativa per la potenza sopra 0,3 cicli⁻¹** (alternanze ciclo per
  ciclo): 1 fino al 15% della potenza totale, poi cala come una gaussiana (larghezza
  0,1);
- **cancello del caos più severo sotto**: 1 per λ tra 0,02 e 0,2; sotto 0,02 cala con
  larghezza 0,02 (λ = 0 vale 0,37, λ = −0,01 vale 0,11); sopra 0,2 con larghezza 0,1.

Una penalità sulla deriva delle medie è stata provata e tolta: un vero segnale 1/f ha
per natura medie che vagano (sui sintetici con β = 2 la deriva arriva a 2,6 deviazioni
standard), quindi colpiva proprio i segnali giusti.

Verifica: gli EEG sintetici (β 1–2 più un ritmo con inviluppo variabile) prendono
0,74–1, il rumore bianco 0, la candidata da 0,947 prende 0.
Riapplicata alle reti dei giri precedenti: le varianti additive del test mirato prendono
0, perché il 67–71% della loro potenza è sopra 0,3 cicli⁻¹. Il loro "β sbloccato" era
in gran parte un artefatto.

## Risultati

- 82 valutazioni. Il migliore resta **0,550** in tutte le 8 generazioni: sono le stesse
  reti moltiplicative del giro 2 (guadagno 6, pendenza 3,3, inibizione 65%, refrattario
  2,6; oppure guadagno 3,6, pendenza 2,2–2,7, inibizione 42%, refrattario 4,3–4,9), con
  β tra −1,1 e −1,8.
- Le reti additive (30 valutate) arrivano al massimo a 0,545 (β −0,25, λ +0,06). 22 reti
  su 82 sono escluse per alternanza ciclo per ciclo, 18 per congelamento, 3 per caos
  fuori intervallo.

## Conclusione dei tre giri

Con una fitness onesta, **nessuna combinazione dei parametri attuali produce uno spettro
1/f con β ≥ 1** nell'attività globale di una rete 16³. Il limite pratico è 0,55: ritmo,
entropia e burst sono già "da EEG", ma mancano le fluttuazioni lente. Probabilmente il
limite è nel **modello**, non nei parametri:

- tutto avviene su scale di 1–5 cicli: ritardi di 1 ciclo, soglie con costante
  `refractory`. Non c'è nessun processo lento, mentre nel cervello ci sono costanti di
  membrana e sinaptiche, adattamento lento e molte scale spaziali;
- l'attività globale media 4.096 neuroni e le fluttuazioni indipendenti si cancellano;
- la regola moltiplicativa inchioda l'attività media di ogni neurone; quella additiva
  libera le fluttuazioni ma porta ad alternanze di periodo 2 (risposta istantanea e
  ritardo di 1 ciclo).

## Proposte (richiedono modifiche al modello)

1. **Membrana con memoria** (integrazione con perdita):
   `y(t) = (1 − α) · y(t−1) + α · σ(...)`. Filtra le alternanze rapide e aggiunge
   potenza lenta, come la costante di tempo della membrana reale.
2. **Adattamento lento**: una seconda soglia con costante di tempo lunga (centinaia di
   cicli), sul modello delle correnti di adattamento dei neuroni.
3. **Eterogeneità**: refrattario e guadagno diversi da neurone a neurone, invece di
   uguali per tutti.
4. **Segnale "a elettrodo"**: misurare la media di un sotto-volume invece che di tutta la
   rete, più simile a un EEG reale che registra una regione. Poi provare reti più grandi
   (32³).

Le proposte sono descritte in dettaglio in
[`../../proposte/2026-12-03-processi-lenti.md`](../../proposte/2026-12-03-processi-lenti.md).
