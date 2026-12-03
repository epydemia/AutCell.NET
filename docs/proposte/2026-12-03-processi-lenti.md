# Proposta: processi lenti nel modello (3 dicembre 2026)

Nata dopo il primo blocco di esperimenti (la
[baseline](../esperimenti/README.md#la-baseline-3-dicembre-2026)), che non trovava
nessuna rete con lo spettro di un EEG. La proposta conteneva quattro modifiche:

| | modifica | stato |
|---|---|---|
| 1 | membrana con memoria | **nel modello** dal 3 dicembre: [`model.md`](../model.md) §3.2, [`membrana.md`](../membrana.md) |
| 2 | adattamento lento | **proposta** (sotto) |
| 3 | eterogeneità tra neuroni | **proposta** (sotto) |
| 4 | segnale "a elettrodo" e reti più grandi | **provata**, senza effetto ([scala 32³–48³](../esperimenti/2026-12-03-scala-32-48/README.md)) |

## Dove siamo

La membrana ha risolto il problema principale: con `α_m ≈ 0,3` e un guadagno più alto
le reti hanno un fondo 1/f (β 1,3–1,8), caos debole e stati up/down. La ricetta però è
**fragile** ([giro 4](../esperimenti/2026-12-03-evolutivo-membrana/README.md),
[fitness v4](../esperimenti/2026-12-03-fitness-v4/README.md)):

- la zona buona dei parametri è stretta: piccoli spostamenti di refrattario, α,
  inibizione o pendenza portano a caos forte o a una rete congelata;
- con gli stessi parametri e semi casuali diversi solo 5 run su 20 hanno un vero
  spettro da EEG, λ varia da 0,003 a 0,50 e circa 1 rete su 4 si spegne lentamente;
- una sola costante di tempo dà in teoria uno spettro "lorentziano" (piatto sotto il
  taglio, pendenza 2 sopra). L'1/f che vediamo nasce dalla dinamica collettiva degli
  stati up/down, che dipende molto dallo stato iniziale.

Le modifiche 2 e 3 aggiungono **altre scale di tempo** e **regolazione lenta**: sono
le due cose che mancano per rendere l'1/f robusto invece che fortunato.

## 2. Adattamento lento

```
θ_eff(i, t)  = θ(i, t) + a · θ_slow(i, t)
θ_slow(i, t) = (1 − 1/τ_a) · θ_slow(i, t−1) + (1/τ_a) · y(i, t)
```

con `neuron.adapt_tau` = `τ_a` (centinaia di cicli) e `neuron.adapt_gain` = `a`. Il
default `a = 0` la disattiva, così il modello resta identico.

**Perché**:
- nel cervello i neuroni piramidali hanno correnti di adattamento (es. le correnti di
  potassio dipendenti dal calcio) con costanti di centinaia di millisecondi: un
  neurone che scarica a lungo diventa via via meno eccitabile;
- negli esperimenti circa 1 rete su 4 si spegne lentamente, in ~3.000 cicli, e altre
  esplodono in caos forte. Un'inibizione lenta e proporzionale all'attività recente è
  un termostato sulla scala dei secondi che contrasta entrambe le derive;
- negli stati up/down della corteccia la fine di una fase "up" è attribuita proprio
  all'adattamento: renderebbe le pause meno dipendenti dal caso.

## 3. Eterogeneità tra neuroni

`refractory`, `gain` e `membrane_alpha` estratti per neurone da una distribuzione
(es. log-normale con dispersione configurabile, `neuron.<param>_spread`, default 0 =
tutti uguali) invece che uguali per tutti.

**Perché**:
- la somma di processi con costanti di tempo distribuite su più scale è un meccanismo
  noto per generare 1/f su molte decadi; con una sola `τ_m` non lo si può ottenere;
- nel cervello nessuna popolazione di neuroni è omogenea;
- una rete eterogenea non ha un unico "punto critico" ma una distribuzione di soglie
  di instabilità: ci si aspetta una zona buona dei parametri più larga e meno
  sensibile al seme.

## Come valutare

- Algoritmo genetico con la fitness più recente (oggi la v4,
  `../esperimenti/2026-12-03-fitness-v4/eegscore4.py`; a 32³ serve prima la v5, che non
  premi rampe e transitori: vedi il [giro 5](../esperimenti/2026-12-03-ga-robusta/README.md)),
  i nuovi parametri come geni e
  **ogni individuo valutato su 3–4 semi casuali** (fitness = media o minimo). La
  robustezza al seme è proprio quello che queste modifiche devono migliorare.
- Run più lunghi (8.000–10.000 cicli dopo il transitorio): β_basso è rumoroso con
  3.500 cicli utili. Con il backend Numba sono economici.
- **Controllo visivo della traccia e dello spettro del vincitore** prima di
  considerarlo valido: ogni fitness finora è stata aggirata almeno una volta.
- Confronto con la ricetta attuale senza le modifiche (stessi semi), per misurare
  quanto si allarga la zona buona.
