# Esperimento 41, "STP compensata" (passo M3 sulla baseline 6), 9–10 dicembre 2026

Versione: `8591853` (branch `claude/modello-m2`, PR #51), il modello completo M1–M8
([model.md](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 60 run a 16³ in 1 ora e 40 minuti. Versione e hardware sono in ogni riga di
`stp16/run.jsonl`.

## Perché

Nella prova 39 la plasticità a breve termine (STP, model.md §4.4) con i valori della letteratura
distrugge la batteria: 0,185 con la depressione e 0,147 con la facilitazione, contro 0,766 della
baseline 6. La spiegazione proposta là è che il problema non sia la STP in sé ma la **scala**.
I valori della letteratura sono per neuroni che sparano pochi impulsi al secondo. Un neurone di
AutCell ha invece attività ~0,27 a ogni ciclo, quindi le sinapsi arrivano subito a regime e la
loro efficacia media u·x/U cambia:

| STP | U | τ_f | τ_d | efficacia a regime (y ≈ 0,27) | effetto |
|---|---|---|---|---|---|
| deprime | 0,5 | 20 | 50 | 0,136 | guadagno ÷ 7,35 |
| facilita | 0,1 | 150 | 20 | 1,511 | guadagno × 1,5 |

Questa prova verifica la spiegazione: se si riporta il guadagno effettivo a quello della
baseline 6, la STP torna utile? E l'attività spontanea senza rumore trovata con la facilitazione
(Δ 0,10 per ciclo a riposo) sopravvive senza diventare caos?

## Il meccanismo nuovo: la compensazione del guadagno, perché e come funziona

**Perché si compensa solo il guadagno ricorrente.** Nel modello a due popolazioni (`Mista`,
`popolazioni.py`) ogni neurone ha un suo guadagno, preso dai geni FAST/SLOW (`gain_map`). Anche la
corrente d'ingresso dei compiti è proporzionale a quel guadagno: l'ingresso esterno viene
moltiplicato per `_amp = gain_map / neuron.gain`, e l'ampiezza finale è C_IN · guadagno (C_IN 0,3).
Se si moltiplicasse il guadagno e basta, cambierebbe anche la forza dell'ingresso: la rete
riceverebbe stimoli 7 volte più forti con la depressione compensata, e non si saprebbe più se un
effetto viene dalla STP o dall'ingresso. La STP agisce solo sulle sinapsi fra neuroni, quindi va
corretto solo quel percorso.

**Come funziona.** `stp.py` sostituisce `Mista.__init__` con una versione che, dopo la
costruzione normale, fa due cose:

```
gain_map ← gain_map · k        guadagno ricorrente × k
_amp     ← _amp / k            ingresso esterno ÷ k: la corrente dei compiti resta uguale
```

Con k = 1/efficacia la rete, a regime, riceve dai vicini lo stesso segnale medio della baseline 6
e dall'esterno lo stesso ingresso. Il valore esatto di k dipende dall'attività, che cambia con k
stesso; per questo ci sono tre valori per tipo, uno al centro e due attorno:

| variante | STP | k | rispetto a 1/efficacia |
|---|---|---|---|
| facilita ×0,55 | facilita | 0,55 | sotto (guadagno effettivo ~0,83) |
| facilita ×0,66 | facilita | 0,66 | esatto |
| facilita ×0,80 | facilita | 0,80 | sopra (guadagno effettivo ~1,2) |
| deprime ×5 | deprime | 5 | sotto (~0,68) |
| deprime ×7,35 | deprime | 7,35 | esatto |
| deprime ×10 | deprime | 10 | sopra (~1,36) |

Il codice del modello non cambia: è una correzione locale nello script, come le varianti della
prova 39 (`varianti.py`).

## Impostazione

- **Rete**: baseline 6 (`cb5bc76a56`), 16³, semi 0–1.
- **Compiti**: la batteria v2 della prova 37 (memoria breve S v2: MC300, NARMA, ritmo v2;
  memoria lunga L: accumulo, memoria di lavoro) più il riposo della prova 38 (15.000 cicli senza
  ingresso dopo 5.000 di riscaldamento). Riferimenti presi dalla prova 39.

## Risultati

![sintesi](stp_sintesi.png)

Tabella completa e controllo delle tracce in [`risultati.txt`](risultati.txt).

| variante | (S v2 + L)/2 | semi | S v2 | L | MC300 | accumulo | mem. lavoro | riposo: Δ | EEG |
|---|---|---|---|---|---|---|---|---|---|
| **baseline 6** (prova 39) | **0,766** | 0,761 / 0,771 | 0,94 | **0,59** | 61,1 | **0,83** | **0,92** | 3·10⁻⁹ | 0 |
| facilita senza compensare (39) | 0,147 | | 0,29 | 0,00 | 21,0 | 0,00 | 0,00 | 0,10 | 0 |
| facilita ×0,55 | 0,659 | 0,655 / 0,664 | 0,93 | 0,39 | 55,5 | 0,73 | 0,42 | 2·10⁻⁹ | 0 |
| facilita ×0,66 | 0,617 | 0,609 / 0,626 | 0,94 | 0,29 | **74,5** | 0,66 | 0,20 | 3·10⁻⁹ | 0 |
| facilita ×0,80 | 0,298 | 0,324 / 0,273 | 0,57 | 0,02 | 59,9 | 0,06 | 0,01 | **0,036** | **0,19** |
| deprime senza compensare (39) | 0,185 | | 0,36 | 0,01 | 21,4 | 0,00 | 0,01 | 0 | 0 |
| deprime ×5 | 0,179 | 0,179 / 0,179 | 0,35 | 0,00 | 23,6 | 0,00 | 0,00 | 0 | 0 |
| deprime ×7,35 | 0,184 | 0,177 / 0,190 | 0,36 | 0,01 | 24,5 | 0,00 | 0,01 | 0 | 0 |
| deprime ×10 | 0,190 | 0,184 / 0,197 | 0,38 | 0,00 | 26,0 | 0,00 | 0,00 | 2·10⁻¹² | 0 |

**1. Per la facilitazione la spiegazione regge.** Compensata, passa da 0,147 a 0,62–0,66. La
memoria breve torna quella della baseline (S v2 0,93–0,94), e con k esatto **MC300 arriva a 74,5**,
il valore più alto visto finora (baseline 6 61,1, NMDA 69,6). È quello che ci si aspetta da un
magazzino sinaptico con τ_f 150: la sinapsi ricorda per qualche centinaio di cicli chi ha sparato
(Mongillo e colleghi 2008).

**2. Ma la memoria lunga scende.** L va da 0,59 a 0,39 (×0,55) e 0,29 (×0,66). Cala soprattutto
la memoria di lavoro (0,92 → 0,42 e 0,20). Più il guadagno effettivo è vicino a quello
della baseline, più MC300 sale e più la memoria di lavoro scende. Un'ipotesi da verificare: la
facilitazione rinforza qualunque attività recente, quindi anche quella dello stimolo successivo,
e cancella la traccia lasciata dal primo stimolo nella soglia e nei pesi di Hebb.

**3. A riposo la rete compensata si congela di nuovo** (×0,55 e ×0,66: Δ ~10⁻⁹, come la baseline).
L'attività spontanea della prova 39 veniva quindi dal guadagno effettivo più alto, non dalla STP in
sé.

**4. Con k 0,80 (guadagno effettivo ~1,2) compare un'oscillazione senza rumore.** A riposo
l'attività media oscilla con ampiezza ~0,2% e **righe spettrali nette**: periodo 6,3 cicli nel
seme 0 e 10,1 cicli nel seme 1, più armoniche e combinazioni (pannello a destra). Ci sono righe
e non una banda, quindi è un moto **quasi periodico** e non il caos della prova 39 (là: m 0,
nessuna riga). Il punteggio EEG è 0,19, il primo diverso da zero senza talamo né rumore.
La stessa oscillazione domina anche le tracce dei compiti, e la batteria crolla (0,30; L 0,02): la
rete segue il suo ritmo e ignora l'ingresso. Fra 0,66 e 0,80 c'è quindi una **biforcazione**:
sotto la rete si ferma, sopra oscilla da sola.

**5. La depressione resta dannosa anche compensata** (0,18–0,19 per ogni k). A riposo la rete si
ferma con attività 0,345 (baseline 0,28), MC300 è 24–26, la memoria lunga è zero. Correggere
l'efficacia media non basta, e il calcolo spiega perché. A regime x ≈ 1/(1 + u·y·τ_d), con
u·y·τ_d ≈ 0,5 · 0,27 · 50 ≈ 7. Il segnale trasmesso u·x·y/U cresce quindi molto meno che in
proporzione a y: per variazioni lente rispetto a τ_d, la risposta a un cambiamento è circa 1/(1+7)
di quella media. La sinapsi trasmette i **cambiamenti** di attività, non il loro livello (Abbott e
colleghi 1997). k compensa l'efficacia media ma non questa pendenza, quindi la memoria
lenta, che vive di livelli mantenuti per centinaia di cicli, non passa.

**6. Tracce.** Le tracce di riposo con "picco" 0,12–0,48 sono alla frequenza 1/15.000 con
ampiezza ~10⁻⁷: è la deriva verso il punto fisso, come nelle prove 38 e 39. Le uniche righe vere
sono quelle di facilita ×0,80 (punto 4). Nessun neurone morto.

## Conclusione

- La STP che **facilita**, riportata alla scala di AutCell, è un magazzino di memoria breve
  (MC300 74,5, record) che però costa memoria di lavoro: da sola non batte la baseline 6.
- Il passaggio fra rete ferma e oscillazione propria cade fra k 0,66 e 0,80. È la prima
  oscillazione senza rumore né talamo, ma per ora non convive con i compiti. Il guadagno fine
  (k) e il peso della STP (U, τ_f) sono geni da lasciare al GA: la domanda è se esista un punto
  vicino alla biforcazione con un ritmo proprio debole e la memoria intatta.
- La STP che **deprime** non va usata con questi tempi. Se si vuole riprovarla serve τ_d molto
  più corto (u·y·τ_d ~1), altrimenti trasmette solo i cambiamenti.

## Rigenerare

```
# Pi 4, ~1 ora e 40 minuti
PYTHONPATH=../../.. GA10_LATO=16 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python stp.py stp16 3
PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
```

`stp.py` usa le varianti della prova 39 (`../2026-12-10-varianti/varianti.py`) e ne cambia solo k.
