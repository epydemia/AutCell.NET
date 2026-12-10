# Esperimento 44, "uscita plastica" (passo M6b sulla baseline 6), 10 dicembre 2026

Versione: `aca2c8d` (branch `claude/m6-uscita`), il modello completo M1–M8 più lo strato d'uscita
plastico (`autcell/output_layer.py`, [model.md §4.8](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 32 run a 16³ in circa 1 ora e mezza. Versione e hardware sono in ogni riga
di `uscita16/run.jsonl`.

## Perché

Nella [prova 40](../2026-12-10-premio/README.md) la regola a tre fattori **dentro il cubo** non fa
imparare alla baseline 6 un'associazione da un premio, e la prova misura tre ostacoli:

1. **poca leva**: anche la soluzione ideale, calcolata a mano, sposta la risposta di 0,006;
2. **Hebb con l'oblio** cancella in 500–2.000 cicli quello che il premio scrive;
3. **lo zero assorbente**: con `preserve_sign` i passi casuali portano i pesi verso 0 e lì restano.

La proposta della prova 40 era di spostare l'apprendimento da premio **fuori dal cubo**, su un
piccolo strato d'uscita, lasciando il cubo com'è. È la divisione del lavoro dei modelli di
reservoir con apprendimento per rinforzo (Legenstein e colleghi 2010; Hoerzer e colleghi 2014): la
rete ricorrente fornisce una rappresentazione ricca e ritardata degli stimoli, e un lettore
impara per tentativi ed errori quale risposta dare. Questa prova verifica se funziona sul cubo, e
quanto: con un premio ritardato, con una decisione presa molto dopo lo stimolo (serve la memoria
del cubo) e quando la regola cambia (inversione).

## Il meccanismo nuovo: lo strato d'uscita plastico, perché e come funziona

**Che cos'è.** Due unità d'uscita lineari (X e Y) che leggono **tutti** i neuroni del cubo con
pesi W (2 × n). Non stanno nel cubo, non gli mandano nulla indietro e nessun'altra legge (Hebb,
soglia, normalizzazione) tocca W. La risposta della prova è l'unità con l'uscita più grande,
sommata sui cicli della finestra di decisione.

**Perché fuori dal cubo.** Risolve i tre ostacoli della prova 40 uno per uno: W legge l'intero
stato (la leva è piena, non una piccola differenza fra due gruppi di neuroni), nessuna legge di
oblio cancella W, e W può avere qualunque segno (niente zero assorbente). Il cubo resta un
reservoir: le sue capacità misurate dalla batteria non cambiano.

**La regola: perturbazione dei nodi** (Williams 1992, REINFORCE; Fiete e Seung 2006). A ogni ciclo:

```
x  = y − ȳ                    ingresso centrato; ȳ media mobile lenta per neurone (τ_x 1000)
a  = W · x + ξ                ξ ~ N(0, σ²) per unità, solo nella finestra di decisione
e  ← (1 − 1/τ_e) · e + ξ ⊗ x  traccia di eleggibilità, stessa forma di W
```

e quando arriva il premio, una volta per prova:

```
M  = R − R̄_s                  premio (±1) meno la sua media per stimolo (τ 20 prove)
W ← W + η · M · e / (σ² · s)  s = media mobile di |x|² nei cicli con esplorazione
```

L'idea: le uscite vengono perturbate con un rumore noto ξ. Se la perturbazione ha portato un
premio migliore del solito (M > 0) W si sposta nella sua direzione, se peggiore (M < 0) in quella
opposta. In media ΔW segue il gradiente del premio atteso, senza retropropagazione e senza sapere
quale fosse la risposta giusta. La varianza cresce con il numero di **unità perturbate** (qui 2),
non con quello delle sinapsi: è il motivo per cui la stessa regola applicata a ogni neurone del
cubo (prova 40, migliaia di nodi rumorosi) è senza speranza e qui no (Werfel, Xie e Seung 2005).

**Le scelte, una per una.**

- **Ingresso centrato** (x = y − ȳ): l'attività del cubo ha media ~0,28 su ogni neurone; senza
  centrarla, quasi tutta la traccia sarebbe il livello medio, uguale per A e B, e W imparerebbe
  soprattutto un termine costante.
- **Normalizzazione** per σ² · s: rende η indipendente dal numero di neuroni (n = 4.096 a 16³) e
  dall'ampiezza del rumore. Con η 0,05 un premio sposta l'uscita di una quantità dell'ordine di σ.
  s si aggiorna solo nei cicli con esplorazione, cioè quelli che entrano nella traccia (con s
  calcolato su tutti i cicli, il silenzio fra le prove lo abbassava e i passi diventavano troppo
  grandi).
- **Rumore tenuto (`hold`)**: lo stesso ξ resta per tutti i 10 cicli della decisione. Con un ξ
  nuovo a ogni ciclo, sulla somma l'esplorazione si riduce di √10, la risposta dipende quasi solo
  da W e, se la rete sbaglia sempre allo stesso modo, R − R̄ va a 0 e l'apprendimento si ferma.
  Era il primo motivo per cui il primo tentativo non imparava nulla.
- **Nessun termine costante**: un termine costante imparato con passi grandi quanto quelli di W
  va alla deriva più in fretta di W e decide da solo (secondo motivo del primo tentativo fallito).
  Con l'ingresso centrato non serve.
- **R̄ per stimolo**: la media del premio è tenuta separata per A e B, così una risposta giusta
  su A non fa da riferimento per B (il premio atteso dipende dallo stimolo).

Il codice e i test sono in `autcell/output_layer.py` e `tests/test_output_layer.py` (formula
esatta di un passo, `hold`, nessun cambiamento senza premio, un'associazione appresa su dati
sintetici e il controllo con η 0 che resta al caso).

## Impostazione

- **Rete**: baseline 6 (`configs/baseline6.toml`), 16³, semi 0–3, Hebb acceso, tre fattori nel
  cubo spenti. 1.000 cicli di riscaldamento.
- **Compito**: lo stesso della prova 40. Due stimoli A e B, ciascuno su un 10% diverso dei
  neuroni (corrente C_IN 0,3 × guadagno), risposta giusta A → X e B → Y, premio +1 se giusta e −1
  se sbagliata. Una prova: 20 cicli di stimolo, eventualmente RIT cicli di silenzio, decisione
  sugli ultimi 10 cicli (con l'esplorazione accesa), premio, 20 cicli di silenzio. 1.000 prove,
  stimolo a caso.
- **Sonde**: ogni 50 prove, 4 prove (2 per stimolo) senza esplorazione né premio; si misurano
  l'accuratezza e il margine (a_giusta − a_sbagliata, medio per ciclo). Il rumore di esplorazione
  sul margine ha deviazione standard σ·√2 ≈ 0,71.
- **Condizioni** (η 0,05, σ 0,5, τ_e 10 se non detto altro):

| condizione | che cosa cambia | domanda |
|---|---|---|
| controllo (η 0) | W resta 0 | il compito si risolve per caso? |
| uscita plastica η 0,05 | — | impara? quanto in fretta? |
| uscita plastica η 0,2 | η × 4 | è più veloce, è stabile? |
| cubo senza Hebb | `plasticity.hebb` spenta | Hebb nel cubo aiuta o disturba? |
| inversione alla prova 500 | da lì A → Y e B → X | sa disimparare? |
| premio ritardato di 20 cicli | premio 20 cicli dopo la decisione, τ_e 30 | la traccia ponte regge un ritardo? |
| decisione 30 cicli dopo lo stimolo | RIT 30 | serve la memoria del cubo |
| decisione 100 cicli dopo lo stimolo | RIT 100 | memoria più lunga |

## Risultati

![sintesi](uscita_sintesi.png)

Tabella completa e controllo delle tracce in [`risultati.txt`](risultati.txt).

| condizione | accuratezza: prove 1–50 → ultime 50 | sonda finale | margine finale | prove al 90% (semi 0–3) | \|W\| |
|---|---|---|---|---|---|
| controllo (η 0) | 0,44 → 0,46 | 0,50 | 0 | — | 0 |
| **uscita plastica η 0,05** | 0,65 → **1,00** | **1,00** | +4,7 | 79 / 58 / 99 / 63 | 4,1 |
| uscita plastica η 0,2 | 0,63 → 1,00 | 1,00 | +8,7 | 66 / 97 / 126 / 56 | 10,0 |
| cubo senza Hebb | 0,60 → 1,00 | 1,00 | +5,0 | 93 / 82 / 125 / 78 | 4,9 |
| inversione alla prova 500 | 0,65 → 0,75 | 0,75 | +2,2 | (prima dell'inversione come η 0,05) | 5,6 |
| premio ritardato di 20 cicli | 0,71 → 1,00 | 1,00 | +4,1 | 77 / 82 / 70 / 77 | 3,5 |
| decisione 30 cicli dopo | 0,47 → 1,00 | 1,00 | +3,8 | 211 / 266 / 230 / 227 | 15,5 |
| decisione 100 cicli dopo | 0,47 → 0,98 | 1,00 | +2,5 | 530 / 608 / 520 / 507 | 66,9 |

"Prove al 90%": la prima prova in cui le ultime 50 hanno almeno il 90% di risposte giuste.

**1. Il cubo impara da un premio.** Con lo strato d'uscita plastico la baseline 6 impara
l'associazione su tutti e quattro i semi in 60–100 prove, e le sonde senza esplorazione sono al
100% dalla prova 200 in poi. Il controllo con η 0 resta al caso (0,46). È il primo apprendimento
per rinforzo riuscito in AutCell, contro lo zero della prova 40.

**2. η più grande non serve.** Con η 0,2 l'apprendimento non è più veloce (56–126 prove) e W
diventa 2–3 volte più grande. η 0,05 basta.

**3. Hebb nel cubo non serve all'uscita.** Senza Hebb l'apprendimento è appena più lento (78–125
prove) ma arriva allo stesso punto. Il lavoro lo fa l'uscita; il cubo fornisce la
rappresentazione, con o senza Hebb.

**4. Il premio ritardato di 20 cicli non costa nulla** (70–82 prove, margine 4,1): con τ_e 30
la traccia di eleggibilità fa da ponte fra la decisione e il premio, come previsto.

**5. Il cubo tiene lo stimolo per 100 cicli in forma leggibile.** Con la decisione 30 cicli dopo
la fine dello stimolo l'uscita impara in ~230 prove, con 100 cicli in ~540; alla fine le sonde
sono al 100%. Serve un W molto più grande (|W| 15,5 e 66,9 contro 4,1), perché la traccia dello
stimolo nell'attività è debole, ma c'è ed è separabile linearmente. È coerente con la memoria
lunga della batteria (memoria di lavoro 0,92 sulla baseline 6): la soglia e i pesi di Hebb
conservano lo stimolo per centinaia di cicli.

**6. L'inversione riesce su 3 semi su 4, e il quarto mostra un limite della regola.** Dopo la
prova 500 la risposta giusta si scambia. I semi 0 e 3 si riprendono in meno di 50 prove, il seme 2
in ~100, il seme 1 **resta a 0 per 500 prove**. Il motivo è nei margini (sonde, prima
dell'inversione circa +2,9 nel seme 1): l'esplorazione sposta il margine di ±0,7, quindi con un
margine di 2–3 la rete sbaglia **sempre**. Allora R è −1 qualunque sia ξ, R̄ scende a −1 in una
ventina di prove, M = R − R̄ va a 0 e la regola tace: senza variabilità nel premio la perturbazione
dei nodi non ha un gradiente da seguire. Nelle prime prove dopo l'inversione M ≈ −2 e i passi sono
casuali rispetto al compito (il premio non dipende da ξ): nei semi 0, 2 e 3 hanno spostato W
abbastanza da far tornare qualche risposta giusta, e da lì la regola ha imparato; nel seme 1
hanno spinto il margine dalla parte sbagliata (−6,3) e lì è rimasto. Quindi la ripresa
dall'inversione oggi è in parte fortuna.

**7. I pesi crescono a scatti.** Dopo l'apprendimento M ≈ 0 (sempre giusto, R̄ ≈ 1) e W è fermo;
ma un errore raro capita solo quando ξ è grande e contrario, e allora M ≈ −2 e il passo è
grande e nella direzione giusta. |W| raddoppia in un blocco (per esempio da 1,7 a 3,6 nel seme
0). Non fa danni qui, ma fa crescere il margine e quindi peggiora il punto 6: più la rete è
sicura, meno può cambiare idea.

**8. Tracce.** L'attività media del cubo è ~0,28 con deviazione standard 2·10⁻³ in tutte le
condizioni. La riga spettrale più forte è al periodo della prova (40 cicli; 60, 70 e 140 con il
ritardo o la decisione posticipata): è il ritmo imposto dal compito, non un'oscillazione propria.
Nessun neurone morto, attività uguale con e senza apprendimento (l'uscita non agisce sul cubo).

## Conclusione

- **M6b funziona**: uno strato d'uscita a tre fattori fuori dal cubo fa imparare alla baseline 6
  un'associazione dal solo premio, anche con il premio ritardato e con la decisione 100 cicli dopo
  lo stimolo. È la prima capacità di apprendimento per rinforzo del modello.
- Il limite trovato è la **rigidità dopo l'apprendimento**: quando la rete sbaglia sempre, il
  premio meno la sua media va a 0 e la regola si ferma (inversione fallita su 1 seme su 4). Due
  correzioni note da provare: un'esplorazione che cresce quando il premio medio scende
  ("frustrazione": σ più grande se R̄ < 0), oppure un limite al margine (decadimento lento di W o
  normalizzazione di |W|), così che l'esplorazione resti confrontabile con il margine.
- Prossimi compiti per questo strato: più di due stimoli, sequenze (la risposta dipende
  dall'ordine) e il premio raro della proposta Miconi.

## Rigenerare

```
# Pi 4, ~1 ora e mezza
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python uscita.py uscita16 3
PYTHONPATH=../../.. python grafici.py > risultati.txt
```

`USCITA_PROVE=N` fa una prova rapida con N prove.
