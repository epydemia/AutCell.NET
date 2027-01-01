# AutCell — specifica del modello

Questo documento definisce il modello implementato dal pacchetto `autcell`.
Riprende il **concept** di `Legacy/OriginalQB/AUTC6.BAS` (QuickBASIC 4.5, 1990–2002) ma non
ne è un port fedele: le formule sono riscritte in unità reali, i difetti trovati
nel listato sono corretti e ogni scelta è un parametro di configurazione.

Notazione: `i` indica un neurone (una cella della griglia 3D), `a` una sinapsi
afferente, `t` il ciclo. Tutte le grandezze sono `float32`.

Il modello cambia quando gli esperimenti mostrano un limite. Ogni modifica è
opzionale, ha un default che riproduce il comportamento precedente ed è descritta
insieme al suo motivo; la cronologia è in §10. Le modifiche ancora da fare sono in
[`proposte/`](proposte/).

### Il modello in breve (9 dicembre 2026)

Un cubo di neuroni a tasso, ciascuno collegato al suo intorno e, se richiesto, a pochi neuroni
lontani. Tutto quello che va oltre il nucleo dell'originale si accende da configurazione.

| parte | che cosa fa | sezione | config | default |
|---|---|---|---|---|
| topologia | intorno cubico di raggio `levels`, bordi periodici o aperti | §1 | `grid` | — |
| connessioni lontane | M sinapsi rade a distanza 4–7, uguali per tutti o diverse per ogni neurone | §1.1 | `grid.long_range`, `long_mode` | spente |
| ritardi | un ciclo per livello, eterogenei per sinapsi | §2 | `grid.delays`, `delay_jitter` | per livello |
| neurone | ingresso, membrana con perdita (α anche per neurone), sigmoide | §3.1–3.2 | `neuron` | membrana senza memoria |
| soglia adattiva | moltiplicativa (η, λ) o additiva | §3.3 | `neuron.threshold_*` | moltiplicativa |
| apoptosi | muore chi resta spento | §3.4 | `apoptosis` | 50 cicli |
| corrente esterna | gli stimoli dei compiti | §3.5 | `Simulation.ext` | — |
| rumore intrinseco | gaussiano o a impulsi, stesso su tutti i backend | §3.6 | `neuron.noise_sigma` | spento |
| sinapsi lente NMDA | corrente lenta eccitatoria aperta dal potenziale | §3.7 | `synapse.nmda` | spente |
| Rall semplificato | attenuazione dendritica fissa per sinapsi, base^(−generazione) | §3.8 | `synapse.rall_base` | spento (1) |
| Hebb | con dimenticanza | §4.1 | `plasticity.hebb` | acceso |
| Kandel, retrodiffusione | leggi dell'originale | §4.2–4.3 | `plasticity.kandel`, `retro` | spente |
| plasticità a breve termine | facilitazione e depressione di Tsodyks e Markram | §4.4 | `synapse.stp` | spenta |
| normalizzazione | afferenze riscalate a un totale fisso | §4.5 | `plasticity.normalize` | spenta |
| tre fattori | traccia di eleggibilità × neuromodulatore globale | §4.6 | `plasticity.three_factor` | spenta |
| Hebb temporale | prima il pre, poi il post | §4.7 | `plasticity.temporal` | spento |
| uscita plastica | unità d'uscita fuori dal cubo, pesi a tre fattori (perturbazione dei nodi); negli script anche la regola delta con insegnante dal premio (prova 63) e la proiezione contro la dimenticanza (prova 65) | §4.8 | `autcell.output_layer.RewardOutput` (non in TOML) | non usata |
| inizializzazione | pesi casuali, segno per neurone (Dale) | §5 | `init` | — |
| tipi di neurone | popolazioni (lastre, a caso, gradiente, interneuroni) con parametri propri | §5.1 | `[[populations]]` | una sola |
| misure | attività, Lyapunov, compiti e lettore, rapporto di ramificazione m | §7 | — | — |

Con tutti i default la simulazione è quella della baseline 4 (prima di popolazioni, rumore e
plasticità nuove). Le reti di riferimento sono in `configs/baseline5.toml`,
`configs/baseline6.toml` e `configs/baseline7.toml` (due popolazioni, §5.1; la 7 è la 6 con la
normalizzazione §4.5 e il guadagno ricorrente × 1,12). Quali backend supportano che cosa è nella
tabella di §6.1.

---

## 1. Topologia

- Griglia `n0 × n1 × n2` (l'originale usava solo cubi `N³`, con N da 3 a 10).
- Bordi **periodici** (toro 3D, come l'originale) oppure **aperti** (le celle
  fuori dalla griglia non esistono e contribuiscono 0).
- Intorno di raggio `lv` (detto anche "livelli"): tutti gli offset
  `d ∈ {−lv … lv}³ \ {0}`, quindi `K = (2·lv+1)³ − 1` sinapsi afferenti per neurone
  (26, 124, 342 per `lv` = 1, 2, 3).
- Gli offset sono enumerati in **ordine lessicografico** `(d0, d1, d2)`, come
  nell'originale. Ne segue una proprietà utile: l'offset opposto di `a` è
  `K − 1 − a`.
- **Livello** della sinapsi `a`: distanza di Chebyshev `ℓ_a = max(|d0|, |d1|, |d2|)`,
  da 1 a `lv` (gli "strati di cipolla" della documentazione originale).

Pesi: `w[a, i]` è il peso della sinapsi dal neurone `i + d_a` (presinaptico) al
neurone `i` (postsinaptico), con valori in `[−1, 1]`.

> Originale: `w(i,j,k,a)` interi in ±10000; `wlw`/`wl` (tabelle dei livelli,
> identiche per tutti i neuroni) qui diventano il vettore `ℓ_a`.

### 1.1 Connessioni lontane (`grid.long_range`, 6 dicembre 2026)

Oltre all'intorno locale, ogni neurone può ricevere `M = grid.long_range` sinapsi da
presinaptici lontani, a distanza di Chebyshev tra `long_min` e `long_max` (oltre
l'intorno: `long_min > lv`). Gli offset sono **gli stessi per tutti i neuroni**, scelti
a caso una volta sola (`long_seed`): così le sinapsi lontane sono offset in più in coda
a quelli locali (`K = K_locale + M`) e tutto il resto del modello e dei backend resta
uguale. Il **ritardo** di una sinapsi lontana è la sua distanza (`long_delays =
"distance"`, un ciclo per livello come nell'intorno) oppure 1 (`"unit"`, il controllo:
stesse sinapsi, senza ritardo). Il buffer dei ritardi ha `ritardo massimo + 1` slot.

I pesi iniziali delle sinapsi lontane seguono le stesse regole (`weight_mean`,
`weight_spread`, `inhibitory_fraction`, segno del presinaptico con `sign_mode =
"neuron"`), ma con un generatore separato: i pesi locali e il buffer iniziale sono
identici bit per bit a quelli della stessa rete senza connessioni lontane. Non è
compatibile con la legge di Kandel, che usa le sinapsi opposte dell'intorno.

Perché: nelle prove 23–24 un intorno denso più grande (2–3 livelli) produce ritmi propri ma
peggiora i compiti; nel cervello le connessioni sono dense vicino e rade lontano, con
ritardi lunghi (bRain, fase A punto 4).

**Per neurone** (`grid.long_mode = "per_neuron"`, 9 dicembre 2026). Con `"shared"` (default)
gli offset lontani sono gli stessi per tutti i neuroni: è una scelta di comodo che rende la rete
un reticolo regolare anche sulle lunghe distanze, e potrebbe essere la causa delle oscillazioni
collettive viste con M = 5 (prove 29 e 32). Con `"per_neuron"` ogni neurone sceglie i suoi
`long_range` presinaptici, distinti, a distanza di Chebyshev `long_min`–`long_max`, con
probabilità ∝ exp(−d / `long_lambda`) (`long_lambda` = 0, default: uniforme). È così nel cervello e
nella LSM (Maass 2002). La scelta usa il trucco di Gumbel, dal generatore `[long_seed, 0x10A7]`;
le sinapsi di ogni neurone sono in ordine di distanza, quindi `long_range` di una popolazione
(§5.1) tiene le più vicine. Il ritardo è la distanza di ogni sinapsi, più il jitter (§2), in
`Topology.delay_map`. Il presinaptico è un indice in `Topology.long_src` (M × griglia, −1 fuori
griglia con bordi aperti). `Topology.presyn` legge un campo al presinaptico di una sinapsi in
entrambi i modi. Backend: tutti (in JAX e MLX è la tabella dei presinaptici `G`). Passo M5 della
[proposta del 9 dicembre](proposte/2026-12-09-modello-completo.md).

---

## 2. Ritardi assonali

Il segnale impiega **un ciclo per livello** a raggiungere il neurone
postsinaptico. L'attività presinaptica vista dalla sinapsi `a` al ciclo `t` è

```
p[a, i](t) = y(i + d_a, t − ℓ_a)
```

L'implementazione tiene un buffer circolare `buf[lv+1, n0, n1, n2]` delle ultime
`lv+1` attività; `y(t)` viene scritta nello slot `t mod (lv+1)`, e i ritardi da 1 a
`lv` leggono gli altri slot.

Poiché `ℓ_a ≥ 1`, nessun neurone legge un valore calcolato nello stesso ciclo:
l'aggiornamento è **sincrono** e completamente parallelo.

**Ritardi eterogenei** (`grid.delay_jitter = J`, 6 dicembre 2026): ogni sinapsi di ogni
neurone ha un ritardo proprio, `ritardo di base + δ[a, i]` con `δ` intero a caso in
`[0, J]`, fisso per tutto il run (`grid.delay_seed`). Così i ritardi non sono più uguali
per tutte le sinapsi dello stesso livello: un modo di rompere la regolarità "a orologio"
dei ritmi della prova 23 e di dare alla rete linee di ritardo di lunghezze diverse. Con
`J = 0` (default) il modello è identico all'originale. Supportato da NumPy, Numba e MLX
(non da `BatchSimulation`).

> Originale: `sp(t(li), …)` con i puntatori `t()` ruotati da `sequenza`. Le regole
> di plasticità leggevano invece gli slot fisici `sp(li, …)`, quindi con un ritardo
> che cambiava ciclicamente (difetto). Qui **tutte** le regole usano `p[a, i](t)`.

---

## 3. Attivazione

### 3.1 Ingresso efficace

- Modalità **ampiezza** (`mode = "amplitude"`, originale `r2$ = "a"`):
  `u[a, i] = p[a, i]`
- Modalità **frequenza** (`mode = "frequency"`, originale `r2$ = "f"`): il
  presinaptico emette un segnale oscillante, la cui frequenza cresce con la sua
  attività e con il numero di cicli consecutivi in cui è stato attivo:

  ```
  u[a, i] = p[a, i] · cos(2π · p[a, i] · c(i + d_a) + ℓ_a · φ),   φ = 2π / lv
  ```

  `c(j)` conta i cicli consecutivi in cui `y(j) > fm_active_level` (default 0,1),
  valore al ciclo precedente.

### 3.2 Risposta

```
net(i)  = g · Σ_a w[a, i] · u[a, i]
V(i, t) = (1 − α_m) · V(i, t−1) + α_m · net(i, t)
y(i)    = σ((V(i) − θ(i)) / s),     σ(z) = 1 / (1 + e^(−z))
```

- `g` = guadagno (`gain`, originale `sga`, 1–10);
- `s` = pendenza della sigmoide (`slope`, originale `ar`, 1 ripida … 8 dolce);
- `α_m` = `membrane_alpha` in (0, 1]: **membrana con memoria** (integratore con
  perdita). `V` è il potenziale di membrana; con `α_m = 1` (default) `V = net` e il
  neurone risponde istantaneamente, come nell'originale. Con `α_m < 1` il potenziale
  si carica e si scarica con costante di tempo `τ_m ≈ 1/α_m` cicli: è un filtro
  passa-basso del primo ordine sull'ingresso. Un ingresso che alterna a ogni ciclo
  viene attenuato di `α_m / (2 − α_m)` (0,11 con `α_m = 0,2`);
- i neuroni morti hanno `y = 0` e `V = 0`.

> Originale: `nt = sga · Σ w·u / 1e8` (pesi e attività in unità 10⁴) e
> `θ = s(0)/100`: stessa formula in unità reali.

**Perché la membrana con memoria** (aggiunta il 3 dicembre 2026). Nell'originale
tutto avviene su scale di 1–5 cicli: ritardi di un ciclo per livello, soglia con
costante `refractory`, uscita istantanea. Gli esperimenti della baseline hanno
trovato reti vive e debolmente caotiche, ma nessuna con lo spettro di un EEG: la
potenza calava verso le frequenze lente (β tra −1 e −2) invece di crescere (β tra
1 e 2), e appena si allentava la soglia le reti alternavano alto/basso a ogni
ciclo. Senza un processo lento una rete non può produrre fluttuazioni lente. La
membrana con perdita è il processo lento più semplice e più fedele alla biologia:
la membrana di un neurone è un circuito RC con `τ_m` di 10–30 ms, e la formula è
l'integrazione di Eulero di quel circuito con `α_m = Δt / τ_m`. Il filtro è sul
potenziale `V`, prima della sigmoide, e non sull'uscita `y`, come nei modelli a
frequenza di scarica (Wilson–Cowan): la sigmoide resta la curva frequenza–corrente,
la soglia resta il meccanismo di refrattarietà, l'apoptosi guarda la corrente
ricevuta. Con `α_m ≈ 0,3` (`τ_m` ≈ 3 cicli) e un guadagno 3–5 volte più alto le reti
hanno per la prima volta un fondo 1/f con β 1,3–1,8, caos debole e stati up/down.
Paralleli biologici e scale di tempo in [`membrana.md`](membrana.md), risultati in
[`esperimenti/README.md`](esperimenti/README.md).

### 3.3 Soglia adattativa (refrattarietà)

Regola **moltiplicativa** dell'originale (default, `threshold_rule = "multiplicative"`):

```
θ ← max(θ_min, θ · (1 + y / y_spike − 1 / pr))
```

con `y_spike = 0,9` (lo "spike ≥ 90%" dell'originale) e `pr` = periodo
refrattario in cicli. La soglia sale dopo un'attività alta e decade con costante
di tempo `pr`. La regola è **omeostatica**: `θ` è stazionaria quando
`y = y_spike / pr`, quindi tende a portare l'attività media del neurone verso
quel valore (0,3 con `pr = 3`).

`θ_min` (default 10⁻³) corregge un difetto dell'originale: con l'arrotondamento a
interi la soglia poteva arrivare a 0 e restarci per sempre.

**La soglia come memoria.** In logaritmo la regola è
`log θ ← log θ + log(1 + y / y_spike − 1 / pr)`: a ogni ciclo `log θ` somma di quanto
l'attività è stata sopra o sotto il riferimento `y_spike / pr`. Non c'è una perdita
propria (il richiamo viene solo dal fatto che una θ più alta abbassa y), quindi è quasi
un **integratore** dell'attività passata del neurone. Nella prova 20 un lettore lineare
sulle sole soglie decodifica la memoria lunga (centinaia di cicli) quanto un lettore
sull'attività. Due parametri (dicembre 2026, esperimento 22) permettono di manipolarla:

```
θ ← θ · (1 + η · (y / y_spike − 1 / pr))                 threshold_rate η (default 1)
log θ ← log θ − λ · (log θ − log θ₀)                      threshold_leak λ (default 0)
```

η è la velocità dell'integratore; λ è una perdita che riporta la soglia verso `θ₀` e
le fa dimenticare il passato in circa `1/λ` cicli. Con i default il risultato è
identico bit per bit alla regola originale; valgono solo con la regola moltiplicativa,
e λ > 0 richiede `θ₀ > 0`.

L'esperimento 22 ha mostrato che la soglia è **uno dei due** magazzini della memoria lunga:
se la si fa dimenticare (λ 1/20) la memoria la tengono i pesi di Hebb (§4), e solo
togliendo entrambi la memoria su centinaia di cicli sparisce. η 2 porta le reti al caos;
η 0,5 tiene la memoria breve e allunga quella lunga.

Alternativa **additiva** (`threshold_rule = "additive"`):
`θ ← θ + α·y − (θ − θ₀) / pr`, che rilassa verso `θ₀` invece di imporre
un'attività media. È stata aggiunta perché la regola moltiplicativa è un termostato
rapido che schiaccia le fluttuazioni lente. Negli esperimenti (giro 3) libera sì le
fluttuazioni, ma con la risposta istantanea crea alternanze di periodo 2 (67–71%
della potenza sopra 0,3 cicli⁻¹); con la membrana con memoria l'algoritmo genetico
ha comunque preferito la regola moltiplicativa.

Valore iniziale: `θ₀ = 0,1` (originale `s(0) = 10`).

### 3.4 Apoptosi

Un neurone che per `cla` cicli consecutivi ha **ingresso quasi nullo**
(`|V| < net_level`, default 1; `V = net` senza memoria di membrana) e **soglia quasi nulla** (`θ < theta_level`,
default 0,02) muore: da quel momento emette 0, non si aggiorna e le sue sinapsi
afferenti restano congelate. `cla = 0` disattiva l'apoptosi.

> Originale: `s(1)` contatore, `-1` = morto; condizioni `ABS(nt) < 1 AND
> ABS(s(0)) < 2`. Il neurone morto però non veniva azzerato e continuava a
> "emettere" le sue ultime `lv+1` attività in modo periodico (difetto).

### 3.5 Corrente esterna (stimoli)

Un ingresso esterno è una corrente `I_ext(i, t)` sommata all'ingresso sinaptico, prima
della membrana:

```
net(i, t) = g · Σ_a w[a, i] · u[a, i] + I_ext(i, t)
```

Nel codice è `Simulation.ext`: `None` (nessuno stimolo, default) oppure un array con la
forma della griglia, usato al ciclo successivo e impostato da chi usa la simulazione,
ciclo per ciclo. Non fa parte dello stato e non viene salvato nei checkpoint. Lo usa ad
esempio la misura di memory capacity (`autcell/analysis/memory.py`).

> Originale (.NET 2015): stimoli esterni su un layer, da file CSV, con pulsazione 5 ON /
> 5 OFF e ampiezza 10.

### 3.6 Rumore di fondo intrinseco (`neuron.noise_sigma`, 9 dicembre 2026)

Un termine casuale indipendente per neurone e per ciclo, sommato a `net` insieme alla corrente
esterna:

```
net(i, t) = g · Σ_a w[a, i] · u[a, i] + I_ext(i, t) + σ_n · ξ(i, t)
```

- `noise = "gauss"` (default): `ξ` gaussiano standard;
- `noise = "poisson"`: `σ_n · ξ` vale `σ_n` con probabilità `noise_rate` per ciclo e 0 altrimenti
  (impulsi sinaptici casuali).

`noise_sigma = 0` (default) spegne il rumore, e la simulazione resta identica bit per bit.

**Perché.** La baseline 5 senza ingresso si congela a un punto fisso (prova 36). Nel cervello un
ingresso sinaptico casuale arriva sempre, e la sua forza decide il regime: raffiche, riverberante
o irregolare (Zierenberg e colleghi 2018). Il regime riverberante (m ≈ 0,98–0,995, §7.4) è quello
della corteccia a riposo (Wilting e Priesemann 2019).

**Generatore a contatore** (`autcell/noise.py`). Il numero del neurone `i` al ciclo `t` è un hash
a 32 bit di (`init.seed`, `t`, `i`): tre passaggi dell'hash `lowbias32`, poi Box–Muller su due
uniformi a 24 bit (indici 2i e 2i+1). Non c'è stato del generatore, quindi:
- la ripresa da checkpoint è esatta;
- lo stesso codice gira con NumPy e JAX e dà gli stessi interi. Il rumore di Poisson è identico
  bit per bit; quello gaussiano differisce al massimo di 5·10⁻⁷ fra NumPy e JAX, per i float32
  di `log` e `cos`.

Backend: NumPy, Numba e MLX (rete singola) lo ricevono come parte della corrente esterna
(`Simulation._ext`); JAX (`BatchSimulation`) lo genera sulla GPU dentro il ciclo, con seme e σ
per rete. `mlx_batch` non lo supporta ancora.

### 3.7 Sinapsi lente NMDA (`synapse.nmda`, 9 dicembre 2026)

Una seconda componente dell'ingresso, lenta, alimentata dalla sola parte eccitatoria e aperta
dal potenziale del postsinaptico, come la corrente NMDA (Wang 2001):

```
e(i)  = g · Σ_{a: w > 0} w[a, i] · u[a, i]
s(i) ← s(i) + (e(i) − s(i)) · α_s
net(i) += ρ · σ((V_prec(i) − θ(i)) / pendenza) · s(i)
```

Il fattore σ usa il potenziale del ciclo prima: la corrente si apre solo nei neuroni già
depolarizzati, ed è questo che la rende non lineare e capace di bistabilità. Parametri: `nmda`
(default `false`, identico bit per bit), `nmda_fraction` ρ (0,2) e `nmda_alpha` α_s (0,05, cioè
~20 cicli). La corrente `s` è nello stato (`nmda`).

**Perché.** Nei modelli di Wang la memoria di lavoro poggia su questa corrente lenta. Da noi una
parte del ruolo la fa già α piccolo; va provata dopo M3 (plasticità a breve termine). Passo M8.
Backend: NumPy, Numba e JAX; MLX per ora la rifiuta.

### 3.8 Rall semplificato (`synapse.rall_base`, 31 dicembre 2026)

Idea di Francesco Biancheri (nota al documento sui neuroni frattali,
[`proposte/2026-12-28-neuroni-frattali.md`](proposte/2026-12-28-neuroni-frattali.md)): l'equazione
del cavo di Rall approssimata come ordine di grandezza, `base^livello`, con il livello = la
generazione del ramo dendritico su cui sta la sinapsi. Più il ramo è lontano dal soma, meno la
sinapsi pesa.

AutCell non ha dendriti con una forma. Ogni sinapsi riceve quindi una generazione a caso, fissa
per tutta la simulazione:

```
g[a, i] ∈ {1, …, G}  con probabilità 2^g / Σ_h 2^h     (i rami raddoppiano a ogni generazione)
f[a, i] = base^(−g) / E[base^(−g)]                    (media attesa 1)
net(i)  = g_i · Σ_a w[a, i] · f[a, i] · u[a, i] (+ I_ext)
```

- **Il fattore sta nella dinamica, non nei pesi.** Hebb e la normalizzazione (§4.5) lavorano su
  `w` come prima; il fattore moltiplica solo l'ingresso (e la parte eccitatoria delle sinapsi
  NMDA, §3.7). Così nessuna delle due lo cancella col tempo.
- **Media 1.** Senza riscalare, una base più alta abbasserebbe soltanto il guadagno ricorrente, che
  è già un gene del GA. Con la media fissa cambia solo la disomogeneità: poche sinapsi prossimali
  forti, molte distali deboli (con base 2 e G = 3: fattori 2,33, 1,17 e 0,58, quote 1/7, 2/7 e 4/7).
- **Perché non la distanza nell'intorno.** I "livelli" della griglia (§1) non sono rami: con
  `grid.levels` = 1 tutte le 26 sinapsi locali sono allo stesso livello, e un'attenuazione con la
  distanza toccherebbe solo le connessioni lontane.

Parametri: `rall_base` (default 1: nessun effetto, identico bit per bit), `rall_generations` G
(3), `rall_seed` (0; negli esperimenti uguale al seme della rete). Backend: NumPy e Numba; JAX e MLX
la rifiutano. Test in `tests/test_rall.py`. Prima prova: la 64
([`esperimenti/2026-12-31-rall`](esperimenti/2026-12-31-rall/README.md)).

---

## 4. Plasticità

Tre leggi, attivabili separatamente o insieme. Le variazioni `Δw` dei tre termini
si sommano e si applicano a fine ciclo, solo ai neuroni postsinaptici vivi:

```
w ← clip(w + Δw, −w_max, w_max)
```

Con `preserve_sign = true` (default) una sinapsi non può cambiare segno: le
eccitatorie restano in `[0, w_max]`, le inibitorie in `[−w_max, 0]`, in linea con
l'identità eccitatoria/inibitoria scelta all'inizializzazione.

Ogni legge ha un parametro `every`: viene calcolata ogni `every` cicli con
variazione moltiplicata per `every`, così il tasso medio resta lo stesso. Serve
per le leggi lente e costose (Kandel).

### 4.1 Hebb

```
Δw[a, i] = η_H · ( p[a, i] · y(i) · sgn(w[a, i]) − λ · w[a, i] )
```

Il modulo del peso cresce quando presinaptico e postsinaptico sono attivi insieme
e decade proporzionalmente al peso ("dimenticanza"). Equilibrio:
`|w| = ⟨p·y⟩ / λ`.

- `η_H = 0,01` (`rate`);
- `λ = forget²`, con `forget` = coefficiente di dimenticanza dell'originale
  (0,1–1).

> Originale: `dh = 1e-6 · (sp·sp·sgn(w) − e·w)` con `e = forget² · 10⁴` e
> grandezze in unità 10⁴ → in unità reali
> `Δw = 0,01 · (p·y·sgn(w) − forget²·w)`.

### 4.2 Kandel (facilitazione eterosinaptica)

Due sinapsi che convergono sullo stesso neurone si rinforzano se i rispettivi
presinaptici sono attivi insieme, con un effetto che decresce con il quadrato
della distanza tra i due presinaptici:

```
Δw[a, i] = (η_K / K) · sgn(w[a, i]) · |p[a, i]| · Σ_{b≠a} M[a, b] · |p[b, i] · w[b, i]|
M[a, b]  = 1 / ‖d_a − d_b‖²
```

`M` è una matrice fissa `K × K` (diagonale nulla): per tutta la rete la somma è
il prodotto di matrici `M · Q` con `Q[b, i] = |p[b, i] · w[b, i]|`.
Costo: `O(K² · neuroni)`.

- `η_K` (`rate`), default 0,01. L'originale corrisponde a `η_K = 1`, ma con quel
  valore i pesi saturano a ±1 in poche decine di cicli, mentre la documentazione
  del 2002 descrive Kandel come una legge "estremamente più lenta" di Hebb: con
  0,01 la variazione tipica per ciclo è inferiore a quella di Hebb.

> Originale: `dk = |sp_a · sp_b · w_b| / (dist² · 1e8 · nc1)` (unità 10⁴, con
> `nc1 = K`) → in unità reali la formula sopra con `η_K = 1`. Nel listato gli
> indici dei livelli erano scambiati tra loop esterno e interno (difetto).
> La legge non ha un termine di decadimento: da sola porta i pesi a saturazione.

### 4.3 Retrodiffusione (fattore "ormonale")

Ogni neurone attivo rilascia un fattore la cui concentrazione `C` decade nel
tempo e si diffonde in forma sferica nell'intorno; il fattore rinforza le
sinapsi afferenti dei neuroni che raggiunge, in proporzione all'attività
presinaptica:

```
C(i)     ← (C(i) + y(i)) / der                       (der > 1: decadimento)
Ĉ(i)     = C(i) + Σ_a C(i + d_a) / ‖d_a‖²             (diffusione sferica)
Δw[a, i] = (η_R / K) · sgn(w[a, i]) · Ĉ(i) · p[a, i]
```

- `der` = decadimento (1,1–10).
- `η_R` (`rate`), default 0,001. Come per Kandel, il valore che corrisponde
  all'originale (1) porta i pesi a saturazione in pochi cicli: in regime
  `C ≈ y/(der − 1)` e `Ĉ` somma i contributi di tutto l'intorno, quindi il termine
  è grande.

> Originale: la prima parte (`d1 ← (sp + d1)/der`, rinforzo
> `d1 · sp · 1/ℓ² / K`) è mantenuta; la seconda (rinforzo delle sinapsi dei vicini)
> aveva indici con assi invertiti e un `GOTO` che usciva dai loop. Qui è
> riformulata come diffusione esplicita del campo `C`.

### 4.4 Plasticità a breve termine (`[synapse]`, 9 dicembre 2026)

Facilitazione e depressione di Tsodyks e Markram (1997), per neurone presinaptico: tutte le
sinapsi in uscita da `j` condividono la facilitazione `u(j)` (calcio residuo) e le risorse
`x(j)`. Dopo il calcolo di `y(j, t)`:

```
u⁺ = u + (U − u) / τ_f + U · (1 − u) · y          facilitazione
r  = u⁺ · x · y                                   risorse usate
x⁺ = x + (1 − x) / τ_d − r                        depressione
s(j, t) = r / U                                   segnale trasmesso
```

I postsinaptici leggono `s` al posto di `y`, con gli stessi ritardi (§2): `p[a, i] = s(i + d_a,
t − ℓ_a)`. La divisione per U fa sì che a riposo (u = U, x = 1) arrivi `y` come senza STP, così il
punto di lavoro della rete resta vicino a quello di oggi. Anche Hebb (§4.1) vede `p`, cioè il
segnale trasmesso.

Parametri: `synapse.stp` (default `false`, simulazione identica bit per bit), `U` (0,2),
`tau_f` (150 cicli) e `tau_d` (20 cicli). Con `[[populations]]` (§5.1) ogni tipo può avere i suoi
`stp_U`, `stp_tau_f` e `stp_tau_d`: nella corteccia le sinapsi fra eccitatori deprimono, quelle
verso alcuni interneuroni facilitano.

**Perché.** È il meccanismo noto che mancava di più. Mongillo, Barak e Tsodyks (2008) mostrano
che la facilitazione basta a tenere una memoria di lavoro **senza attività persistente**: è un
terzo magazzino, fra la membrana (veloce) e soglia e Hebb (lenti). Passo M3 della
[proposta del 9 dicembre](proposte/2026-12-09-modello-completo.md).

**Stato e backend.** Nello stato ci sono `sbuf` (il segnale trasmesso, stessi slot di `buf`),
`stp_u` e `stp_x`, salvati nei checkpoint. `buf` resta l'attività `y`, quindi lettori e misure
non cambiano. Backend: NumPy, Numba e JAX (`BatchSimulation`); MLX per ora rifiuta
`synapse.stp`.

### 4.5 Normalizzazione omeostatica (`plasticity.normalize`, 9 dicembre 2026)

Ogni `every` cicli, dopo le altre leggi, le afferenze di ogni neurone vivo vengono riscalate,
separatamente per segno:

```
w[a, i] ← w[a, i] · W_E / Σ_{a: w > 0} w[a, i]        (eccitatorie)
w[a, i] ← w[a, i] · W_I / Σ_{a: w < 0} |w[a, i]|      (inibitorie)
```

poi limitate a ±`w_max`. Un peso nullo resta nullo e il segno non cambia. `target_e` e
`target_i` a 0 (default) valgono il totale atteso all'inizio: `weight_mean · K · (1 − quota
inibitoria)` e `weight_mean · K · quota inibitoria`. `enabled = false` (default) non cambia nulla.

**Perché.** SORN (Lazar e colleghi 2009) trova che plasticità intrinseca, Hebb e normalizzazione
servono tutte e tre; noi avevamo le prime due. Lo scaling omeostatico (Turrigiano e colleghi 1998)
tiene costante l'ingresso totale di un neurone. Senza normalizzazione il limite di Hebb è la
dimenticanza (`|w| = ⟨p·y⟩/λ`), che lega la forza delle sinapsi all'attività media; con la
normalizzazione Hebb **ridistribuisce** i pesi invece di gonfiarli o spegnerli, e la
dimenticanza si può spegnere. È il presupposto delle regole che imparano (M6, M7). Passo M4.

Backend: NumPy, Numba e JAX; MLX per ora la rifiuta.

### 4.6 Hebb a tre fattori (`plasticity.three_factor`, 9 dicembre 2026)

Il modello ricordava ma non imparava da un risultato: tutto l'apprendimento era nel lettore
esterno. Con questa regola ogni sinapsi tiene una **traccia di eleggibilità** della coincidenza
fra presinaptico e deviazione del postsinaptico dalla sua media, e i pesi cambiano solo quando
arriva un **neuromodulatore globale** M(t) (il ruolo della dopamina: premio meno la sua media):

```
e[a, i] ← (1 − 1/τ_e) · e[a, i] + f(p[a, i] · (y(i) − ȳ(i)))
ȳ(i)    ← ȳ(i) + (y(i) − ȳ(i)) / τ_y
Δw[a, i] = η₃ · M(t) · e[a, i] · sgn(w[a, i])
```

`f` è cubica (`trace = "cubic"`, default; Miconi 2017: esalta le coincidenze forti e rende la
regola robusta a un premio raro e ritardato) oppure lineare. `M(t)` è `Simulation.modulator`
(default 0, nessun effetto sui pesi), impostato da chi usa la simulazione ciclo per ciclo come
`Simulation.ext`; in `BatchSimulation` di JAX è l'argomento `modulator` di `step` (scalare o B) e
di `run` (T o T × B). Δw si somma alle altre leggi e si applica con gli stessi limiti
(`preserve_sign`, `w_max`).

Parametri: `enabled` (default `false`, simulazione identica bit per bit), `rate` η₃ (0,01),
`tau_e` (20 cicli), `tau_y` (50 cicli), `trace`. La traccia ha la stessa forma dei pesi, quindi
la memoria dei pesi raddoppia: su GPU va bene, sul Pi a 32³ pesa. Traccia e ȳ sono nello stato
(`elig`, `ybar`) e nei checkpoint.

**Perché.** È la [proposta del 5 dicembre](proposte/2026-12-05-tre-fattori.md), che diventa
parte del modello (passo M6): imparare per tentativi ed errori senza retropropagazione (Frémaux
e Gerstner 2016; e-prop, Bellec e colleghi 2020). Il rumore intrinseco (§3.6) fa da
esplorazione. Backend: NumPy, Numba e JAX; MLX per ora la rifiuta.

**Traccia sul rumore (`trace = "noise"`, 10 dicembre 2026).** La deviazione y − ȳ mescola lo
stimolo, la dinamica della rete e l'esplorazione, e solo l'ultima dice quale variazione ha portato
al premio. Con `"noise"` la traccia usa il rumore intrinseco del neurone postsinaptico (§3.6), noto
esattamente perché il generatore è a contatore:

```
e[a, i] ← (1 − 1/τ_e) · e[a, i] + p[a, i] · z(i)      z(i) = σ_n · ξ(i, t), lo stesso sommato a net
```

È la perturbazione dei nodi (Williams 1992, REINFORCE; Fiete e Seung 2006): in media Δw segue il
gradiente del premio atteso. Il prezzo è la varianza, che cresce con il numero di sinapsi plastiche
(Werfel, Xie e Seung 2005). Richiede `neuron.noise_sigma > 0` (la configurazione lo controlla).

**Che cosa si sa (prova 40).** Sulla baseline 6, con un'associazione A→X, B→Y e il solo premio,
nessuna variante impara in 400 prove: la soluzione ideale sposta la risposta di poco (0,006), Hebb
con l'oblio la cancella in 500–2.000 cicli, e i passi casuali portano i pesi a 0 (zero assorbente
con `preserve_sign`). Con τ_y breve la traccia y − ȳ misura soprattutto le *variazioni* di y,
non i livelli. Vedi `docs/esperimenti/2026-12-10-premio/README.md`.
Per questo l'apprendimento da premio è passato a uno strato d'uscita fuori dal cubo (§4.8), che
nella prova 44 impara.

### 4.7 Hebb temporale (`plasticity.temporal`, 9 dicembre 2026)

Una regola asimmetrica nel tempo, l'equivalente a tasso della STDP: rinforza "prima il
presinaptico, poi il postsinaptico" e indebolisce l'ordine inverso.

```
Δw[a, i] = η_T · sgn(w[a, i]) · ( p[a, i](t − 1) · y(i, t) − p[a, i](t) · y(i, t − 1) )
```

`p(t − 1)` è il presinaptico ritardato visto al ciclo prima: per leggerlo il buffer dei ritardi
ha uno slot in più quando la regola è accesa. Si somma alle altre leggi a ogni ciclo. Parametri:
`enabled` (default `false`) e `rate` η_T (0,01).

**Perché.** La prova 25 ha trovato la memoria dell'ordine solo agli estremi, e Hebb simmetrico
con i ritardi non l'ha migliorata. Izhikevich (2006) ottiene i gruppi "policroni" proprio da
ritardi più una plasticità asimmetrica nel tempo. Passo M7. Backend: NumPy, Numba e JAX; MLX per
ora la rifiuta.

### 4.8 Strato d'uscita plastico (`autcell/output_layer.py`, 10 dicembre 2026)

Un piccolo gruppo di unità d'uscita lineari **fuori dal cubo** legge l'attività di tutti i neuroni
e la traduce in una risposta; i suoi pesi W imparano da un premio. Il cubo non ne è influenzato:
l'uscita non gli manda nulla e nessun'altra legge tocca W. È il passo M6b, che prende il posto
della regola a tre fattori dentro il cubo (§4.6) per l'apprendimento da premio.

A ogni ciclo, con y l'attività del cubo:

```
x  = y − ȳ                    ingresso centrato; ȳ media mobile lenta per neurone (τ_x)
a  = W · x + ξ                ξ ~ N(0, σ²) per unità se l'esplorazione è accesa, sennò 0;
                              lo stesso ξ resta per `hold` cicli
e  ← (1 − 1/τ_e) · e + ξ ⊗ x  traccia di eleggibilità
```

e quando arriva il neuromodulatore M (premio meno la sua media):

```
W ← W + η · M · e / (σ² · s)  s = media mobile di |x|² nei cicli con esplorazione
```

Nel codice la traccia somma già ξ/σ_c² (σ_c = σ · scala, vedi sotto) e il passo è η · M · e / s:
con σ fisso è la stessa cosa.

Parametri di `RewardOutput(n_in, n_out, rate=0,05, sigma=0,5, tau_e=10, tau_x=1000, hold=1,
decay=0, seed=0)`; `step(y, explore, scala=1)` restituisce a, `reward(M)` applica il premio, `reset_trace()` azzera
la traccia all'inizio di una prova. Non è nella configurazione TOML: lo usa lo script del compito,
come `Simulation.ext`.

**Perché così.** È la perturbazione dei nodi (Williams 1992; Fiete e Seung 2006), come nei
reservoir con apprendimento per rinforzo (Legenstein e colleghi 2010; Hoerzer e colleghi 2014).
Fuori dal cubo i tre ostacoli della prova 40 spariscono: W legge tutto lo stato, nessun oblio lo
cancella, può avere qualunque segno; e la varianza della regola cresce con le poche unità
perturbate, non con le migliaia di sinapsi. La normalizzazione per σ² · s rende η indipendente da
n e da σ. `hold` serve quando la decisione è la somma di più cicli: con ξ nuovo a ogni ciclo
l'esplorazione si riduce di √hold e l'apprendimento si ferma. Non c'è un termine costante: con
l'ingresso centrato non serve, e uno imparato va alla deriva e decide da solo.

**Che cosa si sa (prova 44).** Sulla baseline 6 a 16³ impara A → X, B → Y in 60–100 prove su 4
semi su 4, anche con il premio ritardato di 20 cicli (τ_e 30) e con la decisione 100 cicli dopo
lo stimolo (~540 prove). Il limite: quando la rete sbaglia sempre (inversione della regola con un
margine grande) M va a 0 e la regola si ferma; l'inversione riesce su 3 semi su 4. Vedi
`docs/esperimenti/2026-12-10-uscita/README.md`.

**Contro la rigidità (prova 45, 10 dicembre 2026).** Due rimedi, spenti per default:

- `scala` in `step` moltiplica σ per il prossimo ξ; chi chiama può alzarla quando il premio
  medio è negativo ("frustrazione", scala = 1 + κ · max(0, −R̄)), così ξ torna confrontabile con
  il margine;
- `decay` λ: a ogni premio W ← (1 − λ) · W, così il margine resta dell'ordine dell'esplorazione e
  un cambio di regola si vede nel premio.

Con due inversioni su 6 semi, λ 0,01 riprende 12 inversioni su 12 (il riferimento 11), mentre la
frustrazione da sola non cambia nulla, perché il passo va come 1/σ_c. Il decadimento però costa
quando il segnale è debole: con la decisione 100 cicli dopo lo stimolo κ 4 + λ 0,003 arriva a 0,70
contro 0,98. Il blocco nasce nella "fase cieca" subito dopo l'inversione: R̄ è ancora alto, M ≈ −2,
ma il premio non dipende da ξ e i passi grandi sono casuali. Accorciarla con una media del premio
più rapida (τ 5) peggiora (45b: 7 inversioni su 12): di solito quella ricerca casuale riporta la
rete alla soluzione. Il λ adatto dipende dal compito (decisione 100 cicli dopo: λ 0,003 0,87, λ
0,01 0,71). Vedi `docs/esperimenti/2026-12-10-rigidita/README.md`.

**Decadimento con un cancello (prova 46).** `reward(M, gate)` moltiplica il decadimento di quel
premio per `gate` (0–1, default 1). Con gate = 1 solo se |R̄_s| ≥ 0,9 (premio prevedibile: la rete
ha sempre ragione o sbaglia sempre, e la regola non impara), λ 0,03 riprende 12 inversioni su 12,
quasi tutte in 50–75 prove: il migliore trovato per i compiti che cambiano. Sulla decisione 100
cicli dopo lo stimolo però l'accuratezza sale a 0,92–0,95 e poi crolla (0,62–0,66) appena il
cancello si apre: il decadimento è più rapido dell'apprendimento di quel compito. Prossima idea:
pesi a due scale di tempo, con il decadimento solo sulla parte rapida. Vedi
`docs/esperimenti/2026-12-10-sicurezza/README.md`.

**Due scale di tempo e decadimento solo su errore (prova 47).** I pesi possono essere la somma di
una parte rapida W e una lenta W_lento (Hinton e Plaut 1987; Benna e Fusi 2016). L'uscita legge
(W + W_lento)·x. La lenta impara con `rate_lento` e decade con λ · `gate_lento`. `consolida` c
sposta c·W nella lenta senza cambiare la somma. Tutti i default sono 0, quindi lo strato resta
come prima. Risultato: le due scale peggiorano (dopo un'inversione la parte lenta porta il margine
vecchio, 10–11 inversioni su 12). Vince il controllo con un solo W e **λ 0,03 solo se R̄_s ≤ −0,9**
(la rete sbaglia sempre): 12 inversioni su 12 e 0,98 sulla decisione 100 cicli dopo lo stimolo,
con il cancello aperto nell'1% delle prove. È la regola consigliata: il decadimento serve a
sbloccare, non a tenere piccolo il margine. Vedi `docs/esperimenti/2026-12-10-due-scale/README.md`.

**Soglia e intensità del decadimento su errore (prova 48).** Con soglia −0,8 e λ 0,1 il cancello
si apre prima e accorcia W più in fretta: il caso bloccato riprende in 166 prove invece di 237, gli
altri casi non cambiano (il cancello resta chiuso) e la memoria lunga resta 0,98. È la regola
consigliata: `reward(M, gate=float(R̄_s <= -0.8))` con `decay=0.1`. Il limite rimasto è la latenza
di R̄_s: con τ_R 20 servono 90–115 prove perché si accorga di un'inversione completa. Vedi
`docs/esperimenti/2026-12-11-ripresa/README.md`.

**Limite: solo la direzione dominante (prova 50).** Con due stimoli in fila l'uscita impara la
risposta allo stimolo presente in 60–103 prove, ma non quella al primo stimolo né lo XOR, anche se
un lettore lineare ottimo sugli stessi stati li separa. Le correzioni di W sono proporzionali agli
stati del cubo (già centrati, x = y − ȳ), dominati dallo stimolo presente: le direzioni deboli
(il primo stimolo, la loro interazione) non vengono trovate. Vedi
`docs/esperimenti/2026-12-11-sequenze/README.md`.

**Ingresso normalizzato per neurone (`normalizza`, prova 52).** Prima risposta al limite: ogni
componente di x è divisa per la sua deviazione standard mobile, v ← v + (x² − v)/τ_x,
x ← x / √(v + 10⁻⁴), prima di calcolare l'uscita e la traccia. Così i neuroni che variano poco
(quelli che portano la traccia del primo stimolo) pesano quanto quelli che variano molto (quelli
che ricevono lo stimolo presente), e la perturbazione dei nodi esplora le direzioni deboli con lo
stesso passo. È un adattamento locale del guadagno, per neurone, senza informazioni sulle altre
unità. Spento per default (tutto identico a prima); **consigliato acceso per i compiti nuovi**.
Esito (prova 52): sulla baseline 7 la regola del primo stimolo si impara in 115–177 prove invece
che in 200–1.400; sulla baseline 6 passa da 0 a 4 casi su 6. Lo XOR resta fuori portata: con una
lettura lineare l'uscita si ferma su 3 sequenze giuste su 4. Vedi
`docs/esperimenti/2026-12-11-direzioni-deboli/README.md`.

**Strato di espansione (`Espansione`, prova 53).** Per lo XOR serve una non linearità fra cubo e
uscita. `Espansione(n_in, n_exp, fan_in=32, frazione=0,1, tau=1000, eta_soglia=0,01, seed=0)` è
uno strato fisso, come le cellule dei granuli del cervelletto (Marr 1969; Albus 1971;
Litwin-Kumar e colleghi 2017). A ogni ciclo:

```
z  = (y − ȳ) / √(v + 10⁻⁴)        ingresso centrato e normalizzato per neurone (τ)
u  = P · z                         P fissa e sparsa, fan_in ingressi a caso per riga, pesi ±1/√fan_in
h  = max(u − θ, 0)                 va all'uscita: RewardOutput(n_exp, …, normalizza=True)
θ ← θ + η_θ · (1[u > θ] − f)       soglia omeostatica per unità, θ₀ = Φ⁻¹(1 − f)
```

Un'unità che pesa sia la traccia del primo stimolo sia lo stimolo presente supera la soglia solo
quando ci sono entrambi: diventa una direzione propria per la loro combinazione. La soglia è
locale come quella dei neuroni (§4.2); P non impara. Esito (prova 53, banco a 16³): lo XOR passa
da 0 a 6 casi su 6 con 1.000 unità e f 20–30% (243–286 prove); il d′ dello XOR sale da 0,2–0,7 a
5,3. Le regole che una lettura lineare già risolve restano imparate, ma in circa il doppio delle
prove. Vedi `docs/esperimenti/2026-12-12-espansione/README.md`.

**Lettura combinata cubo + espansione (prova 56).** L'uscita può leggere insieme gli stati del cubo
e l'espansione: z = [c · y_norm, h_norm], ogni componente centrata e divisa per la sua deviazione
standard mobile, poi `RewardOutput(normalizza=False)`. Il peso c < 1 è necessario: il passo è
η · M · e / s con s = media di |x|², e con c = 1 i 4.096 ingressi del cubo portano l'80% di s, il
passo sulle direzioni dell'espansione diventa ~5 volte più piccolo e lo XOR non si impara (1 caso
su 6). Con c = 0,5 il primo stimolo si impara in 125 prove e lo XOR in 240; con c = 0,25 in 159 e
158: meglio sia del cubo da solo (138, XOR mai) sia dell'espansione da sola (259 e 286). Lettura
consigliata: c 0,25–0,5. In generale, ingressi di natura diversa affiancati davanti a
`RewardOutput` vanno bilanciati in potenza. Per ora è nello script del compito, non nella
libreria. Vedi `docs/esperimenti/2026-12-13-cambio-regola/README.md`.

**Peso del cubo adattivo (prove 57–58).** Quando la regola cambia, c fisso impone un
compromesso: con c = 0,5 lo XOR dopo un cambio non si impara più (1 caso su 12), con c = 0,25 sì
(9 su 12) ma le regole lineari rallentano. Il peso adattivo usa il cancello del decadimento come
segnale di regola cambiata: g = media mobile (τ 50 prove) del cancello, c = 0,5 − 0,4 · min(1,
g / 0,05). Finché nessuna sequenza sbaglia di seguito c = 0,5 (regole lineari rapide); dopo un
cambio c scende a 0,1, l'espansione prende la potenza dell'ingresso e i pesi vecchi sul cubo
contano 5 volte meno. Risultato: XOR dopo un cambio 12 casi su 12 al 90% (~305 prove), regole
lineari come con c = 0,5. Limite: quando lo XOR è imparato c risale e in 3 casi su 6 lo XOR
ricade. Anche questo è nello script. Vedi `docs/esperimenti/2026-12-13-peso-adattivo/README.md`.

Rimedio (prova 59): discesa immediata ma risalita lenta, c ← c + (c* − c) / 200 quando il
bersaglio c* è sopra c. Con τ 200 tutti i segmenti dei due ordini toccano il 90% e 35 su 36
restano stabili; il primo stimolo dopo il secondo rallenta un poco (244 prove invece di 164).
Vedi `docs/esperimenti/2026-12-14-risalita-lenta/README.md`.

**Scultura dell'espansione (prova 60).** Plasticità strutturale dello strato di espansione: ogni
50 prove il 3% delle unità con almeno 200 prove di vita e utilità |W_X − W_Y| più bassa riceve 32
ingressi nuovi a caso. Soglia, pesi d'uscita, traccia e statistiche di quell'ingresso ripartono.
Non accelera lo XOR a regola fissa, ma lo rende più stabile. Dopo un cambio di regola (primo →
XOR) lo fa imparare in 5 casi su 6 invece di 3 (N 500). I posti deboli fanno da vivaio di
combinazioni nuove, selezionate dalla regola del momento. È nello script (`scultura.py`), non nella
libreria. Vedi `docs/esperimenti/2026-12-14-scultura/README.md`. Unita alla lettura di riferimento
(prova 61) non aggiunge nulla: la flessibilità la dà già il peso c adattivo. Vedi
`docs/esperimenti/2026-12-15-combinata/README.md`.

**Errore locale: regola delta con insegnante dal premio (prova 63).** È un'alternativa alla
perturbazione dei nodi, per compiti a due scelte. È nello script (`regola_locale.py`), non nella
libreria.

*Perché.* La prova 62 ha mostrato che gli stati contengono compiti che la perturbazione dei nodi non
impara: la sua stima del gradiente è rumorosa e il rumore cresce con il numero di ingressi, quindi
le direzioni deboli (tracce vecchie) restano sepolte. Nelle piramidali l'errore locale fra
dendrite apicale (insegnante) e basale (ingresso) guida la plasticità senza retropropagazione; in
forma a frequenze è la regola delta.

*Come.* Per ogni prova si usa la media `z` dell'ingresso della lettura nella finestra di decisione
(più una costante 1). Poi:
- uscite `u = W z`; la scelta è l'unità con `u` più grande;
- premio `R = ±1`;
- insegnante: `t = R` sull'unità scelta e `t = −R` sull'altra (a due scelte il premio dice quale
  uscita era giusta);
- `W ← W + η (t − u) zᵀ / (|z|² + 1)`, con W iniziale nullo e η = 1.

Variante: aggiornare solo quando `R = −1`.

*Risultato.* Sugli otto compiti a tre stimoli:
- casi stabili 47 su 48 contro 26 della perturbazione dei nodi, parità al 94%;
- 2–5 volte più veloce sui compiti già riusciti;
- senza l'espansione gli XOR non si imparano.

È la lettura di riferimento dalla prova 63. Limite: con più di due scelte il premio negativo non
dice quale uscita era giusta. Vedi `docs/esperimenti/2026-12-30-regola-locale/README.md`.

**Consolidamento e proiezione (prova 65).** Due modi di proteggere la lettura delta dalla
dimenticanza quando i compiti si susseguono. Sono nello script (`consolidamento.py`), non nella
libreria.

*Perché.* La regola delta non ha decadimento: dimentica perché l'apprendimento nuovo sovrascrive i
pesi. Insegnando lo stesso compito prima sulle sequenze che iniziano con A e poi su quelle con B,
il primo dominio passa da 1,00 a 0,01.

*Consolidamento per peso* (idea di Francesco: un ramo saturo con errore basso non dimentica più):
- la correzione di ogni peso è moltiplicata per `1 − c`;
- con accuratezza recente Ā ≥ 0,9 (media mobile su 50 prove): `c ← c + κ s (1 − c)`, altrimenti
  `c ← c (1 − ρ)`;
- `s = |W| / max |W|` (peso saturo) oppure il contributo accumulato alla riduzione dell'errore
  (synaptic intelligence).

Risultato: protegge solo bloccando l'apprendimento nuovo (al meglio 0,21 con il secondo dominio
imparato, 0,65 senza).

*Proiezione* (orthogonal weights modification, Zeng e colleghi 2019):
- gli ingressi delle prove con Ā ≥ 0,9 si accumulano in Z;
- `ΔW = η (t − u) (P z)ᵀ / (zᵀ P z + 1)`, con `P = I − Zᵀ (αI + Z Zᵀ)⁻¹ Z` e α in unità di |z|²;
- le correzioni non cambiano più la risposta agli stati già imparati.

Risultato: con α 0,01–0,1 entrambi i domini a 1,00. Nei cambi di regola, dove gli stessi stati
chiedono risposte opposte, la protezione forte rallenta il cambio; con α 1 no (domini 0,85). Non è
una regola locale: ogni correzione dipende da tutti gli ingressi. Vedi
`docs/esperimenti/2027-01-01-consolidamento/README.md`.

---

## 5. Inizializzazione

Con un generatore pseudo-casuale moderno inizializzato dal seme (`seed`):

- tutti gli slot del buffer delle attività: uniformi in `[0, 1)`;
- soglie: `θ₀`; contatori a 0; `C = 0`; tutti i neuroni vivi;
- modulo dei pesi: uniforme in `[m·(1 − v), m·(1 + v)]`, con `m` = valore medio
  (`weight_mean`, 0–1) e `v` = variabilità relativa (`weight_spread`, 0–1, cioè
  l'originale "variabilità %" / 100); poi limitato a `w_max`;
- segno, con `r = in / (ec + in)` frazione di inibitorie
  (`inhibitory_fraction`, oppure il rapporto `excitatory_inhibitory = [ec, in]`):
  - `sign_mode = "synapse"` (originale tipo 1): segno estratto **per sinapsi**;
  - `sign_mode = "neuron"` (originale tipo 2, **principio di Dale**): segno
    estratto **per neurone presinaptico**, così tutte le sinapsi efferenti di un
    neurone hanno lo stesso segno.

Poiché il generatore è usato solo all'inizializzazione, una simulazione è
deterministica e la ripresa da checkpoint dà lo stesso risultato di un'esecuzione
continua.

### 5.1 Tipi di neurone (`[[populations]]`, 9 dicembre 2026)

Una lista di popolazioni, ciascuna una regione del cubo con parametri propri. I parametri non
indicati ereditano quelli di `[neuron]`, `[init]` e `[grid]`, e i neuroni fuori da tutte le
popolazioni sono la popolazione "di base". Con la lista vuota (default) non cambia nulla.

```toml
[[populations]]
name = "veloce"
region = "slab"          # "slab" (piani lungo axis), "random" (fraction a caso), "gradient"
axis = 0
start = 0.0              # slab: piani [start, stop) in frazioni del lato
stop = 0.5
sign = "mixed"           # o "excitatory" / "inhibitory": tutto il tipo (interneuroni)
gain = 3.88
threshold_rate = 0.635
membrane_alpha = 0.979   # α log-uniforme in [membrane_alpha_min, membrane_alpha]
membrane_alpha_min = 0.669
inhibitory_fraction = 0.579
long_range = 3           # tiene solo le prime 3 delle grid.long_range connessioni lontane
input_scale = "gain"     # corrente esterna × gain / neuron.gain (o un numero)
```

**Perché.** Le due popolazioni sono il risultato più forte delle prove 31–37, ma vivevano in uno
script (la classe `Mista`), che ogni backend nuovo doveva imparare a copiare. Il passo M2 della
[proposta del 9 dicembre](proposte/2026-12-09-modello-completo.md) le porta nella configurazione.
Lo stesso meccanismo dà gli interneuroni inibitori con una dinamica propria (Brunel 2000) e il
gradiente di scale di tempo lungo un asse (Chaudhuri e colleghi 2015).

**Costruzione** (`autcell/populations.py`), deterministica dato `init.seed`:
1. le regioni: lastre, neuroni a caso (generatore `[seed, 0xB0B]`, popolazioni casuali disgiunte)
   o gradiente. Nel gradiente ogni parametro va dal valore di base (prima coordinata) a quello
   della popolazione (ultima): lineare per guadagno, η e frazione inibitoria, logaritmico per α;
2. guadagno, η, frazione inibitoria, connessioni lontane e scala d'ingresso per neurone;
3. α: per ogni popolazione che lo fissa, un'estrazione log-uniforme sull'intera griglia
   (generatore `[seed, 0xB0B, 1]`);
4. su uno stato nuovo, i segni per neurone vengono riestratti con le frazioni inibitorie per
   neurone (stesso generatore, principio di Dale), e le connessioni lontane oltre `long_range`
   vengono azzerate (un peso nullo resta nullo con Hebb).

Richiede `init.sign_mode = "neuron"`. Il risultato sono le mappe per neurone che tutti i backend
usano già (`Simulation.alpha`, `gain_map`, `th_rate_map`), più `Simulation.input_scale`, che
moltiplica la corrente esterna. `BatchSimulation` (JAX e MLX) costruisce le stesse mappe dalla
configurazione; nelle maschere di `run` mette anche la scala d'ingresso.

**Le baseline come configurazione.** `configs/baseline5.toml` e `configs/baseline6.toml` sono le
due reti di riferimento complete. Rifanno bit per bit la costruzione con `Mista` (guadagno, η, α,
pesi e scala d'ingresso, semi 0 e 1 a 32³); il test è `tests/test_populations.py`.
`configs/baseline7.toml` è la baseline 6 con `plasticity.normalize` e il guadagno ricorrente k =
1,12: guadagno delle popolazioni × k e `input_scale` numerica = (guadagno / `neuron.gain`) / k, così
la corrente d'ingresso non cambia. Rifà bit per bit la rete della prova 51
(`docs/esperimenti/2026-12-11-mappa-k/controllo_baseline7.py`).

---

## 6. Ciclo

Per ogni ciclo `t`:

1. lettura delle attività ritardate `p[a, i]` (§2; con la plasticità a breve termine il
   segnale trasmesso, §4.4) e, in modalità frequenza, dei contatori `c` dei presinaptici;
   con Hebb temporale anche quelle del ciclo prima (§4.7);
2. ingresso `u`, `net` con corrente esterna, rumore (§3.5–3.6) e corrente lenta NMDA (§3.7),
   potenziale `V` e attività `y` (§3.1–3.2), `y = V = 0` per i morti;
3. aggiornamento di soglie, contatori di attività e apoptosi (§3.3–3.4);
4. scrittura di `y` nel buffer dei ritardi e, con la STP, aggiornamento di u, x e del segnale
   trasmesso (§4.4);
5. plasticità (§4): Hebb, Kandel, retrodiffusione, Hebb temporale e tre fattori (traccia, e
   Δw se il neuromodulatore non è 0) sommano le loro `Δw`, applicate una volta con i limiti;
   poi la normalizzazione (§4.5);
6. misure (§7).

### 6.1 Backend

Lo stesso ciclo ha tre implementazioni (`run.backend`):

- **`"numpy"`** (default, `simulation.py`): implementazione di riferimento,
  vettoriale, vicina alle formule, deterministica bit per bit, supporta tutte le leggi.
  È limitata dalla banda di memoria: ogni operazione vettoriale rilegge e riscrive
  l'intero array dei pesi (`K × neuroni`), una dozzina di volte per ciclo.
- **`"numba"`** (`numba_backend.py`, `pip install -e '.[fast]'`): un ciclo completo in
  un kernel compilato e parallelo. Per ogni piano di neuroni legge i presinaptici,
  calcola ingresso, membrana, attivazione, soglia, contatori e apoptosi e aggiorna i
  pesi con Hebb (e con le leggi nuove della tabella sotto), leggendo i pesi due volte e
scrivendoli una. È 5–7 volte più veloce
  di NumPy (misure in [`prestazioni.md`](prestazioni.md)). L'abbiamo introdotto perché
  gli esperimenti ora richiedono molti run per configurazione (più semi casuali, run
  più lunghi, reti più grandi). **Non è identico bit per bit** al backend NumPy
  (ordine delle somme, calcoli intermedi in `float64`): un ciclo coincide entro
  2·10⁻⁵, poi in una dinamica caotica le traiettorie divergono, ma le statistiche
  coincidono. Delle leggi dell'originale supporta solo Hebb. Il numero di thread si regola con
  `NUMBA_NUM_THREADS`.
- **`"mlx"`** (`mlx_backend.py`, `pip install -e '.[gpu]'`): il ciclo sulla GPU dei Mac
  Apple Silicon con [MLX](https://github.com/ml-explore/mlx). Le stesse operazioni
  vettoriali del backend NumPy, tutto in `float32`, compilate con `mx.compile`; i
  presinaptici si leggono con un'unica lettura indicizzata del buffer dei ritardi
  (indice del vicino per sinapsi e neurone, più una cella nulla per i bordi aperti).
  Lo stato resta un insieme di array NumPy: grazie alla memoria unificata sono viste
  senza copia degli array MLX, e un campo sostituito (λ con i gemelli, checkpoint)
  viene ricaricato al ciclo dopo. Come Numba non è identico bit per bit e supporta solo
  Hebb. Gira anche sulla CPU di Linux (`mlx[cpu]`), dove però è circa due volte più
  lento di Numba: serve per i test. Dispositivo: `AUTCELL_MLX_DEVICE=gpu|cpu`.
  `mlx_batch.BatchSimulation` fa avanzare insieme B reti con la stessa griglia e
  parametri diversi (un'intera generazione di un GA), con l'ingresso calcolato sulla
  GPU e più cicli per sincronizzazione; stesso modello, rete per rete.
  `jax_batch.BatchSimulation` è la stessa classe con JAX, per le GPU Nvidia (`pip install
  'jax[cuda12]'`): ogni blocco di cicli è un `lax.scan` compilato, lo stato resta sulla GPU.

**Che cosa supporta ogni backend** (9 dicembre 2026; i backend rifiutano con un messaggio
chiaro quello che non sanno fare):

| | NumPy | Numba | MLX (rete) | MLX (batch) | JAX (batch) |
|---|---|---|---|---|---|
| Hebb, membrana, soglia, apoptosi, ritardi, lontane | sì | sì | sì | sì | sì |
| Kandel, retrodiffusione | sì | no | no | no | no |
| α, guadagno, η per neurone; popolazioni (§5.1) | sì | sì | sì | sì | sì |
| lontane per neurone (§1.1) | sì | sì | sì | sì | sì |
| rumore intrinseco (§3.6) | sì | sì | sì | no | sì |
| NMDA (§3.7), STP (§4.4), normalizzazione (§4.5), tre fattori (§4.6), Hebb temporale (§4.7) | sì | sì | no | no | sì |

MLX va portato sul Mac, dove si può provare; "sì" per MLX e lontane per neurone vuol dire che
usa la stessa tabella dei presinaptici di JAX, non ancora provato su un Mac.

Nel backend NumPy la lettura dei presinaptici allarga una volta per livello la griglia
con un "alone" di `lv` celle (copie periodiche o zeri con bordi aperti): ogni sinapsi è
poi una finestra di quella griglia. Il risultato è identico a quello di `np.roll`, ma
costa meno.

---

## 7. Misure

Per ogni ciclo:
- **attività globale** `A(t) = Σ_i y(i)` (il tracciato "EEG" dell'originale) e
  attività media;
- numero di neuroni vivi, soglia media;
- modulo medio dei pesi, ogni `weight_stats_every` cicli (`NaN` negli altri). Il
  default è 1. Per run lunghi conviene 100 o più: la misura rilegge tutti i pesi, e
  con il backend Numba a 32³ farla a ogni ciclo porta da 10 a 15 ms/ciclo.

Ogni `histogram_every` cicli: **istogramma dei pesi per livello** (21 classi su
`[−1, 1]`, come l'originale `dps`).

Per gli **elettrodi** (neuroni scelti per coordinate): attività e soglia a ogni
ciclo e, se richiesto, i pesi afferenti.

### 7.1 Esponente di Lyapunov

`autcell lyapunov` (`analysis.basic.lyapunov_twin`) stima l'esponente di Lyapunov
massimo con il metodo di Benettin: una copia gemella parte dallo stato della rete con
le attività perturbate di `ε` (10⁻⁴). A ogni ciclo si misura la distanza tra le due
copie nello spazio di stato e si riporta la gemella a distanza `ε`. λ > 0 per ciclo
indica caos; l'obiettivo degli esperimenti è un caos debole, λ ≈ 0,02–0,2.

La distanza comprende **tutte le variabili continue**: attività nel buffer, soglie,
pesi, concentrazione della retrodiffusione e, con la membrana, il potenziale `V`. I
contatori interi e i neuroni vivi della gemella sono riallineati alla rete a ogni
ciclo. Il motivo è che nella prima versione (solo attività, soglie e pesi, contatori
non riallineati) una differenza discreta restava per sempre: la stima esplodeva in
modalità frequenza e con la retrodiffusione (circa +12 per ciclo invece di +3). La
versione corretta è del 3 dicembre 2026.

### 7.2 Compiti e lettore lineare

Tutti i punteggi dei compiti (memory capacity, compiti non lineari, compiti lunghi; codice
in `autcell/analysis/memory.py`, `tasks.py` e `long_tasks.py`) usano lo stesso schema,
quello del *reservoir computing* (Jaeger 2001; Maass, Natschläger e Markram 2002; vedi
§11). La rete non viene addestrata a fare il compito: si
misura quanta informazione utile c'è nel suo stato, con il decodificatore più semplice
possibile.

**1. Ingresso.** Il segnale del compito (rumore bianco, clic, simboli, battiti) entra
come corrente esterna (§3.5) in uno o più gruppi di neuroni scelti a caso e disgiunti:
il 20% per il rumore bianco, il 5–10% per ogni canale di eventi.

**2. Cosa legge il lettore.** Solo l'**attività** `y(t)` (§3.2) di un insieme fisso di
neuroni scelti a caso. Non legge soglie, pesi, membrane né il segnale d'ingresso.
- Compiti lunghi (prova 20 in poi): 500 neuroni **che non ricevono nessun ingresso**.
  Il lettore non può "vedere" lo stimolo arrivare: tutto quello che sa si è propagato
  attraverso la rete.
- Compiti brevi (memory capacity, QC, XC, NARMA-10; prove 11–21): 1.000 neuroni scelti
  fra **tutti**, quindi circa il 20% riceve direttamente l'ingresso. È la scelta più
  comune nel reservoir computing, ma va tenuta presente: quei neuroni portano
  l'ingresso del ciclo corrente e, con la membrana lenta (α < 1), un po' del suo
  passato recente, senza bisogno della rete.

**3. Cosa calcola.** Una combinazione lineare dello stato al ciclo `t`:

```
stima_k(t) = Σ_j  w_kj · ŷ_j(t)  +  b_k
```

dove `ŷ_j` è l'attività del neurone j standardizzata (media 0 e deviazione 1, calcolate
sul tratto di allenamento; i neuroni costanti sono scartati). C'è un'uscita `k` per
ogni bersaglio:
- memory capacity: `u(t − k)` per ogni ritardo k;
- memoria di lavoro: un'uscita per simbolo, e la risposta è il simbolo con la stima più
  alta;
- ritmo: seno e coseno della fase, e la fase stimata è `atan2(seno, coseno)`;
- accumulo: la differenza destra − sinistra dei clic negli ultimi W cicli;
- contesto: 0 o 1 secondo il regime.

Il lettore **non ha memoria propria**: usa solo lo stato di adesso. Se a 500 cicli da un
simbolo indovina il simbolo, l'informazione è nello stato attuale della rete.

**4. Come si trovano i pesi.** Con la regressione ridge (minimi quadrati con un piccolo
freno sui pesi grandi):

```
w = (Xᵀ X + λ·N·I)⁻¹ Xᵀ (Y − Ȳ),     λ = 10⁻⁴
```

con X gli stati standardizzati e Y i bersagli nel tratto di **allenamento**: il primo
70% del run, scartato il transitorio iniziale (500–2.000 cicli). Il freno evita che i
pesi si adattino al rumore quando i neuroni sono molti e correlati.

**5. Come si misura.** I pesi restano fissi e il lettore si prova sul restante **30%**,
che non ha mai visto:
- r² per i bersagli continui (memory capacity, accumulo; MC = somma degli r² sui
  ritardi);
- accuratezza bilanciata per le classi (memoria di lavoro, contesto): la media delle
  accuratezze delle singole classi, così il caso vale 1/K anche con classi sbilanciate;
- aggancio di fase `R = |media(e^{iΔφ})|` per il ritmo (1 perfetto, 0 nessuna
  informazione).

**6. Il controllo del caso.** Per i compiti lunghi lo stesso lettore è allenato e
provato sugli stati spostati di mezzo run rispetto ai bersagli. Con la stessa
struttura statistica ma nessun legame causale, deve dare il livello del caso, e lo dà:
r² ≤ 0,02, accuratezze 0,24–0,26 con 4 classi e 0,48–0,53 con 2.

**Cosa dimostra e cosa no.**
- Un punteggio alto dimostra che lo stato attuale della rete **contiene**
  un'informazione sul passato, leggibile linearmente. Dove sta fisicamente si scopre
  con altri lettori: nella prova 20 un lettore uguale sulle sole soglie θ (§3.3) trova
  la stessa memoria lunga dell'attività.
- **Non** dimostra che la rete usi quell'informazione: il lettore è esterno e allenato
  da noi. Una rete che usa da sé ciò che ricorda richiede un apprendimento interno (la
  proposta [a tre fattori](proposte/2026-12-05-tre-fattori.md)).

### 7.3 Punteggi: glossario delle tabelle

Le sigle delle tabelle degli esperimenti, dalla prova 29 in poi (per le prove precedenti
vedi in fondo). Tutti i punteggi vengono dal lettore lineare di §7.2, misurato sul 30%
finale del run, che il lettore non ha visto in allenamento.

**La batteria** (prove 29 in poi): quattro run per ogni rete e seme. Il compito base dà
la memoria breve (**S v2**), gli altri tre la memoria lunga (**L**).

| sigla | cosa misura | come si calcola | scala |
|---|---|---|---|
| **(S v2 + L)/2** | punteggio complessivo della batteria | media di S v2 e L, per seme; nelle tabelle la media sui semi | 0–1 |
| **seme peggiore** | robustezza | il valore più basso di (S v2 + L)/2 fra i semi | 0–1 |
| **S v2** (o S2) | memoria breve e calcolo sugli ingressi recenti | media di min(MC300/60, 1), min(C2/200, 1) e max(0, 1 − NARMA); `short_score_v2` | 0–1 |
| **MC300** | memoria lineare: quanti cicli passati dell'ingresso si ricostruiscono | somma degli r² con cui il lettore ricostruisce u(t − k), per k da 1 a 300 | 0–300; 60 vale pieno in S v2 |
| **MC50** | come MC300, solo il passato vicino | k da 1 a 50 | 0–50 |
| **C2** | calcolo non lineare (di grado 2) sul passato | somma degli r² su 231 bersagli: i quadrati u(t − i)² (come polinomi di Legendre) e i prodotti u(t − i)·u(t − j), con i, j fino a 20 (Dambre et al. 2012) | 0–231; 200 vale pieno in S v2 |
| **NARMA** | un sistema non lineare con memoria di 10 passi, classico del reservoir computing | errore (NRMSE) nel prevedere l'uscita di NARMA-10 alimentato dall'ingresso | 0 perfetto, 1 come dire sempre la media |
| **L** | memoria lunga (centinaia di cicli) | media di accumulo, memoria di lavoro e ritmo, ognuno tagliato fra 0 e 1; `long_score` in `ga9.py` (prova 29) | 0–1 |
| **accumulo** (acc400) | contare le evidenze nel tempo | clic a caso a destra e a sinistra (probabilità 0,04 per ciclo ciascuno); r² della differenza destra − sinistra sugli ultimi 400 cicli | 0–1 |
| **mem. lavoro** (wm) | tenere a mente un simbolo nonostante i distrattori | 4 simboli, uno ogni 300–700 cicli, con rumore bianco come distrattore; accuratezza bilanciata nel dire l'ultimo simbolo, media delle fasce 200–400 e 400–700 cicli dopo il simbolo, riscalata con (acc − 0,25)/0,75 | 0 = caso (1 su 4), 1 = sempre giusto |
| **ritmo** (R_off) | continuare un ritmo nel silenzio | blocchi di 5 battiti di periodo 60 cicli seguiti da 3 periodi di silenzio; aggancio di fase R = \|media(e^{iΔφ})\| fra fase stimata e fase vera, solo nel silenzio (R_on: lo stesso durante i battiti) | 0 = nessuna informazione, 1 = fase perfetta |
| **EEG** | somiglianza a un EEG a riposo (solo misura, non entra nel punteggio) | `eegscore4.py` ([prova 8](esperimenti/2026-12-03-fitness-v4/README.md)) sull'attività media dei neuroni senza ingresso, ultimi 5.000 cicli: fondo 1/f^β con β 1–2 (peso 45%), un picco moderato (25%), entropia spettrale (15%), ampiezza a raffiche (15%), per due penalità (alternanze ciclo per ciclo, fondo piatto alle basse frequenze) | 0–1; il rumore bianco fa circa 0,3 |
| **picco** | oscillazione collettiva: un ritmo unico invece di uno spettro largo | quota della potenza nella riga spettrale più forte (5 bin, sopra 0,005 cicli⁻¹), sulle stesse tracce dell'EEG | 0–1; sopra 0,3 è una riga netta |

Come sono fatti i run:
- **compito base**: 31.000 cicli (i primi 1.000 scartati), ingresso u uniforme in [−1, 1]
  sul 20% dei neuroni, **1.000 neuroni letti scelti fra tutti**;
- **compiti lunghi**: accumulo 20.000 cicli, memoria 40.000, ritmo60 13.200, con **500
  neuroni letti fra quelli senza ingresso** (§7.2) e i primi 2.000 cicli scartati. Codice
  in `autcell/analysis/long_tasks.py`.

Controlli che compaiono nei README:
- **controllo** (compiti lunghi): lo stesso lettore sugli stati spostati di mezzo run
  rispetto ai bersagli. Deve dare il livello del caso (§7.2);
- **fermi / morti**: neuroni letti con attività costante, e quota di neuroni vivi
  (apoptosi, §3.4);
- **deriva**: le medie della prima e della seconda metà di una traccia non devono
  differire più di 0,5 deviazioni standard.

Nei GA (prova 29 in poi) la **fitness** è media − deviazione standard di (S v2 + L)/2 su
2 semi: premia le reti stabili.

**Prove precedenti.** Fino alla 28 il punteggio breve era **S** (v1) = media di
min(MC/25, 1), min(QC/12, 1), min(XC/12, 1) e 1 − NARMA, con MC sui ritardi fino a 50 e
QC, XC le capacità quadratica e incrociata (prova 12). Con i ritardi saturava, e la prova
28 lo ha sostituito con S v2. Le prove 24–28 riportano **(S + L)/2** con questo S. Le
prove 1–10 usano solo le fitness "da EEG" (v1–v4) e l'esponente di Lyapunov (§7.1).

---

### 7.4 Rapporto di ramificazione m (`autcell/analysis/branching.py`)

Stimatore a regressione multipla (MR) di Wilting e Priesemann (2018). Per ogni ritardo k si
calcola la pendenza `r_k` della regressione di A(t+k) su A(t), e si adatta `r_k = b · m^k`.
Il fattore `b` assorbe il sotto-campionamento: osservando solo una parte dei neuroni, la
pendenza a un passo sottostima m, mentre la stima MR resta corretta. `τ = −1 / ln m` è il
tempo, in cicli, in cui una perturbazione collettiva si spegne.

Lettura: m ≈ 1 critico, m ≈ 0,98–0,995 riverberante (corteccia a riposo), m ≪ 1 irregolare.
Senza correlazioni fra cicli (rumore bianco) la funzione restituisce m = 0. Il nostro neurone
è a tasso: su A(t) m misura la lentezza delle fluttuazioni collettive, non un conteggio di
impulsi.

Calibrazione (in `tests/test_branching.py`): su processi di ramificazione di Poisson con m noto
0,9, 0,98 e 0,995, sotto-campionati al 5% (3 semi, 40.000 cicli), la stima sbaglia al massimo
di 0,02 (0,98: 0,979–0,982); con m 0,98 osservato al 2% la pendenza a un passo dà meno di 0,88.
Con m 0,5 la stima è corretta solo osservando tutto il processo: al 5% le correlazioni sono
troppo deboli (r₁ ≈ 0,03) e la funzione restituisce 0 o 0,54. Su un AR(1) con m 0,99 l'errore
è sotto 0,005.

## 8. Parametri

| Sezione TOML | Parametro | Originale | Default | Note |
|---|---|---|---|---|
| `grid` | `shape` | `ncl+1` | `[32, 32, 32]` | dimensioni della griglia |
| | `levels` | `lv` | 1 | raggio dell'intorno |
| | `boundary` | — | `"periodic"` | o `"open"` |
| | `delays` | — | `"level"` | o `"unit"` (§2) |
| | `long_range` | — | 0 | connessioni lontane per neurone (§1.1) |
| | `long_min`, `long_max` | — | 4, 7 | distanze di Chebyshev |
| | `long_delays` | — | `"distance"` | o `"unit"` |
| | `long_seed` | — | 0 | |
| | `long_mode` | — | `"shared"` | o `"per_neuron"` (§1.1) |
| | `long_lambda` | — | 0 | scala esponenziale delle distanze; 0 = uniforme |
| | `delay_jitter` | — | 0 | ritardo in più, intero in [0, J] per sinapsi (§2) |
| | `delay_seed` | — | 0 | |
| `init` | `seed` | `seme` | 0 | |
| | `weight_mean` | `vmw` | 0,5 | |
| | `weight_spread` | `vw`/100 | 0,5 | variabilità relativa |
| | `inhibitory_fraction` | `in/(ec+in)` | 6/13 | o `excitatory_inhibitory` |
| | `sign_mode` | `r3$` | `"neuron"` | o `"synapse"` |
| | `theta0` | `s(0)/100` | 0,1 | |
| `neuron` | `mode` | `r2$` | `"amplitude"` | o `"frequency"` |
| | `gain` | `sga` | 6 | |
| | `slope` | `ar` | 2,5 | |
| | `refractory` | `pr` | 3 | ≥ 1 |
| | `threshold_rule` | — | `"multiplicative"` | o `"additive"` |
| | `spike_level` | 0,9 | 0,9 | |
| | `theta_min` | — | 0,001 | |
| | `threshold_step` | — | 0,1 | `α`, solo regola additiva |
| | `threshold_rate` | — | 1 | η, velocità della soglia moltiplicativa (§3.3) |
| | `threshold_leak` | — | 0 | λ, perdita della soglia verso θ₀ (§3.3) |
| | `fm_active_level` | 0,1 | 0,1 | solo modalità frequenza |
| | `membrane_alpha` | — | 1,0 | `α_m` in (0, 1], 1 = senza memoria |
| | `membrane_alpha_min` | — | 0 | se > 0: α log-uniforme in [min, `membrane_alpha`] per neurone |
| | `noise` | — | `"gauss"` | o `"poisson"`: tipo di rumore intrinseco (§3.6) |
| | `noise_sigma` | — | 0 | σ_n, ampiezza del rumore; 0 = spento |
| | `noise_rate` | — | 0 | probabilità per ciclo di un impulso (solo `"poisson"`) |
| `apoptosis` | `cycles` | `cla` | 50 | 0 = disattivata |
| | `net_level` | 1 | 1,0 | |
| | `theta_level` | 0,02 | 0,02 | |
| `plasticity` | `w_max` | 1 | 1,0 | |
| | `preserve_sign` | — | `true` | |
| `plasticity.hebb` | `enabled` | `ru` | `true` | |
| | `rate` | 0,01 | 0,01 | `η_H` |
| | `forget` | `e` | 0,5 | `λ = forget²` |
| | `every` | — | 1 | |
| `plasticity.kandel` | `enabled` | `rd` | `false` | |
| | `rate` | 1 | 0,01 | `η_K`, vedi §4.2 |
| | `every` | — | 1 | |
| `plasticity.retro` | `enabled` | `rt` | `false` | |
| | `decay` | `der` | 1,2 | > 1 |
| | `rate` | 1 | 0,001 | `η_R`, vedi §4.3 |
| | `every` | — | 1 | |
| `plasticity.normalize` | `enabled` | — | `false` | normalizzazione (§4.5) |
| | `every` | — | 1 | |
| | `target_e`, `target_i` | — | 0 | totali delle afferenze; 0 = valore atteso iniziale |
| `plasticity.three_factor` | `enabled` | — | `false` | Hebb a tre fattori (§4.6) |
| | `rate` | — | 0,01 | η₃ |
| | `tau_e`, `tau_y` | — | 20, 50 | cicli: traccia e media del postsinaptico |
| | `trace` | — | `"cubic"` | o `"linear"`, o `"noise"` (perturbazione dei nodi, richiede `noise_sigma` > 0) |
| `plasticity.temporal` | `enabled` | — | `false` | Hebb temporale (§4.7) |
| | `rate` | — | 0,01 | η_T |
| `synapse` | `stp` | — | `false` | plasticità a breve termine (§4.4) |
| | `U` | — | 0,2 | probabilità di rilascio a riposo |
| | `tau_f`, `tau_d` | — | 150, 20 | cicli: facilitazione e recupero delle risorse |
| | `nmda` | — | `false` | sinapsi lente (§3.7) |
| | `nmda_fraction`, `nmda_alpha` | — | 0,2, 0,05 | ρ e α_s |
| | `rall_base` | — | 1 | Rall semplificato (§3.8): base dell'attenuazione, 1 = spento |
| | `rall_generations`, `rall_seed` | — | 3, 0 | generazioni dei rami e seme della loro estrazione |
| `[[populations]]` | `name`, `region`, `axis`, `start`, `stop`, `fraction`, `sign` | — | lista vuota | tipi di neurone (§5.1) |
| | `gain`, `threshold_rate`, `membrane_alpha`, `membrane_alpha_min`, `inhibitory_fraction`, `long_range` | — | ereditati | per popolazione |
| | `stp_U`, `stp_tau_f`, `stp_tau_d`, `input_scale` | — | ereditati, 1 | STP e scala della corrente esterna |
| `run` | `steps` | `y1` | 1000 | |
| | `histogram_every` | — | 100 | |
| | `checkpoint_every_s` | — | 600 | secondi |
| | `electrodes` | `el` | `[]` | lista di `[i, j, k]` |
| | `record_electrode_weights` | — | `false` | |
| | `weight_stats_every` | — | 1 | ogni quanti cicli misurare \|w\| medio (§7) |
| | `backend` | — | `"numpy"` | o `"numba"`, `"mlx"` (§6.1) |

I default di `init`, `neuron` e `apoptosis` sono quelli della prima configurazione
che la documentazione originale riporta come caotica (lato 6, `lv` 1, pendenza 2,5,
refrattario 3, apoptosi 50, pesi 0,5 ± 50%, dimenticanza 0,5, guadagno 6,
retrodiffusione 1,2, rapporto 7/6, solo Hebb, seme 2, ampiezza, tipo 2): vedi
`configs/autcell2002.toml`.

---

## 9. Differenze rispetto all'originale (riepilogo)

| Aspetto | Originale | Qui |
|---|---|---|
| Aritmetica | interi 16 bit, scale 10⁴ e 10² | `float32` in unità reali |
| Ritardi nella plasticità | slot fisici del buffer | stessi ritardi dell'attivazione |
| Kandel | indici dei livelli scambiati | formula vettoriale `M · Q` |
| Retrodiffusione | seconda parte con indici errati | diffusione esplicita del campo `C` |
| Neuroni morti | emettono le ultime attività | emettono 0, sinapsi congelate |
| Soglia | può bloccarsi a 0 | limite inferiore `θ_min`, regola alternativa |
| Membrana | risposta istantanea | opzionale con memoria (`membrane_alpha`) |
| Segno dei pesi | preservato solo di fatto | `preserve_sign` esplicito |
| Tassi di Kandel e retrodiffusione | saturano i pesi in pochi cicli | ridotti (0,01 e 0,001) |
| Griglia | solo cubo periodico | `n0×n1×n2`, bordi periodici o aperti |
| Aggiornamento | sequenziale | sincrono, vettoriale |
| Generatore casuale | `RND` QuickBASIC | `numpy.random.Generator` (PCG64); rumore con un hash a contatore |
| I/O | file binari `.UC3`/`.A0x` | `.npz` + `.json` |
| Ritardi | uno per livello | anche eterogenei per sinapsi, e connessioni lontane |
| Tipi di neurone | uno | popolazioni con parametri propri (§5.1) |
| Sinapsi | solo pesi | anche facilitazione/depressione (§4.4) e componente lenta (§3.7) |
| Ingresso spontaneo | nessuno | rumore intrinseco opzionale (§3.6) |
| Apprendimento | Hebb, Kandel, retrodiffusione | più normalizzazione, tre fattori con premio, Hebb temporale (§4.5–4.7) |

---

## 10. Cronologia delle modifiche e motivazioni

| data | modifica | perché | esito |
|---|---|---|---|
| dic 2026, Fase 1 | riscrittura in unità reali, correzione dei difetti dell'originale (tabella §9) | riprendere il concept del 2002 su basi verificabili | 6³ storico caotico (λ ≈ +0,15), test sulle singole leggi |
| dic 2026, Fase 1 | tassi di Kandel e retrodiffusione ridotti a 0,01 e 0,001 | con i tassi dell'originale i pesi saturano a ±1 in poche decine di cicli, contro la documentazione del 2002 che descrive Kandel come legge lenta | pesi distribuiti senza saturare (§4.2–4.3) |
| dic 2026, Fase 1 | soglia additiva opzionale (§3.3) | la regola moltiplicativa impone un'attività media e schiaccia le fluttuazioni lente | libera le fluttuazioni ma crea alternanze di periodo 2: scartata dagli esperimenti |
| 3 dic 2026 | **membrana con memoria** `membrane_alpha` (§3.2) | nessun processo lento nel modello: niente fondo 1/f (β < 0) e alternanze di periodo 2 | con α ≈ 0,3 e guadagno più alto fondo 1/f (β 1,3–1,8), caos debole, stati up/down; zona di parametri stretta e fragile rispetto al seme |
| 3 dic 2026 | Lyapunov su tutto lo stato (§7.1) | la stima esplodeva in modalità frequenza e con la retrodiffusione | stime coerenti in tutte le modalità |
| 3 dic 2026 | presinaptici con alone, `weight_stats_every` (§6.1, §7) | il backend NumPy è limitato dalla banda di memoria | risultati identici bit per bit, 4–16% più veloce sul Pi 4, misure dei pesi più leggere |
| 3 dic 2026 | **backend Numba** (§6.1) | gli esperimenti richiedono molti run (più semi, run lunghi, reti grandi) | 5–7 volte più veloce di NumPy, statistiche uguali |
| 6 dic 2026 | **backend MLX** (§6.1) | reti più grandi (bRain) sulla GPU del Mac | stesso modello entro gli arrotondamenti (test contro NumPy); sulla GPU dell'M1 pari a Numba a 32³, +20% da 48³, con Numba insieme +50% di throughput; `BatchSimulation` per più reti insieme |
| 6 dic 2026 | **connessioni lontane** `grid.long_range` (§1.1) | un intorno denso più grande peggiora i compiti (prove 23–24); bRain chiede poche fibre lunghe con ritardo | esperimento 26 |
| 6 dic 2026 | **ritardi eterogenei** `grid.delay_jitter` (§2) | il ritmo con i ritardi uguali per livello è un orologio (prova 23); la memoria dell'ordine richiede linee di ritardo diverse | esperimento 27 |
| 9 dic 2026 | **sinapsi lente NMDA** `synapse.nmda` (§3.7) | memoria di lavoro bistabile nei modelli di Wang; passo M8 | convalida da fare |
| 9 dic 2026 | **Hebb temporale** `plasticity.temporal` (§4.7) | l'ordine delle sequenze si ricorda solo agli estremi (prova 25); passo M7 | convalida da fare |
| 9 dic 2026 | **Hebb a tre fattori** `plasticity.three_factor` (§4.6) | il modello non impara da un risultato (proposta del 5 dicembre); passo M6 | convalida da fare |
| 9 dic 2026 | **connessioni lontane per neurone** `grid.long_mode` (§1.1) | gli offset condivisi fanno un reticolo regolare, forse la causa delle oscillazioni con M = 5; passo M5 | convalida da fare |
| 9 dic 2026 | **normalizzazione omeostatica** `plasticity.normalize` (§4.5) | Hebb lega la forza dei pesi all'attività media; SORN usa intrinseca + Hebb + normalizzazione; passo M4 | convalida da fare |
| 9 dic 2026 | **plasticità a breve termine** `[synapse]` (§4.4) | manca un magazzino di memoria intermedio (Mongillo e colleghi 2008); passo M3 | convalida da fare |
| 9 dic 2026 | **tipi di neurone** `[[populations]]` (§5.1) | le due popolazioni (prove 31–37) vivevano in uno script; passo M2 della proposta del 9 dicembre | baseline 5 e 6 dalla configurazione, identiche bit per bit |
| 9 dic 2026 | **rumore intrinseco** `neuron.noise_sigma` (§3.6) e misura **m** (§7.4) | la baseline 5 senza ingresso si congela (prova 36); passo M1 della proposta `2026-12-09-modello-completo.md` | convalida in corso |
| 10 dic 2026 | **strato d'uscita plastico** `autcell.output_layer` (§4.8) | la regola a tre fattori nel cubo non impara da un premio (prova 40: poca leva, oblio di Hebb, zero assorbente); passo M6b | prova 44: impara in 60–100 prove, anche con premio ritardato e decisione 100 cicli dopo; inversione su 3 semi su 4 |
| 10 dic 2026 | uscita plastica: `scala` dell'esplorazione e `decay` dei pesi (§4.8) | dopo un'inversione la regola si ferma se la rete sbaglia sempre (prova 44) | prova 45: λ 0,01 riprende 12 inversioni su 12, la frustrazione da sola no; il decadimento costa con la decisione 100 cicli dopo (0,70 contro 0,98) |
| 10 dic 2026 | uscita plastica: `gate` del decadimento in `reward` (§4.8) | decadere solo quando il premio è prevedibile, per non ostacolare l'apprendimento | prova 46: λ 0,03 se \|R̄\| ≥ 0,9 riprende 12 inversioni su 12 in 50–75 prove; sulla memoria lunga crolla appena il cancello si apre |
| 11 dic 2026 | uscita plastica: pesi a due scale `W_lento` (`rate_lento`, `gate_lento`, `consolida`) (§4.8) | conservare la memoria lunga mentre la parte rapida decade | prova 47: le due scale peggiorano (10–11 inversioni su 12); λ 0,03 solo se R̄ ≤ −0,9 con un solo W: 12 su 12 e 0,98 sulla memoria lunga |
| 11 dic 2026 | uscita plastica: nessuna modifica al codice, regola consigliata λ 0,1 se R̄_s ≤ −0,8 (§4.8) | riprendere più in fretta quando la rete è bloccata | prova 48: caso bloccato 166 prove contro 237, nessun costo sulla memoria lunga; con un cambio ogni 150 prove il limite è la latenza di R̄ |
| 11 dic 2026 | uscita plastica: `normalizza`, ingresso diviso per la deviazione standard mobile di ogni neurone (§4.8) | l'uscita trova solo la direzione dominante, lo stimolo presente (prova 50) | prova 52: primo stimolo 6/6 in 115–177 prove sulla baseline 7 (senza: mediana 319); XOR ancora no |
| 12 dic 2026 | **strato di espansione** `Espansione` fra cubo e uscita (§4.8) | lo XOR non ha una direzione propria negli stati del cubo e una lettura lineare si ferma su 3 sequenze su 4 (prova 52) | prova 53: XOR 6/6 con 1.000 unità e f 20–30% (243–286 prove), d′ 0,2–0,7 → 5,3; regole facili ~2× più lente |
| 30 dic 2026 | **regola delta con insegnante dal premio** nella lettura (§4.8, negli script) | la perturbazione dei nodi non impara compiti che gli stati contengono (prova 62) | prova 63: casi stabili 47/48 contro 26/48 sugli otto compiti a tre stimoli, parità 0,94; nuova lettura di riferimento |
| 31 dic 2026 | **Rall semplificato** `synapse.rall_base`, `rall_generations`, `rall_seed` (§3.8) | approssimare l'attenuazione dendritica dell'equazione del cavo come `base^livello` (idea di Francesco, proposta del 30 dicembre); il livello è una generazione del ramo a caso, perché nella baseline 7 le sinapsi locali sono tutte a distanza 1 | prova 64: U rovesciata con l'ottimo a 1,1–1,3 (lettura solo cubo 26/48 casi stabili contro 18, decodificatore con poche prove più rapido, batteria 0,780 contro 0,775); base 2 rompe la memoria di lavoro (0,44) e allunga MC300 (91 contro 62); spento di default |
| 1 gen 2027 | consolidamento per peso e **proiezione ortogonale** nella lettura (§4.8, negli script) | la regola delta dimentica del tutto un dominio imparato prima; idea di Francesco: un ramo saturo con errore basso non dimentica più | prova 65: il consolidamento per peso protegge solo bloccando (0,21 / 0,99 o 0,65 / 0,61); la proiezione tiene entrambi i domini (1,00 / 1,00); non locale |

Prossime modifiche proposte (adattamento lento, eterogeneità tra neuroni): vedi
[`proposte/2026-12-03-processi-lenti.md`](proposte/2026-12-03-processi-lenti.md).

## 11. Riferimenti

Le fonti dei metodi di misura (§7). Il modello di neurone viene dall'originale AutCell
(§9); le proposte hanno i loro riferimenti nei rispettivi file in `proposte/`.

**Reservoir computing: rete fissa, solo il lettore lineare allenato (§7.2)**
- H. Jaeger (2001), *The "echo state" approach to analysing and training recurrent
  neural networks*, GMD Report 148, German National Research Center for Information
  Technology. Le echo state network.
- W. Maass, T. Natschläger, H. Markram (2002), *Real-time computing without stable
  states: a new framework for neural computation based on perturbations*, Neural
  Computation 14(11): 2531–2560. La liquid state machine: la stessa idea con neuroni a
  impulsi, come modello di circuito corticale; è la più vicina ad AutCell.
- M. Lukoševičius, H. Jaeger (2009), *Reservoir computing approaches to recurrent neural
  network training*, Computer Science Review 3(3): 127–149. Rassegna.
- M. Lukoševičius (2012), *A practical guide to applying echo state networks*, in
  G. Montavon, G. B. Orr, K.-R. Müller (a cura di), Neural Networks: Tricks of the Trade,
  2ª ed., LNCS 7700, Springer, pp. 659–686. La ricetta che seguiamo: stati normalizzati,
  regressione ridge, test su un tratto di tempo successivo a quello di allenamento.

**Rumore, regime riverberante e plasticità a breve termine (§3.6, §4.4, §7.4)**
- E. M. Izhikevich (2006), *Polychronization: computation with spikes*, Neural Computation
  18(2): 245–282. Ritardi più plasticità asimmetrica nel tempo (§4.7).
- X.-J. Wang (2001), *Synaptic reverberation underlying mnemonic persistent activity*, Trends
  in Neurosciences 24(8): 455–463. La corrente NMDA lenta nella memoria di lavoro (§3.7).
- J. Wilting, V. Priesemann (2018), *Inferring collective dynamical states from widely
  unobserved systems*, Nature Communications 9: 2325. Lo stimatore MR.
- J. Wilting, V. Priesemann (2019), *Between perfectly critical and fully irregular: a
  reverberating model captures and predicts cortical spike propagation*, Cerebral Cortex
  29(6): 2759–2770. Il regime riverberante.
- J. Zierenberg, J. Wilting, V. Priesemann (2018), *Homeostatic plasticity and external input
  shape neural network dynamics*, Physical Review X 8: 031018. L'ingresso esterno decide il
  regime.
- M. Tsodyks, H. Markram (1997), *The neural code between neocortical pyramidal neurons
  depends on neurotransmitter release probability*, PNAS 94(2): 719–723. Facilitazione e
  depressione (§4.4).
- G. Mongillo, O. Barak, M. Tsodyks (2008), *Synaptic theory of working memory*, Science
  319(5869): 1543–1546. Memoria di lavoro dalla facilitazione.
- G. G. Turrigiano, K. R. Leslie, N. S. Desai, L. C. Rutherford, S. B. Nelson (1998),
  *Activity-dependent scaling of quantal amplitude in neocortical neurons*, Nature 391:
  892–896. Lo scaling omeostatico (§4.5).
- A. Lazar, G. Pipa, J. Triesch (2009), *SORN: a self-organizing recurrent neural network*,
  Frontiers in Computational Neuroscience 3: 23.
- N. Frémaux, W. Gerstner (2016), *Neuromodulated spike-timing-dependent plasticity, and theory
  of three-factor learning rules*, Frontiers in Neural Circuits 9: 85.
- T. Miconi (2017), *Biologically plausible learning in recurrent neural networks reproduces
  neural dynamics observed during cognitive tasks*, eLife 6: e20899. Traccia con f cubica e
  premio raro (§4.6).
- G. Bellec e colleghi (2020), *A solution to the learning dilemma for recurrent networks of
  spiking neurons*, Nature Communications 11: 3625. e-prop.
- C. Wellons (2018), *Prospecting for hash functions*, nullprogram.com. L'hash `lowbias32`.

(Scritti a memoria come gli altri; volumi e pagine da verificare.)

**Misure**
- H. Jaeger (2002), *Short term memory in echo state networks*, GMD Report 152.
  Definizione della memory capacity (MC, §7.2).
- A. F. Atiya, A. G. Parlos (2000), *New results on recurrent network training: unifying
  the algorithms and accelerating convergence*, IEEE Transactions on Neural Networks
  11(3): 697–709. Il compito NARMA.
- N. Bertschinger, T. Natschläger (2004), *Real-time computation at the edge of chaos in
  recurrent neural networks*, Neural Computation 16(7): 1413–1436. Il calcolo migliore
  al bordo del caos (scoperta 3 del diario).
- A. E. Hoerl, R. W. Kennard (1970), *Ridge regression: biased estimation for
  nonorthogonal problems*, Technometrics 12(1): 55–67. La regressione ridge del lettore.

**Strato di espansione (§4.8, prova 53)**
- D. Marr (1969), *A theory of cerebellar cortex*, Journal of Physiology 202(2): 437–470.
- J. S. Albus (1971), *A theory of cerebellar function*, Mathematical Biosciences 10(1–2): 25–61.
- A. Litwin-Kumar, K. D. Harris, R. Axel, H. Sompolinsky, L. F. Abbott (2017), *Optimal degrees of
  synaptic connectivity*, Neuron 93(5): 1153–1164. Espansione sparsa con pochi ingressi per unità.
- T. M. Cover (1965), *Geometrical and statistical properties of systems of linear inequalities
  with applications in pattern recognition*, IEEE Transactions on Electronic Computers EC-14(3):
  326–334. Più dimensioni non lineari rendono separabile ciò che non lo era (a memoria).
- A. Rahimi, B. Recht (2007), *Random features for large-scale kernel machines*, NIPS 20. Feature
  casuali fisse con lettura lineare (a memoria).
- A. Gidon e colleghi (2020), *Dendritic action potentials and computation in human layer 2/3
  cortical neurons*, Science 367(6473): 83–87. Un solo neurone umano calcola lo XOR con i suoi
  dendriti: l'espansione come rami dendritici (prova 60).

**Lettura combinata e peso del cubo adattivo (§4.8, prove 56–59)**
- J. Nagumo, A. Noda (1967), *A learning method for system identification*, IEEE Transactions on
  Automatic Control 12(3): 282–287. Il passo diviso per |x|² (NLMS): ingressi affiancati vanno
  bilanciati in potenza (prova 56; a memoria).
- A. J. Yu, P. Dayan (2005), *Uncertainty, neuromodulation, and attention*, Neuron 46(4): 681–692.
  Incertezza attesa (acetilcolina) e inattesa (noradrenalina) dopo un cambio di contesto.
- S. Bouret, S. J. Sara (2005), *Network reset: a simplified overarching theory of locus coeruleus
  noradrenaline function*, Trends in Neurosciences 28(11): 574–582. Un segnale fasico ai cambi
  riorganizza le reti bersaglio.
- M. R. Nassar, R. C. Wilson, B. Heasly, J. I. Gold (2010), *An approximately Bayesian delta-rule
  model explains the dynamics of belief updating in a changing environment*, Journal of
  Neuroscience 30(37): 12366–12378. Tasso di apprendimento che cresce dopo un punto di cambio.

**Informazione negli stati e lettura (prova 62)**
- H. Jaeger (2001), *The "echo state" approach to analysing and training recurrent neural networks*,
  GMD Report 148; J. Dambre, D. Verstraeten, B. Schrauwen, S. Massar (2012), *Information processing
  capacity of dynamical systems*, Scientific Reports 2: 514. Capacità di memoria e di calcolo
  misurate con decodificatori lineari sugli stati (a memoria).
- R. J. Williams (1992), *Simple statistical gradient-following algorithms for connectionist
  reinforcement learning*, Machine Learning 8: 229–256; J. Werfel, X. Xie, H. S. Seung (2005),
  *Learning curves for stochastic gradient descent in linear feedforward networks*, Neural
  Computation 17: 2699–2718. La stima del gradiente per perturbazione è rumorosa e il rumore cresce
  con il numero di ingressi (a memoria).

**Errore locale nella lettura (§4.8, prova 63)**
- B. Widrow, M. E. Hoff (1960), *Adaptive switching circuits*, IRE WESCON Convention Record 4:
  96–104. La regola delta (a memoria).
- R. Urbanczik, W. Senn (2014), *Learning by the dendritic prediction of somatic spiking*, Neuron
  81(3): 521–528. Plasticità locale da compartimento dendritico e soma; in forma a frequenze è la
  regola delta (a memoria).
- A. G. Barto, P. Anandan (1985), *Pattern-recognizing stochastic learning automata*, IEEE
  Transactions on Systems, Man, and Cybernetics 15(3): 360–375. Regola associative reward-penalty:
  il premio fa da insegnante (a memoria).
- Y. Hu, N. S. Glatz, L. M. Palmer (2026), *Local processors: Active dendrites and artificial
  intelligence*, Current Research in Neurobiology 11: 100169, doi:10.1016/j.crneur.2026.100169.
  Review: errore locale apicale/basale, plasticità strutturale, codice sparso.

**Scultura dell'espansione (§4.8, prova 60)**
- A. R. Mahmood, R. S. Sutton (2013), *Representation search through generate and test*, AAAI
  Workshop on Learning Rich Representations from Low-Level Sensors (WS-13-12). Feature casuali,
  utilità dal peso in uscita, sostituzione delle meno utili: la stessa regola della prova 60.
- S. Dohare, J. F. Hernandez-Garcia, Q. Lan, P. Rahman, A. R. Mahmood, R. S. Sutton (2024),
  *Loss of plasticity in deep continual learning*, Nature 632: 768–774. Reinizializzare le unità
  poco usate mantiene la capacità di riadattarsi ai cambi di compito (continual backprop).
- P. Poirazi, B. W. Mel (2001), *Impact of active dendrites and structural plasticity on the memory
  capacity of neural tissue*, Neuron 29(3): 779–796. Dendriti non lineari e plasticità strutturale
  aumentano la capacità di un neurone.
- D. C. Mocanu e colleghi (2018), *Scalable training of artificial neural networks with adaptive
  sparse connectivity inspired by network science*, Nature Communications 9: 2383. Potatura e
  ricrescita delle connessioni (a memoria).
- N. S. Burghardt, E. H. Park, R. Hen, A. A. Fenton (2012), *Adult-born hippocampal neurons
  promote cognitive flexibility in mice*, Hippocampus 22(9): 1795–1808. Neuroni nuovi e
  flessibilità.

**Uscita che rientra nella rete (idee per lo showcase, `showcase/IDEE.md`)**
- H. Jaeger, H. Haas (2004), *Harnessing nonlinearity: predicting chaotic systems and
  saving energy in wireless communication*, Science 304(5667): 78–80. Generazione di
  segnali in anello chiuso.
- D. Sussillo, L. F. Abbott (2009), *Generating coherent patterns of activity from
  chaotic neural networks*, Neuron 63(4): 544–557. FORCE: lettore allenato in tempo
  reale ad anello chiuso.

Riferimenti scritti a memoria il 6 dicembre 2026: autori, titoli e riviste sono sicuri;
volumi e pagine vanno ricontrollati prima di citarli in una pubblicazione.
