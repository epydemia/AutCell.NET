# Proposta: processi lenti nel modello (3 dicembre 2026)

Stato: la modifica 1 (membrana con memoria) è **implementata**, sul potenziale di membrana
invece che sull'uscita: vedi [`../membrana.md`](../membrana.md). Ha portato l'1/f
(β 1,3–1,8, stati up/down), ma in una zona di parametri stretta e fragile rispetto al
seme casuale ([sintesi](../esperimenti/README.md#dopo-la-baseline-la-membrana-con-memoria)).
Le modifiche 2–4 sono ancora proposte, e sono candidate ad allargare quella zona. Nasce dai tre giri evolutivi del 2–3 dicembre
([griglia](../esperimenti/2026-12-02-sweep-griglia/README.md),
[giro 1](../esperimenti/2026-12-02-evolutivo-eeg/README.md),
[giro 2](../esperimenti/2026-12-03-evolutivo-eeg-giro2/README.md),
[giro 3](../esperimenti/2026-12-03-evolutivo-eeg-giro3/README.md)).

## Il problema

L'obiettivo è un'attività globale che somigli a un EEG umano: spettro con andamento
1/f^β (β tra 1 e 2), un ritmo dominante con ampiezza variabile, caos debole
(λ di poco sopra 0). Con una fitness onesta (v3) il massimo raggiunto è **0,55**: ritmo,
entropia spettrale e burst sono già da EEG, ma **β resta negativo** (da −1,1 a −1,8),
cioè manca potenza alle frequenze lente.

Diagnosi:

1. **Nessuna scala di tempo lunga.** I ritardi sono di 1 ciclo per livello, la soglia
   si assesta con costante `refractory` (2–5 cicli) e l'uscita del neurone è istantanea:
   `y(t) = σ((g·Σw·u − θ)/s)`. Nel cervello le costanti di membrana, sinaptiche e di
   adattamento vanno da millisecondi a secondi.
2. **La soglia moltiplicativa è un termostato rapido**: porta l'attività media di ogni
   neurone a `0,9 / refractory` e schiaccia le fluttuazioni lente.
3. **La soglia additiva libera le fluttuazioni ma crea alternanze di periodo 2**
   (risposta istantanea più ritardo di 1 ciclo): il 67–71% della potenza finisce sopra
   0,3 cicli⁻¹.
4. **L'attività globale media tutti i neuroni**, e le fluttuazioni indipendenti si
   cancellano.

## Modifiche proposte, in ordine di priorità

### 1. Membrana con memoria (integrazione con perdita)

> Implementata in forma diversa da quella scritta qui sotto: il filtro è sul potenziale
> `V` (prima della sigmoide), come nel modello biologico, non sull'uscita `y`. Dettagli
> in [`../membrana.md`](../membrana.md).

```
y(t) = (1 − α) · y(t−1) + α · σ((g·Σw·u − θ) / s)
```

- Nuovo parametro `neuron.membrane_alpha` in (0, 1]; **1 = comportamento attuale**, così
  le configurazioni e i test esistenti non cambiano.
- Costante di tempo della membrana: τ ≈ 1/α cicli (α = 0,2 → circa 5 cicli).
- Dove: in `dynamics.activation`, prendendo `y(t−1)` dal buffer `buf` della
  simulazione (riga `(t−1) % len(buf)`); serve passare il valore precedente in
  `simulation.step`.
- Effetti attesi: filtro passa-basso del primo ordine su ogni neurone, che **sopprime le
  alternanze ciclo per ciclo** e aggiunge potenza sotto ~α/2π cicli⁻¹. Insieme alla
  soglia additiva potrebbe dare fluttuazioni lente senza periodo 2.
- Interazioni da verificare: soglia e plasticità (Hebb, Kandel) vedono la `y` filtrata;
  la modalità frequenza usa `active_count`, che va ricontrollato; il metodo di Lyapunov
  corretto deve includere lo stato precedente (è già in `buf`).
- Test: α = 1 riproduce esattamente la dinamica attuale (stesso seme, stesso output);
  con ingresso costante `y` converge a σ(·) con la costante di tempo attesa; α fuori da
  (0, 1] dà errore di configurazione.

### 2. Adattamento lento

Una seconda soglia `θ_slow` con costante di tempo lunga (`neuron.adapt_tau`, centinaia
di cicli) e peso `neuron.adapt_gain`, sommata a θ nel calcolo dell'attivazione: modello
delle correnti di adattamento (es. correnti di potassio calcio-dipendenti). Default
`adapt_gain = 0` = disattivata.

### 3. Eterogeneità

`refractory`, `gain` e (con la modifica 1) `membrane_alpha` estratti per neurone da una
distribuzione (es. log-normale con dispersione configurabile) invece che uguali per
tutti. Neuroni con costanti diverse sommano spettri con frequenze di taglio diverse, un
meccanismo noto per generare 1/f.

### 4. Segnale "a elettrodo" e reti più grandi

Misurare la media di un sotto-volume (es. una sfera di raggio 4–6 neuroni) invece che
di tutta la rete, come un EEG che registra una regione. Poi provare reti 32³ o più.
Questa parte non richiede modifiche al modello, solo all'analisi: viene provata per
prima, prima di implementare le modifiche 1–3.

## Come valutare

Stesso protocollo dei giri precedenti: algoritmo genetico con la fitness v4
(`../esperimenti/2026-12-03-fitness-v4/eegscore4.py`; la v3 scambiava le gobbe per
1/f), i nuovi parametri come geni, **ogni individuo valutato su 3–4 semi casuali**, e
**controllo visivo della traccia e dello spettro del vincitore** prima di considerarlo
valido (ogni fitness finora è stata aggirata almeno una volta).
