# Esperimento 40, "imparare da un premio" (convalida di M6), 9–10 dicembre 2026

Versione: `507c21d` (branch `claude/convalida-m6`), Hebb a tre fattori (`plasticity.three_factor`,
[model.md §4.6](../../model.md)) con la traccia nuova `"noise"`. Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 12 run di apprendimento in 16 minuti, più la diagnosi (10 misure). Versione e
hardware sono in ogni riga di `premio16/run.jsonl` e `diagnosi16/diagnosi.jsonl`.

## Perché

Fino a qui la rete non impara niente da un risultato: tutto l'apprendimento "utile" sta nei
lettori esterni (regressioni lineari addestrate sulle tracce). Hebb e la soglia modellano la rete
solo in base a quello che le passa dentro, non in base a quello che serve. La regola a tre fattori
(passo M6 della [proposta del 9 dicembre](../../proposte/2026-12-09-modello-completo.md)) aggiunge
il pezzo mancante: un segnale globale di premio che dice ai pesi se l'ultima cosa fatta era giusta.
È il modo in cui la dopamina guida l'apprendimento nei gangli della base (Schultz 1997; Frémaux e
Gerstner 2016). Questa prova chiede se la regola, così com'è nel modello, fa imparare alla baseline 6
un compito semplice **solo con il premio**.

## Il compito nuovo: perché e come funziona

### Che cosa deve imparare

Un'associazione stimolo-risposta con due stimoli e due risposte, la più semplice che esista (è il
primo compito di Miconi 2017, senza il contesto):

- **stimoli**: A e B accendono ciascuno un 10% diverso dei neuroni (corrente C_IN·g = 0,3·g, come
  gli ingressi della batteria);
- **risposte**: due gruppi fissi di 100 neuroni, X e Y. La rete "risponde X" se l'attività media di
  X supera quella di Y più del solito (sotto);
- **giusto**: A→X e B→Y.

**Perché così.** Due stimoli e due risposte bastano per vedere se c'è apprendimento, e un
compito più ricco avrebbe reso più difficile capire che cosa non va. Le risposte sono gruppi di
neuroni della rete, non un lettore addestrato: se la rete impara, deve farlo cambiando i suoi pesi,
l'unica cosa che la regola tocca. È anche il modo in cui si misura nei lavori sul premio (Miconi
2017; Hoerzer e colleghi 2014).

### Una prova, passo per passo

1. **Stimolo** per 20 cicli (A o B a caso). Durante lo stimolo agisce l'**esplorazione** (sotto).
2. **Risposta**: d = ⟨y_X⟩ − ⟨y_Y⟩ mediata sugli ultimi 10 cicli dello stimolo. La rete risponde X
   se d > d̄, dove d̄ è la media mobile di d sulle ultime ~50 prove.
   *Perché la soglia mobile*: X e Y hanno attività di base diverse per caso; senza soglia mobile la
   rete risponderebbe sempre la stessa cosa all'inizio. Con d̄ la risposta dipende da come d cambia
   fra A e B, cioè proprio da quello che si vuole imparare.
3. **Premio** R = +1 se la risposta è giusta, −1 se no.
4. **Neuromodulatore** M = R − R̄_s, per un solo ciclo, subito dopo lo stimolo. R̄_s è la media mobile
   del premio per quello stimolo (~20 prove).
   *Perché sottrarre l'atteso*: è l'"errore di previsione del premio" della dopamina (Schultz 1997)
   ed è indispensabile. La prima versione della prova usava R̄ comune ai due stimoli; una rete
   deterministica sbaglia sempre allo stesso modo, R̄ va a −1 e M a 0: il segnale si spegne prima
   di insegnare qualcosa. R̄ per stimolo è la scelta standard (Frémaux e Gerstner 2016).
5. **Silenzio** per 20 cicli, così che la prova seguente parta da uno stato simile.

Ogni 50 prove una **sonda**: due prove per stimolo senza esplorazione e senza premio, che misurano
d_A − d_B. È la misura principale: se la rete impara, d_A − d_B cresce. L'accuratezza durante
l'apprendimento è meno utile, perché l'esplorazione la rende rumorosa.

### L'esplorazione: perché serve e come è fatta

Una regola che impara dal premio deve sapere *quale* variazione dell'attività ha portato al premio.
Se la rete risponde sempre allo stesso modo, non c'è niente da confrontare. La baseline 6 è quasi
deterministica (la stessa prova si ripete con una deviazione di ~10⁻³), quindi l'esplorazione va
aggiunta. Due modi, entrambi dalla letteratura:

- **sulle uscite** (`espl = "xy"`): a ogni ciclo dello stimolo si aggiunge una corrente casuale
  comune a tutto X e un'altra comune a tutto Y (σ 0,2·C_IN·g). È la "perturbazione" di Fiete e
  Seung (2006) e di Hoerzer e colleghi (2014), limitata ai neuroni che decidono la risposta.
  La traccia di eleggibilità standard e ← e·(1 − 1/τ_e) + p·(y − ȳ) la vede se ȳ è una media
  **breve** (τ_y 3 cicli). Con τ_y 50, come nel default, y − ȳ è dominato dall'accensione e dallo
  spegnimento dello stimolo, che non dicono nulla sulla risposta.
- **in tutta la rete** (`espl = "rumore"`): il rumore intrinseco di M1 (σ_n 0,01 su ogni neurone)
  con la traccia nuova `"noise"` (sotto).

### La traccia nuova `"noise"` (perturbazione dei nodi)

```
e[a, i] ← (1 − 1/τ_e) · e[a, i] + p[a, i] · z(i)
Δw[a, i] = η₃ · M · e[a, i] · sgn(w[a, i])
```

z(i) è il rumore intrinseco che il neurone i ha ricevuto in quel ciclo (§3.6 di model.md), noto
esattamente perché il generatore è a contatore.

**Perché.** Con la traccia p·(y − ȳ) la deviazione y − ȳ mescola tre cose: lo stimolo, la dinamica
della rete e la perturbazione. Solo l'ultima è correlata al premio in modo utile, le altre
aggiungono varianza. La traccia p·z tiene solo la perturbazione, ed è la stima "REINFORCE" del
gradiente del premio atteso rispetto ai pesi (Williams 1992), la regola di Fiete e Seung (2006):
in media Δw va nella direzione che aumenta il premio. Il prezzo è noto: la varianza della stima
cresce con il numero di sinapsi plastiche (Werfel, Xie e Seung 2005), e qui sono circa 127.000.
Richiede `neuron.noise_sigma > 0`; c'è in NumPy, Numba e JAX, con test di equivalenza.

**Alternative scartate.** e-prop (Bellec e colleghi 2020) richiede un segnale d'errore per
neurone d'uscita, cioè un insegnante, non un premio. La traccia cubica di Miconi (2017) seleziona
le coincidenze più forti; qui le perturbazioni sono piccole (~10⁻²) e il cubo le ridurrebbe a
~10⁻⁶, quindi non è stata provata.

### Le uscite: dove si mettono X e Y

- **`vicini`** (default): neuroni, fuori dagli ingressi, con almeno 2 presinaptici in A e 2 in B
  (~2.250 candidati, se ne prendono 200 a caso).
- **`caso`**: neuroni qualsiasi.

**Perché i vicini.** La regola cambia i pesi che entrano in X e Y. Se nelle afferenze di X non c'è
differenza fra A e B, nessuna regola locale può separare A da B. La diagnosi (sotto) mostra che
nella baseline 6 un neurone qualsiasi distingue A da B solo di ~0,006 di attività, mentre i vicini
degli ingressi ricevono la differenza direttamente.

## Condizioni

| condizione | traccia | esplorazione | η₃ | Hebb | uscite |
|---|---|---|---|---|---|
| controllo | — | sulle uscite | 0 | spento | vicini |
| traccia y−ȳ, esplorazione sulle uscite | lineare, τ_y 3 | sulle uscite, 0,2 | 3 | spento | vicini |
| idem, plastiche solo le afferenze di X e Y | idem | idem | 3 | spento | vicini |
| idem, uscite a caso | idem | idem | 3 | spento | caso |
| traccia rumore, σ 0,01 | `noise` | rumore intrinseco 0,01 | 10 | spento | vicini |
| idem con Hebb acceso | `noise` | idem | 10 | **acceso** | vicini |

Rete: baseline 6 completa (`configs/baseline6.toml`, due popolazioni) a 16³, semi 0–1, 400 prove
(16.000 cicli) dopo 1.000 cicli di riscaldamento. τ_e 20 cicli.

**Perché Hebb spento.** La diagnosi mostra che Hebb con l'oblio della baseline cancella in circa
300 cicli qualunque cambiamento dei pesi fatto da altri. L'ultima condizione lo verifica con la
regola vera.

**Perché "solo le afferenze di X e Y".** È un controllo, non una proposta di modello: limita la
regola a ~6.200 sinapsi invece di ~127.000. Se la varianza (Werfel e colleghi) è il problema, qui
si deve vedere apprendimento.

## Diagnosi (`diagnosi.py`)

Prima di giudicare la regola serve sapere se la rete *può* fare il compito, e quanto dura quello
che impara. Tre misure, semi 0–1, stesse reti e stessi stimoli delle prove.

**1. Dove c'è l'informazione.** Differenza di attività fra A e B, per neurone (mediana; d' è la
differenza divisa per la variabilità fra prove dello stesso stimolo, ~0,0015):

| neuroni | quanti | \|ȳ_A − ȳ_B\| mediana | 90° percentile | d' mediano |
|---|---|---|---|---|
| ingressi | 818 | 0,056 | 0,090 | 18 |
| vicini degli ingressi | 2.250 | 0,007 | 0,022 | 5,5 |
| resto | 1.025 | 0,006 | 0,017 | 4,7 |

Ogni neurone distingue A da B in modo affidabile (d' ≥ 4: la rete è quasi deterministica), ma di
pochissimo, e con segni diversi da un neurone all'altro. La media di 100 neuroni presi insieme (X o
Y) cancella quasi tutto: d_A − d_B parte da ±0,002.

**2. L'oracolo uniforme** (+30% a tutte le sinapsi eccitatorie verso X, −30% verso Y, a mano).
Senza Hebb lo spostamento medio di d resta (+0,095 per sempre), ma la differenza fra A e B torna a
0 in 240 cicli. Con Hebb anche lo spostamento sparisce: metà in ~250 cicli, tutto in ~1.500.
**L'oblio di Hebb cancella in poche centinaia di cicli qualunque cosa la regola a tre fattori
scriva nei pesi.**

**3. L'oracolo selettivo** (la soluzione "giusta": +30% a X←A e Y←B, −30% a X←B e Y←A). Sposta
d_A − d_B di solo **+0,006**. Senza Hebb resta; con Hebb si dimezza in ~500 cicli e sparisce in
~2.000. Anche la soluzione ideale, alla scala di cambiamento dei pesi che la regola produce, dà un
effetto piccolo: quattro volte la variabilità fra prove, ma molto meno dell'esplorazione (σ 0,2·C_IN·g
sulle uscite muove d di ~0,03).

## Risultati

![sintesi](premio_sintesi.png)

Tabella completa, con le sonde di ogni seme, in [`risultati.txt`](risultati.txt).

| condizione | sonda d_A − d_B: inizio → fine | accuratezza (ultime 50) | ⟨M·ξ⟩ | Δ[w(X←A) − w(X←B)] | Δ[w(Y←A) − w(Y←B)] | \|w\| |
|---|---|---|---|---|---|---|
| controllo (η₃ 0) | +0,0006 → +0,0009 | 0,46 | +0,93 | 0 | 0 | 0,484 |
| traccia y−ȳ, esplorazione sulle uscite | +0,0006 → −0,0010 | 0,44 | +0,52 | −0,041 | +0,021 | 0,420 |
| idem, solo le afferenze di X e Y | +0,0006 → −0,0018 | 0,43 | +0,38 | −0,061 | −0,003 | 0,476 |
| idem, uscite a caso | −0,0016 → +0,0004 | 0,46 | +0,35 | +0,006 | −0,027 | 0,438 |
| traccia rumore, σ 0,01 | +0,0006 → −0,0001 | 0,46 | — | −0,068 | −0,028 | **0,216** |
| idem con Hebb acceso | +0,0008 → −0,0005 | 0,53 | — | −0,028 | −0,025 | **0,131** |

La soluzione giusta ha Δ[w(X←A) − w(X←B)] positivo e Δ[w(Y←A) − w(Y←B)] negativo. ⟨M·ξ⟩ è la
correlazione fra il premio e l'esplorazione sulle uscite: positiva vuol dire che l'esplorazione
decide davvero la risposta (non si misura con il solo rumore intrinseco).

**1. Nessuna condizione impara.** Le sonde restano entro ±0,002, come il controllo, e l'accuratezza
resta al caso (0,43–0,53) su entrambi i semi.

**2. L'esplorazione funziona, la traccia no.** Il premio segue l'esplorazione (⟨M·ξ⟩ +0,35–0,93):
il segnale per imparare c'è. Ma con la traccia p·(y − ȳ) i pesi di X vanno nella direzione
**sbagliata** (−0,04 e −0,06). Il motivo probabile è nella formula: con ȳ media breve (τ_y 3), la somma nel
tempo di y − ȳ è circa τ_y volte la *variazione* di ȳ fra inizio e fine della finestra, non il suo
livello. La traccia misura quindi soprattutto lo spegnimento dello stimolo, che arriva proprio nel
ciclo del premio, e non l'esplorazione mediata sui 10 cicli della risposta.

**3. Con la traccia sul rumore i pesi si svuotano.** |w| scende da 0,48 a 0,22 (0,13 con Hebb). Con
`preserve_sign` una sinapsi che arriva a 0 resta 0, quindi passi casuali a media nulla, come quelli
della perturbazione dei nodi con tante sinapsi, la spingono a 0 senza ritorno. Il segnale utile
(oracolo selettivo: 0,006) è troppo piccolo per emergere da ~127.000 sinapsi in 400 prove
(Werfel e colleghi 2005).

**4. Tracce.** Attività media stabile in tutte le condizioni (0,26–0,29), nessun neurone morto,
nessuna oscillazione.

## Conclusione

M6, così com'è, **non fa imparare la baseline 6 da un premio**. Non è un errore di codice (i test e
⟨M·ξ⟩ mostrano che regola e segnale funzionano). Ci sono tre ostacoli, tutti misurati:

1. **la rete è poco sensibile ai pesi delle uscite**: anche la soluzione ideale sposta la risposta di
   0,006, perché ogni neurone distingue A da B di pochissimo e la media di un gruppo lo cancella;
2. **Hebb con l'oblio cancella** in 500–2.000 cicli quello che la regola scrive;
3. **i passi casuali svuotano i pesi** (zero assorbente con `preserve_sign`), e con ~127.000 sinapsi
   il segnale utile è sommerso.

Per avere una rete che impara da un premio servono scelte di modello, da decidere con Daniele
(riassunte anche nel diario):
- uscite con un lettore *nella rete*: un piccolo strato d'uscita, fuori dal cubo, con sinapsi
  plastiche dal cubo e senza soglia omeostatica (come Hoerzer e colleghi 2014). La regola agisce
  solo lì, dove c'è leva;
- la regola a tre fattori **al posto** di Hebb sulle sinapsi modulate, oppure un oblio più lento;
- passi che non svuotino i pesi: la normalizzazione M4, o pesi che possono attraversare lo 0 nelle
  sinapsi modulate.

La traccia `"noise"` resta nel modello: è la forma corretta della regola (REINFORCE), e servirà con
uno strato d'uscita piccolo, dove la varianza non è un problema.

## Rigenerare

```
# Pi 4, 16³
PYTHONPATH=../../.. python premio.py premio16 3
PYTHONPATH=../../.. python diagnosi.py diagnosi16
python premio.py premio16 --tabella > risultati.txt
```
