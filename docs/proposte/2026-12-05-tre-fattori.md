# Proposta: imparare dagli errori senza back-propagation, la regola a tre fattori (5 dicembre 2026)

Nata da una domanda di Daniele dopo la [baseline 2](../esperimenti/README.md#la-baseline-2-5-dicembre-2026):
come fa una rete non supervisionata, ottenuta con un algoritmo genetico, a imparare per
tentativi ed errori, come la stazione eretta (a furia di cadute), l'intonazione (a furia di
stonature) o la somma di due numeri binari? La back-propagation sembra indispensabile.

Stato: **proposta**, nulla è ancora nel modello.

## L'idea in breve

1. **Il cervello quasi certamente non fa back-propagation.** Servirebbe che ogni sinapsi
   conoscesse i pesi a valle e ricevesse un errore preciso che torna indietro strato per
   strato; nei neuroni reali non c'è un canale così.
2. **Il meccanismo plausibile è la regola a tre fattori.**
   - Primo e secondo fattore, Hebb: una sinapsi tra due neuroni attivi insieme si
     "marca" (traccia di eleggibilità, che svanisce in pochi cicli o secondi).
   - Terzo fattore: un segnale **globale** di esito, cioè un neuromodulatore come la
     dopamina ("è andata meglio o peggio del previsto?"). Arriva a tutti i neuroni allo
     stesso modo: non serve sapere chi ha sbagliato.
   - Le sinapsi marcate si rinforzano se l'esito è migliore del previsto e si indeboliscono
     se è peggiore.
   - Serve **variabilità**: la rete deve provare cose leggermente diverse. L'esempio più
     studiato è il canto degli uccelli: un nucleo aggiunge rumore alla voce, la dopamina
     premia le note venute più intonate, e le sinapsi attive in quel momento si
     rinforzano.
   - In media questo segue lo stesso gradiente della back-propagation, solo più
     lentamente (molti più tentativi), e senza dover sapere chi ha sbagliato.
3. **Il GA non insegna il compito: progetta chi impara.** Come l'evoluzione, che non ha
   scritto nel DNA come si sta in piedi ma ha fornito una rete con le regole di plasticità
   giuste, la dopamina e un corpo che cade. Il GA cerca i parametri della regola, la
   struttura (dove arrivano gli ingressi, dove si legge l'uscita) e il punto di lavoro.
   L'apprendimento avviene poi durante la "vita" della rete.

## Dove siamo

- Oggi nei test **la rete non impara nulla**: è fissa, e solo il lettore finale viene
  addestrato con una regressione (reservoir computing, come nel cervelletto). Le prove
  11–19 misurano quindi quanta memoria e quanto calcolo la rete **mette a disposizione**,
  non quanto sa imparare.
- Le tre leggi di plasticità del modello ([`model.md`](../model.md) §4) sono tutte
  non supervisionate:
  - Hebb (attivo nelle configurazioni di riferimento);
  - Kandel (facilitazione tra sinapsi vicine);
  - retrodiffusione: un fattore "ormonale" che si diffonde nello spazio e rinforza le
    sinapsi afferenti. È quasi un neuromodulatore, ma lo rilascia l'attività stessa, non
    l'esito.
- Il punto di lavoro trovato nelle prove 18–19 (g ≈ 3,9, inh ≈ 0,62, α 1, al bordo del
  caos, MC fino a ~35) è quello in cui la rete ha più memoria: un buon punto di partenza
  per una rete che deve imparare.

## La modifica

Una quarta legge, `plasticity.reward`, disattivata per default (con `enabled = false` il
modello resta identico bit per bit).

### Traccia di eleggibilità (per sinapsi)

Variante A, covarianza (Hebb centrato, che non deriva da solo):

```
e[a, i](t) = (1 − 1/τ_e) · e[a, i](t−1) + (p[a, i](t) − p̄[a, i]) · (y(i, t) − ȳ(i))
```

Variante B, perturbazione del nodo (stimatore del gradiente, più rumorosa ma più esatta):

```
y(i, t) = σ(...) + ξ(i, t),   ξ ~ N(0, σ_ξ²)       (rumore di esplorazione)
e[a, i](t) = (1 − 1/τ_e) · e[a, i](t−1) + p[a, i](t) · ξ(i, t)
```

`p̄` e `ȳ` sono medie mobili lente (τ di qualche centinaio di cicli). Con la variante B il
rumore ξ è la "stonatura" voluta, come nel canto degli uccelli.

### Terzo fattore (globale)

```
Δw[a, i] = η_R · (R(t) − R̄(t)) · e[a, i](t) · sgn(w[a, i])    (poi clip e preserve_sign, §4)
R̄(t)     = (1 − 1/τ_R) · R̄(t−1) + (1/τ_R) · R(t)
```

- `R(t)` è il premio, fornito dall'esterno ciclo per ciclo come oggi la corrente esterna
  (`sim.reward = ...`), oppure solo a fine prova (premio ritardato: per questo serve la
  traccia).
- `R − R̄` è l'errore di previsione del premio, il ruolo della dopamina: conta solo
  andare **meglio o peggio del solito**.
- Variante spaziale (dopo): il premio modula il fattore della retrodiffusione invece di
  agire ovunque, come un neuromodulatore rilasciato in una zona.

### Parametri

| chiave | simbolo | default | note |
|---|---|---|---|
| `plasticity.reward.enabled` | | `false` | |
| `plasticity.reward.rule` | | `"covarianza"` | oppure `"perturbazione"` |
| `plasticity.reward.rate` | η_R | da tarare | |
| `plasticity.reward.trace_tau` | τ_e | 20 cicli | durata della marcatura |
| `plasticity.reward.baseline_tau` | τ_R | 200 cicli | media del premio |
| `plasticity.reward.noise` | σ_ξ | 0,02 | solo variante B |

Costo: una traccia per sinapsi, cioè un array come `w` (K × N), più una moltiplicazione
per ciclo. In Numba stimato poco sopra il costo di Hebb; da misurare.

## Gli esperimenti, a passi

L'uscita si legge da un **gruppo fisso di neuroni** (attività media), senza lettore
addestrato: se la rete fa il compito, l'ha imparato nei pesi.

1. **Seguire un bersaglio** (il "tono"): l'attività del gruppo d'uscita deve seguire una
   curva lenta che sale e scende. Premio: `R = −(z − f)²`. Domande:
   - l'errore cala durante la vita della rete?
   - controlli: stesso run con premio **rimescolato** (l'errore non deve calare) e con
     η_R = 0;
   - la rete resta al bordo del caos (λ sotto carico), o l'apprendimento la spinge verso
     l'ordine o il caos?
2. **Compito discreto con premio ritardato**: XOR o somma di due bit con riporto,
   presentati come impulsi su due gruppi d'ingresso. Il premio arriva solo a fine prova.
   Serve la traccia di eleggibilità.
3. **GA sulla capacità di imparare**: i geni sono η_R, τ_e, τ_R, σ_ξ, la variante, più
   guadagno e inibizione, ma mai i pesi. La fitness è quanto velocemente la rete impara un
   compito **nuovo**, mai visto nel GA (media − deviazione standard su più semi).
4. **Un corpo**: un pendolo inverso simulato da tenere in equilibrio (la versione minima
   della stazione eretta). L'ingresso è angolo e velocità, l'uscita è la forza, e il
   premio è il tempo in piedi. Si impara a furia di cadute.

## Rischi

- **Lentezza**: i metodi a premio globale scalano male con il numero di sinapsi
  (stimatore rumoroso). Si parte a 16³ con compiti piccoli.
- **Deriva**: senza centratura Hebb fa crescere i pesi da solo; la variante A e la
  dimenticanza servono a questo. Il controllo con premio rimescolato lo verifica.
- **Interazione con Hebb e retrodiffusione**: nei primi test vanno spente, per vedere
  l'effetto della sola regola a tre fattori.
- **Instabilità della dinamica**: cambiare i pesi può portare la rete fuori dal bordo del
  caos; λ va misurato durante l'apprendimento.

## Rapporto con le altre proposte

La strada è indipendente da quella dell'EEG (sincronia, ritardi di conduzione della
[proposta bRain](2017-bRain.md)): una riguarda **come la rete impara**, l'altra **che
attività globale genera**. Si possono fare in qualsiasi ordine. L'idea "ecologia / prede
ed energia" di bRain è di fatto un ambiente con premio, e userebbe questa regola.

## Riferimenti

- I. R. Fiete, H. S. Seung (2006), *Gradient learning in spiking neural networks by
  dynamic perturbation of conductances*, Physical Review Letters: perturbazione del nodo,
  modello del canto degli uccelli.
- E. M. Izhikevich (2007), *Solving the distal reward problem through linkage of STDP and
  dopamine signaling*, Cerebral Cortex: traccia di eleggibilità e premio ritardato.
- G. M. Hoerzer, R. Legenstein, W. Maass (2014), *Emergence of complex computational
  structures from chaotic neural networks through reward-modulated Hebbian learning*,
  Cerebral Cortex: la stessa idea su reti ricorrenti tipo reservoir.
- N. Frémaux, W. Gerstner (2016), *Neuromodulated spike-timing-dependent plasticity, and
  theory of three-factor learning rules*, Frontiers in Neural Circuits: rassegna.
- T. Miconi (2017), *Biologically plausible learning in recurrent neural networks
  reproduces neural dynamics observed during cognitive tasks*, eLife.
- E. Najarro, S. Risi (2020), *Meta-learning through Hebbian plasticity in random
  networks*, NeurIPS: regole hebbiane evolute con un GA, pesi iniziali casuali, agenti che
  imparano a camminare durante la vita.
