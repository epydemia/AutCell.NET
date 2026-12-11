# Esperimento 51, "mappa di k con la normalizzazione", 11 dicembre 2026 (pronto, da lanciare su Kaggle)

Versione: branch `claude/mappa-k`; il commit esatto è scritto in ogni riga di `mappa_k/run.jsonl`,
insieme all'hardware. Backend **JAX** su Kaggle (2 × T4), un processo per GPU, `BatchSimulation`
B 1 chunk 64. Notebook: [`kaggle_mappa_k.ipynb`](kaggle_mappa_k.ipynb).

## Perché

Il [GA della prova 49](../2026-12-11-ga-geni-nuovi/README.md) tiene una sola aggiunta: la
normalizzazione dei pesi con il guadagno ricorrente un po' più alto (k 1,03). Sui semi 2–5 fa
0,778 contro 0,766 della baseline 6. Il guadagno però è robustezza: la normalizzazione toglie il
seme cattivo (seme 3: 0,773 contro 0,734), mentre sugli altri tre semi le reti sono pari. In
cambio la MC300 scende da ~70 a ~61.

Nei dati del GA c'è un indizio: con la normalizzazione, alzando k la MC300 risale (k 1,03 → 60,
1,11 → 67, 1,13 → 70) mentre la fitness resta 0,768–0,770. Forse si possono avere la robustezza
e la memoria breve insieme. Per scegliere la baseline 7 servono più semi e una curva, non un punto.

Nessun meccanismo nuovo. La normalizzazione è M4 di [model.md](../../model.md) (prova 39). k
moltiplica solo il guadagno ricorrente, non la corrente d'ingresso dei compiti, come nel GA 49
(`ga11._init_k`).

## Impostazione

| rete | normalizzazione | k |
|---|---|---|
| baseline 6 (controllo) | no | 1,00 |
| k 1,03 senza norm. (controllo: separa l'effetto di k da quello della normalizzazione) | no | 1,03 |
| norm., k 1,00 … 1,15 | sì | 1,00, 1,03, 1,06, 1,09, 1,12, 1,15 |

- Semi 2–9, mai visti dal GA 49 (che ha scelto sui semi 0–1): 8 semi invece di 4, per stimare
  bene quanto spesso compare un seme cattivo.
- 32³; stessa batteria e stessa misura del GA 49: (S v2 + L)/2 per seme, più MC300, C2,
  accumulo, memoria di lavoro e riposo (solo misura).
- 8 reti × 8 semi × 5 compiti = 320 run, ~30–40 minuti su 2 T4.

**Cosa decide**: la baseline 7 è la rete con la media più alta *e* il seme peggiore più alto,
guardando anche la MC300. Se la normalizzazione con k ≈ 1,10 tiene la robustezza e la MC300 ~70,
sarà quella; se la MC300 risale solo perdendo la robustezza, si sceglie fra le due cose.

**Controllo prima del lancio** (Pi 4, 16³, compiti accorciati a 1.500 cicli, seme 2): baseline 6
e norm. k 1,12 girano fino in fondo (L è nan con i compiti accorciati, come nel GA 49).

## Risultati

Da fare: il notebook va lanciato su Kaggle.

## Rigenerare

```
# Kaggle, 2 × T4: kaggle_mappa_k.ipynb (Save & Run All)
OMP_NUM_THREADS=2 GA10_BACKEND=jax GA10_LATO=32 python mappa_k.py mappa_k
python mappa_k.py mappa_k --tabella
```
