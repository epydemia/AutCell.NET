# Esperimento 51, "mappa di k con la normalizzazione", 11 dicembre 2026

Versione: `5c4ea9a` (branch `claude/mappa-k`), scritta in ogni riga di `mappa_k/run.jsonl`
insieme all'hardware. Backend **JAX**.

Hardware: Kaggle, 2 × Tesla T4, JAX 0.11.1, 2 processi (uno per GPU), `BatchSimulation` B 1
chunk 64. 320 run in 25 minuti. Notebook: [`kaggle_mappa_k.ipynb`](kaggle_mappa_k.ipynb).

Un primo lancio è finito su CPU: JAX non vedeva le GPU (errore CUDA 303, quasi certamente
l'acceleratore non attivo) e la mappa è partita lo stesso, ~15 volte più lenta. È stato fermato;
da `5c4ea9a` il notebook si ferma alla cella 2 se JAX non vede le GPU.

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

![sintesi](mappa_k_sintesi.png)

Tabelle complete (per seme, memoria di lavoro per distanza, riposo, tracce) in
[`risultati.txt`](risultati.txt).

| rete | (S v2 + L)/2 | dev. std | seme peggiore | S v2 | L | MC300 | acc | mem. lavoro | attività |
|---|---|---|---|---|---|---|---|---|---|
| baseline 6 | 0,764 | 0,014 | 0,734 (s3) | 0,91 | 0,62 | **70,6** | 0,92 | 0,94 | 0,284 |
| k 1,03 senza norm. | 0,755 | 0,018 | 0,717 (s3) | 0,90 | 0,61 | 74,8 | 0,92 | 0,90 | 0,282 |
| norm., k 1,00 | 0,769 | 0,008 | 0,751 (s6) | 0,90 | 0,63 | 57,7 | 0,94 | 0,97 | 0,335 |
| norm., k 1,03 (vincitore del GA 49) | **0,774** | 0,009 | **0,753** (s6) | 0,91 | 0,64 | 60,1 | 0,94 | 0,97 | 0,333 |
| norm., k 1,06 | 0,773 | **0,007** | **0,757** (s6) | 0,91 | 0,63 | 63,0 | 0,94 | 0,96 | 0,331 |
| norm., k 1,09 | **0,774** | 0,011 | 0,747 (s6) | 0,91 | 0,63 | 66,0 | 0,94 | 0,96 | 0,328 |
| **norm., k 1,12** | 0,772 | 0,012 | 0,742 (s6) | 0,91 | 0,64 | 69,2 | **0,95** | 0,96 | 0,325 |
| norm., k 1,15 | 0,769 | 0,009 | 0,751 (s6) | 0,91 | 0,63 | 72,7 | **0,95** | 0,95 | 0,322 |

**1. Con la normalizzazione il punteggio è piatto da k 1,03 a 1,12 e la MC300 sale.** Fra 1,03 e
1,12 la media va da 0,772 a 0,774: le differenze sono sotto l'errore della media (~0,004 con 8
semi). La MC300 invece sale in modo regolare, ~3 ogni 0,03 di k (60 → 69), su tutti e otto i
semi. A k 1,15 il punteggio comincia a scendere (0,769; il seme 2 cade a 0,757). L'indizio del
GA è confermato: con k ≈ 1,12 si hanno insieme la robustezza della normalizzazione e la memoria
breve della baseline 6 (69,2 contro 70,6).

**2. Il merito è della normalizzazione, non di k.** k 1,03 senza normalizzazione è peggio della
baseline 6 (0,755 contro 0,764; seme peggiore 0,717): più memoria breve (74,8) ma meno memoria di
lavoro (0,90 contro 0,94). Con la normalizzazione la rete regge un k più alto perché l'attività
media resta fissata vicino a 0,33.

**3. Robustezza.** Su 8 semi tutte le reti normalizzate hanno dev. std 0,007–0,012 contro 0,014
della baseline 6 e 0,018 di k 1,03 da solo. Il seme 3, il seme cattivo della baseline 6 (0,734),
con la normalizzazione è normale (0,770–0,773). Il seme più debole delle reti normalizzate è il 6
(0,742–0,757), che è debole anche per la baseline 6 (0,755): è un seme difficile per tutti, non un
crollo.

**4. Compiti di capacità.** Con la normalizzazione l'accumulo migliora (0,94–0,95 contro 0,92) e
cresce un po' con k; la memoria di lavoro migliora (0,95–0,97 contro 0,94), soprattutto alle
distanze lunghe (400–700 cicli: 0,94–0,96 contro 0,91), e cala piano con k. Fra 1,03 e 1,12
l'accumulo guadagna quello che la memoria di lavoro perde.

**5. La normalizzazione spegne un'oscillazione propria.** Nella baseline 6 tre semi su otto
(3, 4, 7) hanno un ritmo spontaneo a ~17–18 cicli che prende il 35–46% della potenza della
traccia in tutti i compiti; con k 1,03 senza normalizzazione i semi sono quattro (2, 3, 4, 7, fino
al 68%). In media questi semi fanno peggio (0,759 contro 0,767 per la baseline 6; 0,746 contro
0,764 senza normalizzazione), e il seme peggiore di entrambe ne fa parte. Con la normalizzazione
la riga più forte non supera il 4% in nessun seme e per nessun k. È un'oscillazione da
sovraeccitazione, non un ritmo utile: la misura EEG resta 0 in tutti i 320 run.

**6. Tracce.** Attività media 0,28 (senza normalizzazione) e 0,32–0,34 (con, cala piano con k),
dev. std ~2·10⁻⁴; nessun neurone morto (vivi 1,000), congelati al massimo 3,8%; deriva fra le due
metà della traccia ≤ 0,22 dev. std. A riposo le reti normalizzate sono ferme (cv ≤ 4·10⁻⁶, m ≈ 1),
la baseline 6 quasi (cv 3·10⁻³, m 0,63).

## Conclusione

- **Proposta per la baseline 7: baseline 6 + normalizzazione dei pesi, k 1,12.** È l'unico punto
  del tratto piatto che non perde memoria breve rispetto alla baseline 6 (69,2 contro 70,6, dentro
  la variazione fra semi), e batte la baseline 6 in media (0,772 contro 0,764), nella dev. std
  (0,012 contro 0,014), nel seme peggiore (0,742 contro 0,734), nell'accumulo e nella memoria di
  lavoro. Alternativa più prudente: k 1,09 (0,774, MC300 66), più lontano dal punto in cui il
  punteggio comincia a scendere (1,15).
- **Decisione (11 dicembre): baseline 7 = baseline 6 + normalizzazione, k 1,12.** È
  [`configs/baseline7.toml`](../../../configs/baseline7.toml); [`controllo_baseline7.py`](controllo_baseline7.py)
  verifica che sia identica bit per bit alla rete di questa prova (esito in
  [`controllo_baseline7.txt`](controllo_baseline7.txt)).
- k da solo non serve: senza la normalizzazione peggiora. La normalizzazione è ciò che rende la
  rete robusta, e spegne l'oscillazione spontanea dei semi cattivi.
- La baseline 7 cambia l'attività media (0,33 invece di 0,28): le prove sullo strato d'uscita
  (45–50) vanno ricontrollate sulla rete nuova prima di contarle come valide anche lì.

## Rigenerare

```
# Kaggle, 2 × T4: kaggle_mappa_k.ipynb (Save & Run All)
OMP_NUM_THREADS=2 GA10_BACKEND=jax GA10_LATO=32 python mappa_k.py mappa_k
python mappa_k.py mappa_k --tabella
PYTHONPATH=../../.. python grafici.py > risultati.txt
```
