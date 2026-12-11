# Esperimento 47, "pesi a due scale di tempo" (uscita plastica), 10–11 dicembre 2026

Versione: `42ca34b` (branch `claude/m6-due-scale`), il modello completo M1–M8 con lo strato d'uscita
plastico ([model.md §4.8](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 40 run a 16³ in circa 4 ore e 45 minuti. Versione e hardware sono in ogni riga di `due16/run.jsonl`.

## Perché

La [prova 46](../2026-12-10-sicurezza/README.md) ha lasciato un conflitto. Il decadimento dei pesi
con il cancello (λ 0,03 quando |R̄| ≥ 0,9) riprende 12 inversioni della regola su 12. Ma sul
compito con la decisione 100 cicli dopo lo stimolo distrugge in poche decine di prove i pesi grandi
costruiti in ~500 (accuratezza da 0,95 a 0,62). Ogni decadimento abbastanza rapido da sbloccare
un'inversione è anche abbastanza rapido da cancellare una memoria lenta da costruire.

## Il meccanismo nuovo: pesi a due scale di tempo, perché e come funziona

**Perché.** Nelle sinapsi biologiche convivono cambiamenti rapidi e labili (potenziamento a breve
termine, marcatura sinaptica precoce) e cambiamenti lenti e stabili (consolidamento, sintesi
proteica). Hinton e Plaut (1987, "fast weights") hanno mostrato che due copie dei pesi, una rapida
che decade e una lenta che no, permettono di adattarsi in fretta senza cancellare quello che è
stato imparato. Benna e Fusi (2016) hanno generalizzato l'idea a una catena di variabili con scale
di tempo crescenti, e hanno mostrato che la memoria dura molto di più. Qui serve proprio questo: la
parte rapida si adatta a un cambio di regola e poi dimentica, la parte lenta conserva quello che
resta valido a lungo.

**Come funziona** (`RewardOutput` in `autcell/output_layer.py`):

```
a = (W + W_lento) · x + ξ                     l'uscita legge la somma

al premio, con g = M · e / s:
  consolida   d = c · W;  W_lento += d;  W −= d        (sposta, la somma non cambia)
  decadimento W ← (1 − λ · gate) · W                  parte rapida
              W_lento ← (1 − λ · gate_lento) · W_lento  parte lenta (gate_lento 0: mai)
  apprendimento W += η · g;  W_lento += η_lento · g
```

I default sono `rate_lento` 0, `gate_lento` 0 e `consolida` 0. Con questi valori W_lento resta 0 e lo
strato è identico a prima: le prove 40–46 non cambiano.

**Le quattro varianti provate** (λ 0,03 sempre; R̄_s premio medio dello stimolo, τ 20):

| condizione | apprendimento | la rapida decade se | la lenta decade se | consolida se |
|---|---|---|---|---|
| due scale, η_lento 0,01 | η 0,05 + η_lento 0,01 | \|R̄\| ≥ 0,9 | mai | — |
| due scale, η_lento 0,02 | η 0,05 + η_lento 0,02 | \|R̄\| ≥ 0,9 | mai | — |
| un W, λ se R̄ ≤ −0,9 (controllo) | η 0,05 | R̄ ≤ −0,9 | — | — |
| consolida | η 0,05 | R̄ ≤ −0,9 | R̄ ≤ −0,9 | R̄ ≥ 0,9 (c 0,03) |

- Le prime due sono l'idea nella forma di Hinton e Plaut: entrambe le parti imparano, e decade solo
  la rapida. Rischio: dopo un'inversione anche la lenta porta il margine vecchio, e solo la rapida
  può decadere.
- Il controllo divide in due il cancello della prova 46: si decade solo quando la rete **sbaglia
  sempre** (è il blocco da sciogliere), mai quando ha quasi sempre ragione (è lì che la prova 46
  perdeva la memoria lunga). Se basta questo, le due scale non servono.
- "Consolida" unisce le due idee. Quando la rete ha quasi sempre ragione, quello che sa passa nella
  parte lenta e non si perde. Quando sbaglia sempre, dimenticano entrambe e la regola si sblocca.
  È lo schema dei modelli di consolidamento sinaptico (marcatura e cattura, Frey e Morris 1997;
  Clopath e colleghi 2008), ridotto all'osso.

## Impostazione

Come le prove 45–46 (baseline 6, 16³; A → X, B → Y; η 0,05, σ 0,5, τ_e 10, τ_R 20; 1.000 prove).
Ogni variante gira su due compiti: le due inversioni (prove 400 e 700, semi 0–5) e la decisione 100
cicli dopo lo stimolo (nessuna inversione, semi 0–3). Per confronto, dalle prove 44–46 (stessi
semi, stesso codice): nessun decadimento, e λ 0,03 se |R̄| ≥ 0,9.

## Risultati

![sintesi](due_scale_sintesi.png)

Tabella completa e controllo delle tracce in [`risultati.txt`](risultati.txt).

**Inversioni** (6 semi, 12 inversioni):

| condizione | ripresa, 1ª inversione | ripresa, 2ª inversione | riprese | prove con decadimento |
|---|---|---|---|---|
| nessun decadimento (prova 45) | 50–94 | 57–94, mai (s4) | 11 / 12 | 0 |
| λ 0,03 se \|R̄\| ≥ 0,9 (prova 46) | 50–75 | 50–75, 223 | 12 / 12 | 52–66% |
| due scale, η_lento 0,01 | 50–70 | 50–53, 243, **mai** (s4) | 11 / 12 | 65% |
| due scale, η_lento 0,02 | 50–113, **mai** (s0) | 50–53, **mai** (s4) | 10 / 12 | 68% |
| **un W, λ 0,03 se R̄ ≤ −0,9** | 50–94 | 57–94, 237 | **12 / 12** | **1%** |
| consolida | identica alla riga sopra | | 12 / 12 | 1% |

**Decisione 100 cicli dopo lo stimolo** (4 semi):

| condizione | miglior blocco di 100 (media) | ultime 50 | prove con decadimento |
|---|---|---|---|
| nessun decadimento (prova 44) | 0,98 | 0,98 | 0 |
| λ 0,03 se \|R̄\| ≥ 0,9 (prova 46) | 0,92 | 0,62 | 7–13% |
| due scale, η_lento 0,01 | 0,88 | 0,68 | 14% |
| due scale, η_lento 0,02 | 0,91 | 0,88 | 12% |
| **un W, λ 0,03 se R̄ ≤ −0,9** | **0,98** | **0,98** | **0%** |
| consolida | identica alla riga sopra | | 0% |

**1. Il vincitore è il più semplice: decadere solo quando la rete sbaglia sempre.** Con un solo W
e λ 0,03 solo se R̄_s ≤ −0,9 l'uscita riprende 12 inversioni su 12 e sulla memoria lunga tiene lo
0,98, come senza decadimento. Il cancello si apre in circa l'1% delle prove, cioè solo nei casi
bloccati, e mai sul compito della memoria lunga. È la prima regola che risolve entrambi i compiti.
Il prezzo rispetto alla prova 46 è la velocità: dopo un'inversione la rete parte da un margine
grande e non da uno piccolo, quindi riprende in 50–94 prove invece che in 50–75. Il seme 4, alla
seconda inversione, resta bloccato ~140 prove: il cancello lo sblocca alla prova ~237, mentre
senza decadimento non riprende mai.

**2. Le due scale di tempo, come le ho costruite, peggiorano.** Il rischio previsto si è avverato.
La parte lenta impara anche lei la regola vecchia e non decade. Dopo un'inversione la rapida
decade fino a zero, ma il margine sbagliato della lenta resta, la rete sbaglia sempre e la regola
si ferma (s4 con η_lento 0,01; s0 e s4 con η_lento 0,02, figura in alto). Sulla memoria lunga la
parte lenta salva solo una frazione dei pesi (|W_lento| 17–33 su 42–68): con η_lento 0,02 l'ultimo
blocco è 0,88, meglio della prova 46 (0,62) ma peggio di nessun decadimento.

**3. "Consolida" è identica al controllo, per costruzione (un errore di progetto).** Il
consolidamento sposta pesi dalla parte rapida alla lenta senza cambiarne la somma. Quando la rete
sbaglia sempre decadono entrambe con lo stesso λ, e impara solo la rapida. Così la somma W + W_lento
segue esattamente la stessa dinamica del W unico: le curve coincidono seme per seme. Lo dimostra la
figura (in basso a destra, |W_lento| tratteggiato contro la somma), ma andava visto prima di
lanciare. Perché le due parti contino davvero devono essere trattate in modo diverso: per esempio la
lenta che decade più piano, o che non decade affatto quando la rete sbaglia per poco.

**4. Tracce.** Attività media del cubo 0,28–0,30, deviazione standard ~2·10⁻³, riga più forte al
periodo della prova (40 cicli; 140 con la decisione posticipata). Nessun neurone morto. Lo strato
d'uscita non agisce sul cubo, quindi le tracce sono identiche seme per seme in tutte le condizioni.
Nota: i nomi dei file delle tracce sono tagliati a 40 caratteri, e quelli delle due condizioni "due
scale" sulla decisione 100 cicli coincidono. Il file salvato è uno solo, ma per quanto detto sopra
è lo stesso.

## Conclusione

- **Regola consigliata per l'uscita plastica: λ 0,03 solo quando R̄_s ≤ −0,9.** Il decadimento
  serve a sbloccare la rete quando sbaglia sempre, non a tenere piccolo il margine quando ha
  ragione. Così è flessibile (12 inversioni su 12) e non costa nulla sulla memoria lunga (0,98).
  Biologicamente somiglia a un oblio guidato da un errore persistente, come l'estinzione nel
  condizionamento, che parte quando l'esito atteso smette di arrivare (Bouton 2004).
- Le due scale di tempo nella forma di Hinton e Plaut non aiutano qui: la parte lenta porta il
  margine vecchio e blocca le inversioni. Per ora restano nel codice (default spenti), utili se in
  futuro servirà una memoria che sopravvive a un cambio di regola, per esempio tornare in fretta
  alla regola vecchia quando ricompare.
- Possibili passi: rendere più veloce la ripresa della regola consigliata (soglia −0,8, λ più
  grande), e provarla nel GA di Kaggle come gene insieme a λ.

## Rigenerare

```
# Pi 4, ~4 ore
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python due_scale.py due16 3
PYTHONPATH=../../.. python grafici.py > risultati.txt
```
