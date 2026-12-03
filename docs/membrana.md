# Membrana con memoria: perché e quali paralleli con il cervello

Modifica introdotta dopo la [baseline del 3 dicembre 2026](esperimenti/README.md#la-baseline-3-dicembre-2026),
proposta in [`proposte/2026-12-03-processi-lenti.md`](proposte/2026-12-03-processi-lenti.md).
Formula e parametro in [`model.md`](model.md) §3.2.

```
net(i, t) = g · Σ_a w[a, i] · u[a, i]                 (ingresso sinaptico)
V(i, t)   = (1 − α_m) · V(i, t−1) + α_m · net(i, t)   (potenziale di membrana)
y(i, t)   = σ((V(i, t) − θ(i)) / s)                   (frequenza di scarica)
```

`neuron.membrane_alpha` = `α_m` in (0, 1]. Con 1 (default) il modello è identico alla
baseline, bit per bit.

## Il problema che risolve

Gli esperimenti della baseline hanno trovato reti vive e debolmente caotiche, con un
ritmo collettivo e ampiezza variabile, ma **nessuna** con lo spettro di un EEG reale. In
un EEG la potenza cresce verso le frequenze lente (fondo 1/f^β con β tra 1 e 2); nelle
nostre reti succede il contrario (β tra −1 e −2). Inoltre, appena si allenta il
termostato della soglia, le reti alternano alto/basso a ogni ciclo.

La causa individuata: **nel modello non esiste nessun processo lento**. Il neurone
risponde istantaneamente all'ingresso del ciclo, i ritardi sono di un ciclo, la soglia
si adatta in 2–5 cicli. Un sistema senza memoria lunga non può produrre fluttuazioni
lente.

## Il neurone biologico

### La membrana è un condensatore che perde

La membrana di un neurone è un doppio strato lipidico sottile e isolante che separa due
soluzioni conduttive: elettricamente è un **condensatore** (capacità `C`). I canali
ionici sempre aperti la rendono anche una **resistenza** (`R`) che lascia "perdere"
carica. Il circuito equivalente è un RC, e il potenziale di membrana segue:

```
τ_m · dV/dt = −(V − V_riposo) + R · I_sinaptica(t),     τ_m = R · C
```

Nei neuroni piramidali della corteccia `τ_m` vale circa **10–30 ms**. Integrando con un
passo di tempo `Δt` (metodo di Eulero):

```
V(t + Δt) = (1 − Δt/τ_m) · V(t) + (Δt/τ_m) · R · I(t)
```

che è esattamente la nostra formula con **`α_m = Δt / τ_m`**. È il modello
"integrate-and-fire con perdita" (Lapicque 1907, poi Stein, Knight), usato in quasi
tutte le simulazioni di reti corticali.

### Che cosa fa la membrana

- **Somma temporale**: due ingressi ravvicinati nel tempo si sommano, perché il
  potenziale del primo non è ancora svanito quando arriva il secondo. Nella baseline
  ogni ciclo "dimentica" il precedente.
- **Filtro passa-basso**: le variazioni più rapide di `τ_m` vengono smorzate. La
  membrana non può seguire un ingresso che cambia segno a ogni ciclo: nel modello
  l'ampiezza di un'alternanza di periodo 2 viene ridotta di `α_m / (2 − α_m)` (0,11 con
  `α_m = 0,2`), che è proprio l'artefatto visto nei giri evolutivi.
- **Inerzia**: il neurone resta depolarizzato per un po' dopo uno stimolo, quindi ha una
  memoria di breve termine dello stato recente.

### Potenziale lento, scarica rapida

Nel modello a frequenza di scarica (Wilson–Cowan 1972, Amari 1977) la dinamica lenta è
sul **potenziale** `V`; la frequenza di scarica `y = f(V − θ)` segue il potenziale quasi
istantaneamente. Per questo il filtro è applicato a `V` e non a `y`:

- la sigmoide resta la "curva f–I" del neurone (frequenza in funzione della
  corrente);
- la soglia adattiva `θ` resta il meccanismo di refrattarietà e adattamento;
- l'apoptosi usa `V`, cioè "il neurone non riceve più corrente".

## Perché dovrebbe avvicinarci a un EEG

1. **L'EEG misura soprattutto potenziali di membrana, non spike.** Il segnale sullo
   scalpo è la somma delle correnti postsinaptiche nei dendriti di milioni di neuroni
   piramidali allineati. Queste correnti durano decine di millisecondi, sono "lente" per
   costruzione, e la loro forma determina la pendenza dello spettro.
2. **Il fondo 1/f del cervello è legato alle costanti di tempo.** Studi sul fondo
   aperiodico dell'EEG (ad es. Bédard, Kröger e Destexhe 2006; Gao, Peterson e Voytek
   2017; Donoghue et al. 2020, il metodo FOOOF) lo collegano al filtraggio delle
   correnti sinaptiche e di membrana e al bilancio eccitazione/inibizione. Senza costanti
   di tempo il fondo è piatto o cresce, come nelle nostre reti.
3. **Le reti di integratori con perdita rallentano vicino al bordo del caos.**
   L'accoppiamento ricorrente tra unità con memoria produce costanti di tempo collettive
   molto più lunghe di quella del singolo neurone. È la "lentezza critica" tipica dei
   sistemi vicini a una transizione.

## Corrispondenza delle scale di tempo

Nella baseline si è ipotizzato che un ciclo valga circa un ritardo sinaptico, 2–5 ms (con
questa scala il ritmo collettivo di ~10 cicli cade in banda beta/gamma). Con
`τ_m` = 10–30 ms:

| `τ_m` reale | ciclo = 2 ms | ciclo = 5 ms |
|---|---|---|
| 10 ms | `α_m` = 0,20 | `α_m` = 0,50 |
| 20 ms | `α_m` = 0,10 | `α_m` = 0,25 |
| 30 ms | `α_m` = 0,07 | `α_m` = 0,17 |

L'intervallo biologicamente plausibile è quindi **`α_m` ≈ 0,05–0,5**.

## Aspettative oneste e limiti

- Una sola costante di tempo dà uno spettro "lorentziano": piatto sotto la frequenza di
  taglio `α_m / 2π` e con pendenza 2 sopra. Non è un 1/f su molte decadi. Per un 1/f
  largo servono **più scale di tempo**: le reti ricorrenti ne creano alcune, ma
  probabilmente serviranno anche adattamento lento ed eterogeneità tra neuroni
  (proposte 2 e 3).
- Il filtro rallenta anche il ritmo collettivo e cambia il bordo del caos: i parametri
  della baseline andranno ritarati. Per questo `α_m` entra come gene nell'algoritmo
  genetico, invece di fissarlo a mano.
- Rimane un modello a frequenza di scarica: niente spike singoli, niente dendriti, niente
  canali ionici espliciti.

## Risultati (3 dicembre 2026)

Sintesi in [`esperimenti/README.md`](esperimenti/README.md), dettagli nel
[primo test](esperimenti/2026-12-03-membrana-test/README.md), nel
[giro evolutivo 4](esperimenti/2026-12-03-evolutivo-membrana/README.md) e nella
[fitness v4](esperimenti/2026-12-03-fitness-v4/README.md).

- Con i parametri della baseline la membrana spegne la dinamica: serve un guadagno 3–5
  volte più alto per compensare il filtro.
- Con **α ≈ 0,3** (`τ_m` ≈ 3 cicli, dentro l'intervallo biologico stimato sopra) e
  guadagno 18–36 le reti hanno un fondo 1/f con β 1,3–1,8 su quasi due decadi, caos
  debole (λ 0,06–0,17) e **stati up/down**: raffiche alternate a lunghe pause quiete. Lo
  spettro è più largo della Lorentziana attesa da una sola costante di tempo: le scale
  lente vengono dalla dinamica collettiva (le pause durano centinaia di cicli).
- La ricetta è **fragile**: con altri semi casuali solo 5 run su 20 hanno un vero
  spettro da EEG, λ varia da 0,003 a 0,50 e circa 1 rete su 4 si spegne lentamente.
  Adattamento lento ed eterogeneità (proposte 2–3) potrebbero allargare la zona buona.

## Altre modifiche nello stesso intervento

- `State.v`: nuovo campo con il potenziale di membrana, salvato nei checkpoint. I
  checkpoint precedenti si caricano con `V = 0`.
- `lyapunov_twin` (comando `autcell lyapunov`) ora rinormalizza tutte le variabili
  continue (attività, soglie, pesi, concentrazione della retrodiffusione e, con la
  membrana, il potenziale) e riallinea a ogni ciclo i contatori interi e i neuroni vivi
  della copia gemella. La versione precedente non era valida in modalità frequenza e con
  la retrodiffusione (stime intorno a +12 per ciclo invece di circa +3).
- Test: `tests/test_membrane.py` (risposta a gradino con costante `1/α_m`, attenuazione
  dell'alternanza, `α_m = 1` identico al default, determinismo, checkpoint, vecchi stati,
  Lyapunov con membrana e modalità frequenza).
