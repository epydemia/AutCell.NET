# Esperimento 48, "ripresa più rapida" (uscita plastica), 11 dicembre 2026

Versione: `93672b7` (branch `claude/m6-ripresa`), il modello completo M1–M8 con lo strato
d'uscita plastico ([model.md §4.8](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 60 run a 16³ in circa 6 ore. Versione e hardware sono in ogni riga di
`rip16/run.jsonl`.

## Perché

La [prova 47](../2026-12-10-due-scale/README.md) ha trovato la regola che serve sia alle inversioni
sia alla memoria lunga: un solo W che decade **solo quando la rete sbaglia sempre** (λ 0,03 se
R̄_s ≤ −0,9). Riprende 12 inversioni su 12 e tiene 0,98 con la decisione 100 cicli dopo lo stimolo.
Restavano due domande:

1. **Si può riprendere più in fretta?** Con la regola della prova 47 la ripresa costa 50–94 prove, e
   il seme 4 alla seconda inversione ne impiega 237. Due manopole: una soglia più alta (−0,8, il
   cancello si apre prima) e un decadimento più forte (λ 0,1, W si accorcia prima).
2. **Regge con cambi di regola frequenti?** Con due inversioni a 300 prove di distanza c'è tempo
   per tutto. Con quattro inversioni, una ogni 150 prove, la rete deve accorgersi dell'errore,
   sbloccarsi e reimparare in meno della metà del tempo.

Nessun meccanismo nuovo: è la regola della prova 47 (`RewardOutput.reward(M, gate)`, gate =
R̄_s ≤ soglia) con la soglia resa un parametro (`soglia_err` in `ripresa.py`).

## Impostazione

Come le prove 45–47 (baseline 6, 16³; A → X, B → Y; η 0,05, σ 0,5, τ_e 10, τ_R 20; 1.000 prove).
La ripresa è il numero di prove dopo l'inversione al termine del primo blocco di 50 con almeno il
90% di risposte giuste (50 è il minimo); "mai" se non succede prima dell'inversione seguente.

| condizione | compito | semi |
|---|---|---|
| λ 0,03 se R̄ ≤ −0,8 | due inversioni (prove 400 e 700); quattro inversioni (250, 400, 550, 700); decisione 100 cicli | 0–5; 0–5; 0–3 |
| λ 0,1 se R̄ ≤ −0,9 | gli stessi tre | gli stessi |
| λ 0,1 se R̄ ≤ −0,8 | gli stessi tre | gli stessi |
| λ 0,03 se R̄ ≤ −0,9 (prova 47) | quattro inversioni | 0–5 |
| nessun decadimento | quattro inversioni | 0–5 |

Per le due inversioni e la decisione 100 cicli il riferimento è la prova 47 (stessi semi, stesso
codice).

## Risultati

![sintesi](ripresa_sintesi.png)

Tabella completa, accuratezza per blocchi e controllo delle tracce in [`risultati.txt`](risultati.txt).

**Due inversioni** (6 semi, 12 inversioni):

| condizione | riprese | ripresa (prove) | seme 4, 2ª inversione | prove con il cancello aperto |
|---|---|---|---|---|
| λ 0,03 se R̄ ≤ −0,9 (prova 47) | 12 / 12 | 50–94 | 237 | 1% |
| λ 0,03 se R̄ ≤ −0,8 | 12 / 12 | 50–94 | 223 | 1,5% (solo il seme 4) |
| λ 0,1 se R̄ ≤ −0,9 | 12 / 12 | 50–94 | 205 | 0,4% (solo il seme 4) |
| **λ 0,1 se R̄ ≤ −0,8** | **12 / 12** | 50–94 | **166** | 0,5% (solo il seme 4) |

**Quattro inversioni, una ogni 150 prove** (6 semi, 24 inversioni):

| condizione | riprese | ripresa, mediana (media) | prove con il cancello aperto |
|---|---|---|---|
| nessun decadimento | 19 / 24 | 56 (73) | 0 |
| λ 0,03 se R̄ ≤ −0,9 (prova 47) | 19 / 24 | 57 (73) | 1,7–4,6% |
| λ 0,03 se R̄ ≤ −0,8 | 19 / 24 | 75 (86) | 2,1–11% |
| λ 0,1 se R̄ ≤ −0,9 | 19 / 24 | 63 (82) | 1,1–4,3% |
| **λ 0,1 se R̄ ≤ −0,8** | **20 / 24** | 66 (84) | 1,0–6,1% |

(Per "nessun decadimento" la colonna del file dice 100%: il cancello è "sempre" ma λ è 0, quindi
non decade nulla.)

**Decisione 100 cicli dopo lo stimolo** (4 semi): tutte e tre le condizioni nuove danno **0,98**
nelle ultime 50 prove, come la prova 47 e come senza decadimento. Il cancello non si apre mai
(0%): la rete non sbaglia mai abbastanza a lungo, e le curve sono identiche prova per prova.

**1. Il decadimento più rapido non costa nulla, ma aiuta solo nel caso bloccato.** Nelle due
inversioni le curve sono identiche alla prova 47 in 11 casi su 12: la rete si sblocca da sola
(M = R − R̄ è grande e negativo finché R̄ non si adegua) e il cancello resta chiuso. L'unico caso
in cui si apre è il seme 4 alla seconda inversione, la rete bloccata. Lì λ 0,1 con la soglia −0,8
riprende in 166 prove contro 237. Sulla memoria lunga il cancello non si apre mai, quindi nessun
costo.

**2. Con cambi di regola frequenti la regola del decadimento quasi non conta.** Con quattro
inversioni nessun decadimento e la regola della prova 47 danno lo stesso risultato (19 su 24),
λ 0,1 con la soglia −0,8 uno in più (20). Le cinque inversioni perse sono quasi sempre le stesse
in tutte le condizioni (seme 1 e 3 alla prima, seme 5 alla seconda, seme 2 e 4 alla terza):
dipendono dal seme e dal punto, non dalla regola. Con il decadimento le riprese riuscite sono
anzi un po' più lente (mediana 63–75 contro 56).

**3. Il collo di bottiglia è la latenza del rilevatore.** Il cancello guarda R̄_s, la media del
premio per stimolo con τ_R 20. Dopo un'inversione completa R̄_s parte da +1 e perde il 5% della
distanza da −1 a ogni presentazione dello stimolo: per arrivare a −0,8 servono circa 45
presentazioni, cioè ~90 prove; per −0,9 circa 58, ~115 prove. Con 300 prove fra un'inversione e
l'altra c'è tempo; con 150 ne restano 35–60 per decadere e reimparare, non abbastanza. Per questo
la soglia −0,8 aiuta un po' (si apre ~25 prove prima) e λ conta poco. Una media più rapida come
riferimento del premio peggiora (prova 45b): un rilevatore dell'errore più rapido, separato da R̄,
è la variante naturale se servirà.

**4. Nei casi lenti o persi la rete non è sempre bloccata sullo zero.** In alcuni semi (3 alla prima
inversione, 0 alla quarta) l'accuratezza oscilla attorno a 0,5 per oltre 100 prove: la rete non
sbaglia sempre, quindi il cancello resta chiuso, ma non trova la nuova regola. Per questi casi
nessuna regola basata su "sbaglia sempre" può aiutare.

**5. Tracce.** Attività media del cubo 0,28–0,30, deviazione standard ~2·10⁻³, riga più forte al
periodo della prova (40 cicli; 140 con la decisione posticipata). Nessun neurone morto. Lo strato
d'uscita non agisce sul cubo: le tracce sono identiche fra le condizioni con lo stesso seme.

## Conclusione

- La regola consigliata diventa **λ 0,1 se R̄_s ≤ −0,8**: stesso comportamento della prova 47 dove
  la rete si sblocca da sola, ripresa più rapida nel caso bloccato (166 contro 237), un'inversione
  in più con cambi frequenti (20 su 24), nessun costo sulla memoria lunga. Il guadagno è piccolo.
- Con cambi di regola ogni 150 prove il limite non è il decadimento ma il tempo che la media del
  premio impiega ad accorgersi del cambio (90–115 prove). Andare oltre richiede un rilevatore
  dell'errore più rapido, oppure meno memoria del margine (pesi più piccoli all'inizio).
- Lo strato d'uscita è ormai abbastanza robusto per l'uso nei compiti di capacità: impara in
  60–100 prove, riprende le inversioni e tiene la memoria lunga.

## Rigenerare

```
# Pi 4, ~6 ore
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python ripresa.py rip16 3
PYTHONPATH=../../.. python grafici.py > risultati.txt
```
