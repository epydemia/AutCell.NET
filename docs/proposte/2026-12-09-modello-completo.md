# Proposta: portare nel modello quello che si conosce (9 dicembre 2026)

Nata dalla richiesta di Daniele dopo la rassegna [`../letteratura.md`](../letteratura.md):
"fammi una proposta per includere tutto quello che si conosce nel modello attuale". La
[proposta "oltre"](2026-12-09-oltre.md) elenca **esperimenti**. Questa invece dice che cosa
cambiare **nel modello** (`docs/model.md`, `autcell/`): quali meccanismi noti entrano, con
quale formula, quale parametro e quale costo. Per ognuno indica anche quale prova lo convalida.

Stato: **proposta**, nulla è ancora nel codice.

I riferimenti nuovi rispetto a `letteratura.md` (Tsodyks e Markram 1997; Mongillo, Barak e
Tsodyks 2008; Turrigiano e colleghi 1998; Wang 2001) sono citati a memoria e vanno verificati.

## Regole per ogni aggiunta

Sono le stesse usate finora (membrana, soglia η/λ, connessioni lontane, ritardi eterogenei):

1. **Parametro opzionale, default spento.** Con i default la simulazione resta identica bit
   per bit a quella di oggi, e un test lo controlla.
2. **Prima NumPy**, che è il riferimento. Poi JAX, che ora è il backend dei GA su Kaggle, poi
   Numba e MLX. Ogni backend ha un test di confronto con NumPy.
3. **Una prova di convalida sulla baseline 5.** Si misurano batteria v2, ritmo v2, EEG,
   congelamento senza ingresso e tracce. Ogni aggiunta deve dimostrare il suo valore: se non
   migliora nulla, resta spenta.
4. **Una sezione in `model.md`** con formula, motivazione e riferimento, come le altre.

## Che cosa c'è già (e il precedente in letteratura)

| nel modello | dove | precedente |
|---|---|---|
| neurone a tasso con membrana che perde (α_m) | §3.2 | Wilson–Cowan; integratore con perdita |
| α eterogeneo per neurone | §3.2, prove 15 e 20 | Perez-Nieves e colleghi 2021 |
| soglia adattiva moltiplicativa (η, λ) | §3.3 | plasticità intrinseca (Triesch 2005, SORN 2009); adattamento della frequenza |
| Hebb con dimenticanza | §4.1 | Hebb; regola di Oja (in forma diversa) |
| Kandel e retrodiffusione (spente) | §4.2–4.3 | facilitazione eterosinaptica; ossido nitrico come messaggero diffuso |
| principio di Dale (`sign_mode = "neuron"`) | §5 | Dale |
| ritardi di un ciclo per livello, eterogenei per sinapsi | §2 | ritardi assonali (Izhikevich 2006) |
| connessioni lontane rade con ritardo | §1.1 | LSM (Maass 2002); piccolo mondo |
| apoptosi | §3.4 | morte neuronale dipendente dall'attività |
| due popolazioni (classe `Mista`) | **solo negli script** delle prove 31–37 | Murray 2014; Chaudhuri 2015 |

## Che cosa entra, in ordine di priorità

### M1. Rumore di fondo intrinseco (priorità massima)

**Perché.** La baseline 5 senza ingresso si congela (prova 36). Il cervello non è mai senza
ingresso: un'attività sinaptica casuale arriva sempre. La forza di quell'ingresso decide il
regime: raffiche, riverberante o irregolare (Zierenberg e colleghi 2018). Il regime
riverberante è quello della corteccia a riposo (Wilting e Priesemann 2019). Senza rumore
non ci sono né attività spontanea né EEG a riposo, e il "ritmo nel silenzio" resta un orologio.

**Formula.** Un termine nel potenziale, indipendente per neurone e per ciclo:

```
net(i, t) = g · Σ_a w[a, i] · u[a, i] + I_ext(i, t) + σ_n · ξ(i, t)
```

`ξ` è gaussiano standard. In alternativa si usano impulsi di Poisson con frequenza `ν_n`
(`neuron.noise = "gauss" | "poisson"`, `noise_sigma`, `noise_rate`).

**Il punto delicato è la riproducibilità fra backend.** Un generatore diverso per ogni
backend romperebbe i confronti con NumPy. Proposta: un generatore **a contatore**, cioè
un hash intero di (seme, t, i), per esempio un Philox ridotto o "squares". Si scrive uguale
in NumPy, Numba, JAX e MLX, dà gli stessi numeri ovunque e non aggiunge stato, quindi la
ripresa da checkpoint resta esatta.

**Costo.** Basso: un hash e una trasformazione per neurone per ciclo.

**Convalida.** Prima va scritta la misura del rapporto di ramificazione m, calibrata su
processi sintetici. Poi la prova 1 di "oltre": ampiezza del rumore × guadagno, con il
rumore acceso anche durante i compiti.

### M2. Tipi di neurone nel nucleo: popolazioni, interneuroni, gradienti (priorità alta)

**Perché.** Le due popolazioni sono il risultato più forte (prove 31–35), ma vivono in uno
script (`popolazioni.Mista`) che i GA modificano al volo. È fragile: ogni backend nuovo
deve imparare a copiarle, come si è visto con MLX e JAX. Inoltre la letteratura indica altre
due strutture che con lo stesso meccanismo costano quasi nulla:
- **interneuroni inibitori con una dinamica propria**. Oggi un neurone inibitorio differisce
  solo per il segno. Negli interneuroni veri la membrana è più veloce e il guadagno diverso,
  ed è da lì che nascono i ritmi (Brunel 2000; masse neurali di Jansen e Rit 1995;
  gamma "PING");
- **un gradiente di scale di tempo** lungo un asse, invece di due lastre (Chaudhuri e
  colleghi 2015). È la proposta 4 di "oltre".

**Forma.** Una sezione TOML `[[popolazioni]]`, già elencata fra le cose aperte. Ogni tipo
ha:
- una frazione o una regione: lastre, scacchiera, a caso o gradiente lungo un asse;
- un segno: eccitatorio, inibitorio o misto (Dale per tipo invece che a caso);
- valori propri di `gain`, intervallo di α, `threshold_rate`, M delle connessioni lontane
  e frazione di inibitorie.

Le mappe per neurone (`gain_map`, `th_rate_map`, `alpha`) esistono già in tutti i backend
(PR #41 e #43). Si aggiunge solo chi le costruisce dalla configurazione. Il gradiente è
un'interpolazione dei parametri fra due tipi lungo un asse.

**Costo.** Quasi nullo in simulazione: è una costruzione. `Mista` diventa un caso della
configurazione, e un test controlla che dia gli stessi numeri della prova 33.

**Convalida.** Prima la baseline 5 rifatta dalla configurazione, con stessi numeri. Poi
interneuroni veloci (E/I separati) contro il segno casuale di oggi, guardando ritmo
spontaneo con M1, picchi dello spettro e batteria. Poi il gradiente contro le due lastre.

### M3. Plasticità a breve termine: facilitazione e depressione (priorità alta)

**Perché.** È il meccanismo noto che manca di più. Nelle sinapsi vere l'efficacia cambia
in centinaia di millisecondi a seconda dell'attività recente: depressione per esaurimento
delle risorse, facilitazione per il calcio residuo (Tsodyks e Markram 1997). Mongillo,
Barak e Tsodyks (2008, *Science*) mostrano che la facilitazione basta a tenere una memoria
di lavoro **senza attività persistente**, cioè un terzo magazzino, fra la membrana (veloce)
e la soglia e Hebb (lenti). Nei reservoir aumenta la memoria su scale intermedie.

**Formula** (per neurone presinaptico: tutte le sue sinapsi efferenti condividono x e u,
la semplificazione standard):

```
u(j) ← u(j) + (U − u(j)) / τ_f + U · (1 − u(j)) · y(j)       facilitazione
x(j) ← x(j) + (1 − x(j)) / τ_d − u(j) · x(j) · y(j)          depressione (risorse)
p[a, i] = y(i + d_a, t − ℓ_a) · u · x   (del presinaptico, ritardati come y)
```

I parametri sono `synapse.stp = false | true`, `U`, `tau_f`, `tau_d`, anche per tipo di
neurone (M2): nella corteccia le sinapsi E→E deprimono e quelle verso alcuni interneuroni
facilitano.

**Costo.** Due variabili per neurone. Il buffer dei ritardi conserva `y·u·x` invece di `y`,
quindi la memoria non cresce. Basso, in tutti i backend.

**Convalida.** Memoria di lavoro e accumulo (la scala che STP dovrebbe coprire) nella
batteria v2, più il controllo "Hebb spento, soglia con perdita" della prova 22: la memoria
lunga regge se si tolgono gli altri due magazzini?

### M4. Normalizzazione sinaptica omeostatica (priorità media)

**Perché.** SORN (Lazar e colleghi 2009) trova che plasticità intrinseca, Hebb e
**normalizzazione** servono tutte e tre. Noi abbiamo le prime due. Lo scaling omeostatico
(Turrigiano e colleghi 1998) mantiene costante l'ingresso totale di un neurone. Oggi il
limite di Hebb è la dimenticanza (`|w| = ⟨p·y⟩/λ`), che lega forza delle sinapsi e attività
media. Con la normalizzazione Hebb **ridistribuisce** i pesi invece di gonfiarli o
spegnerli, ed è il presupposto delle regole che imparano (M6, M7).

**Formula** (ogni `every` cicli, separatamente per afferenti eccitatorie e inibitorie):

```
w[a, i] ← w[a, i] · W_E / Σ_{a: w>0} w[a, i]       e lo stesso per le inibitorie con W_I
```

con `plasticity.normalize = false | true`, `every` e `W_E`, `W_I` presi dai valori iniziali
se non dati. Con la normalizzazione la dimenticanza si può spegnere.

**Costo.** Una somma su K per neurone. Basso.

**Convalida.** Batteria e tracce su 16³ e 32³. Domanda: con la normalizzazione la rete
resta al bordo del caos su più semi, e per più valori del guadagno (robustezza, il
problema delle prove 8–10)?

### M5. Connessioni lontane diverse per ogni neurone (priorità media)

**Perché.** Oggi gli M offset lontani sono **gli stessi per tutti i neuroni** (§1.1): una
scelta per semplicità di codice, che rende la rete un reticolo regolare anche sulle
lunghe distanze. Le oscillazioni collettive viste con M = 5 (prova 29, periodo ~40 cicli;
25/75 a 32³, ~120 cicli) potrebbero venire proprio da lì. Nel cervello e nella LSM le
connessioni lontane sono casuali per neurone, con probabilità che cala con la distanza.

**Forma.** `grid.long_mode = "shared"` (oggi) oppure `"per_neuron"`. Con `per_neuron` ogni
neurone ha i suoi M presinaptici lontani, estratti con una probabilità che cala con la
distanza (esponenziale, `long_lambda`), e una tabella di indici `M × N`. Il ritardo resta
la distanza (più il jitter).

**Costo.** Medio. Una lettura indicizzata per le sole M sinapsi lontane, come già fanno
i ritardi eterogenei. In JAX la tabella è condivisa fra le reti del batch se hanno lo
stesso `long_seed`.

**Convalida.** Le famiglie con M = 5 della prova 29 e la 25/75 della prova 32, sui semi che
oscillavano: l'oscillazione sparisce? E la memoria lunga, che le lontane avevano tolto
nella prova 26, cambia?

### M6. Hebb a tre fattori con tracce di eleggibilità (priorità media, dopo M1 e M4)

**Perché.** Il modello ricorda ma non impara da un risultato: tutto l'apprendimento è nel
lettore esterno. La teoria delle regole a tre fattori (Frémaux e Gerstner 2016) e la sua
versione con premio raro e ritardato (Miconi 2017) sono il modo biologico di farlo, ed
e-prop (Bellec e colleghi 2020) mostra che si avvicinano alla retropropagazione nel tempo.
È la [proposta del 5 dicembre](2026-12-05-tre-fattori.md), che ora diventa una parte del
modello.

**Formula.**

```
e[a, i] ← (1 − 1/τ_e) · e[a, i] + f(p[a, i] · y(i) − ⟨p·y⟩)     traccia (Miconi: f supralineare)
Δw[a, i] = η_3 · M(t) · e[a, i] · sgn(w[a, i])
```

`M(t)` è un neuromodulatore globale (premio meno la sua media), impostato da fuori come
`Simulation.ext` (`Simulation.modulator`). I parametri sono `plasticity.three_factor`,
`rate`, `tau_e`.

**Costo.** Una traccia per sinapsi, cioè la stessa memoria dei pesi. Su GPU va bene, sul
Pi a 32³ raddoppia la memoria.

**Convalida.** Prima un compito che si impara solo con il premio (associazione con
contesto, come Miconi), poi il ritmo v2 ad anello chiuso. Il rumore di M1 serve come
esplorazione.

### M7. Hebb temporale, per l'ordine (priorità bassa)

**Perché.** La prova 25 ha trovato l'ordine delle sequenze solo agli estremi, e Hebb
simmetrico con i ritardi non l'ha migliorato. Izhikevich (2006) ottiene i gruppi
"policroni" con ritardi e una plasticità **asimmetrica nel tempo** (STDP). Con neuroni a
tasso, l'equivalente è una regola che premia "prima il presinaptico, poi il
postsinaptico".

**Formula.**

```
Δw[a, i] = η_T · sgn(w) · ( p[a, i](t − 1) · y(i, t) − p[a, i](t) · y(i, t − 1) )
```

Ha un solo parametro (`plasticity.temporal`) e il buffer dei ritardi contiene già `p(t−1)`.

**Costo.** Basso.

**Convalida.** La prova 25 (sequenze), con i ritardi eterogenei.

### M8. Sinapsi lente (NMDA) (priorità bassa)

**Perché.** La memoria di lavoro nei modelli di Wang (2001) poggia su una corrente
sinaptica lenta (NMDA, ~100 ms) che dipende dal potenziale postsinaptico, il che la rende
non lineare e capace di bistabilità. Da noi una parte di questo ruolo la fa già α piccolo.
Va provata solo se M3 non basta.

**Formula.** Una seconda componente dell'ingresso, `s ← s + (net_E − s)·α_s`, sommata con
peso `ρ · σ(V)`. I parametri sono `synapse.slow_fraction` e `slow_alpha`.

**Costo.** Una variabile per neurone.

## Che cosa resta fuori dal modello, e dove va invece

| meccanismo | dove va | perché |
|---|---|---|
| retroazione dell'uscita (FORCE, Sussillo e Abbott 2009; innate training, Laje e Buonomano 2013) | `autcell/analysis/`: un lettore ad anello chiuso che usa `ext` | è un protocollo di addestramento, non una proprietà del neurone |
| FOOOF/specparam (Donoghue 2020), rapporto di ramificazione m (Wilting e Priesemann), IPC (Dambre 2012) | `autcell/analysis/` | sono misure |
| costo delle connessioni (Clune e colleghi 2013), curriculum alla Avida, MAP-Elites | negli script dei GA | sono fitness e ricerca, non dinamica |
| embriologia, ecologia, multiverso (bRain) | fase C–D del piano | sono modelli **sopra** il modello |

## Che cosa non includere, almeno ora

- **Neuroni a impulsi** (LIF, Izhikevich) e STDP esatta. Cambierebbero la natura del modello
  (a tasso, dal 1990) e invaliderebbero 37 esperimenti di confronto. M7 è il compromesso.
- **Modelli a conduttanza, dendriti, glia.** Troppi parametri per quello che chiediamo
  (memoria, calcolo, EEG), e nessuna prova che servano a questa scala.
- **Strati corticali dettagliati** (L2/3, L4, L5). Si possono già costruire con M2 (tipi e
  regioni) se un esperimento lo richiede, senza un meccanismo apposito.

## Ordine e stima

| passo | contenuto | codice (NumPy + JAX, poi Numba/MLX) | prova di convalida |
|---|---|---|---|
| 1 | **M1** rumore + misura m | 1 giorno | mappa rumore × guadagno (16³, Kaggle) |
| 2 | **M2** popolazioni nel nucleo | 1 giorno | baseline 5 identica; interneuroni veloci; gradiente |
| 3 | **M3** plasticità a breve termine | 1 giorno | batteria v2, togliere gli altri magazzini |
| 4 | **M4** normalizzazione | ½ giorno | robustezza su semi e guadagni |
| 5 | **M5** lontane per neurone | 1 giorno | i semi che oscillavano |
| 6 | **M6** tre fattori | 2 giorni | compito con premio; ritmo ad anello chiuso |
| 7 | M7, M8 solo se servono | ½ giorno ciascuna | sequenze; memoria di lavoro |

Poi, con tutto acceso dove serve, **un GA (o MAP-Elites) sui nuovi geni**. I geni candidati
sono σ_n, la quota e i parametri degli interneuroni, U/τ_f/τ_d e la normalizzazione, con
la batteria v2 e una misura del regime a riposo (m, FOOOF). Su Kaggle a 32³ costa poche ore
(prova 37).

## Che cosa ci si aspetta, alla fine

Con M1–M4 il modello conterrebbe tutti gli ingredienti dei modelli di reservoir biologici
noti (SORN, LSM, il regime riverberante, la memoria di lavoro sinaptica), più quelli nostri:
soglia moltiplicativa, apoptosi e due popolazioni. Con M6 imparerebbe da un premio. Ogni
pezzo si accende e si spegne, quindi si può misurare quanto contribuisce: è il controllo
contro gli imbrogli applicato al modello.
