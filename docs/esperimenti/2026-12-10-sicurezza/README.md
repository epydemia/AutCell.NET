# Esperimento 46, "decadimento legato alla sicurezza" (uscita plastica), 10 dicembre 2026

Versione: `4d469b9` (branch `claude/m6-sicurezza`), il modello completo M1–M8 con lo strato
d'uscita plastico ([model.md §4.8](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 20 run a 16³ in circa 2 ore. Versione e hardware sono in ogni riga di
`sic16/run.jsonl`.

## Perché

La [prova 45](../2026-12-10-rigidita/README.md) ha trovato un conflitto fra stabilità e
flessibilità. Il decadimento dei pesi λ 0,01 permette all'uscita di cambiare idea quando la regola
si inverte (12 inversioni riprese su 12), ma costa quando il segnale è debole: con la decisione 100
cicli dopo lo stimolo l'accuratezza scende da 0,98 a 0,71. Lì servono pesi grandi, costruiti in
~500 prove, e il decadimento li tira giù anche mentre la rete sta ancora imparando.

L'idea qui è far decadere i pesi **solo quando la regola non impara più nulla**, cioè quando il
premio è prevedibile. Mentre la rete impara, il decadimento è spento e non ostacola nulla.

## Il meccanismo nuovo: il decadimento con un cancello, perché e come funziona

`RewardOutput.reward(M, gate)` (in `autcell/output_layer.py`) ha un argomento nuovo: `gate`, fra 0
e 1, moltiplica il decadimento di quel premio, W ← (1 − λ · gate) · W. Il default è 1, quindi
tutto il resto resta com'era. In questa prova il cancello è:

```
gate = 1 se |R̄_s| ≥ 0,9, altrimenti 0        R̄_s premio medio dello stimolo presentato (τ 20)
```

**Perché |R̄|.** Con la perturbazione dei nodi la regola impara solo se il premio varia con
l'esplorazione, cioè se R̄ è lontano da ±1. |R̄| ≥ 0,9 vuol dire una di due cose:

- la rete ha quasi sempre ragione: c'è margine in più, e accorciarlo un po' non fa danni ma prepara
  a un eventuale cambio di regola;
- la rete sbaglia quasi sempre: è il blocco della prova 45 (M ≈ 0, la regola tace), e il
  decadimento è l'unica cosa che può sbloccarla.

In biologia corrisponde a un oblio che dipende dalla sorpresa: quando gli esiti sono prevedibili
non serve tenere tutto, quando sorprendono si impara (Pearce e Hall 1980 per l'attenzione che
dipende dalla sorpresa; Yu e Dayan 2005 per l'incertezza attesa e inattesa).

## Impostazione

Come la prova 45 (baseline 6, 16³; A → X, B → Y; η 0,05, σ 0,5, τ_e 10, τ_R 20; 1.000 prove).

| condizione | compito | semi |
|---|---|---|
| λ 0,01 se \|R̄\| ≥ 0,9 | due inversioni (prove 400 e 700) | 0–5 |
| λ 0,03 se \|R̄\| ≥ 0,9 | due inversioni | 0–5 |
| decisione 100 cicli, λ 0,01 se \|R̄\| ≥ 0,9 | decisione 100 cicli dopo lo stimolo | 0–3 |
| decisione 100 cicli, λ 0,03 se \|R̄\| ≥ 0,9 | decisione 100 cicli dopo lo stimolo | 0–3 |

Per confronto, dalle prove 44 e 45 (stessi semi, stesso codice): riferimento senza decadimento,
λ 0,01 fisso, λ 0,003 fisso.

## Risultati

![sintesi](sicurezza_sintesi.png)

Tabella completa e controllo delle tracce in [`risultati.txt`](risultati.txt).

**Inversioni** (6 semi, 12 inversioni):

| condizione | ripresa, 1ª inversione | ripresa, 2ª inversione | riprese | prove con decadimento |
|---|---|---|---|---|
| nessun decadimento (prova 45) | 50–94 | 57–94, mai (s4) | 11 / 12 | 0 |
| λ 0,01 fisso (prova 45) | 50–73, 282 | 50–70, 223 | 12 / 12 | 100% |
| λ 0,01 se \|R̄\| ≥ 0,9 | 51–70, **mai** (s0, s4) | 50–55, 205 | 10 / 12 | 60–75% |
| **λ 0,03 se \|R̄\| ≥ 0,9** | **50–75** | 50–75, 223 | **12 / 12** | 52–66% |

**Decisione 100 cicli dopo lo stimolo** (4 semi):

| condizione | miglior blocco di 50 (media) | ultime 50 | prove con decadimento |
|---|---|---|---|
| nessun decadimento (prova 44) | 0,98 | **0,98** | 0 |
| λ 0,003 fisso (45b) | 0,96 | 0,87 | 100% |
| λ 0,01 fisso (45b) | 0,80 | 0,71 | 100% |
| λ 0,01 se \|R̄\| ≥ 0,9 | 0,95 | 0,66 | 12–16% |
| λ 0,03 se \|R̄\| ≥ 0,9 | 0,92 | 0,62 | 7–13% |

**1. Sulle inversioni λ 0,03 con il cancello è il migliore visto finora.** Riprende 12
inversioni su 12, 11 in 50–75 prove; solo il seme 4, alla seconda, ne impiega 223. Con il cancello
il decadimento può essere più forte, perché agisce solo su metà circa delle prove e mai mentre la
rete impara. λ 0,01 con il cancello invece è peggio di λ 0,01 fisso (10 su 12): se la rete sbaglia
sempre, il cancello è aperto, ma un λ piccolo non basta ad accorciare un margine sbagliato grande
nelle 300 prove disponibili.

**2. Sulla memoria lunga il cancello non basta: l'apprendimento arriva in alto e poi crolla.**
Fino alla prova ~900 le curve sono identiche a quelle senza decadimento (il cancello resta chiuso
mentre la rete impara) e arrivano a 0,94–1,00. Poi R̄ supera 0,9, il cancello si apre, e in poche
decine di prove il decadimento distrugge pesi costruiti in 500: l'accuratezza scende a 0,46–0,70
(figura, pannelli a destra e in basso a sinistra). Il guaio non è *quando* decadere ma la **scala
dei tempi**: λ 0,01 dimezza W in 70 prove, mentre questo compito ne richiede 500 per costruirlo. Un
decadimento sicuro deve essere più lento dell'apprendimento del compito, e l'apprendimento ha
velocità diverse per compiti diversi.

**3. Tracce.** Attività media del cubo 0,28–0,30, deviazione standard ~2·10⁻³, riga più forte al
periodo della prova (40 cicli; 140 con la decisione posticipata). Nessun neurone morto. Lo strato
d'uscita non agisce sul cubo: le tracce sono identiche a quelle delle prove 44–45 con lo stesso seme.

## Conclusione

- Per i compiti che cambiano regola, il decadimento con il cancello sulla prevedibilità del premio
  (λ 0,03 se |R̄| ≥ 0,9) è la scelta migliore trovata: flessibile e veloce (12 su 12, quasi tutte in
  50–75 prove).
- Il conflitto con la memoria lunga resta: qualunque decadimento abbastanza rapido da sbloccare
  un'inversione distrugge in fretta i pesi grandi che servono a leggere una traccia debole.
- Una soluzione nota sono **due scale di tempo nei pesi**: W = W_lento + W_rapido (Hinton e Plaut
  1987, "fast weights"; Benna e Fusi 2016 per la memoria sinaptica a più scale). Il premio aggiorna
  entrambi, ma decade solo la parte rapida. Così il lento conserva quello che è stabile, e il rapido
  si adatta e dimentica. È la prossima prova proposta (47).

## Rigenerare

```
# Pi 4, ~2 ore
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python sicurezza.py sic16 3
PYTHONPATH=../../.. python grafici.py > risultati.txt
```
