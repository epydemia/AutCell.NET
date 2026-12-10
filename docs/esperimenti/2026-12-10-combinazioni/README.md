# Esperimento 42, "combinazioni" (normalizzazione, NMDA, lontane per neurone), 10 dicembre 2026

Versione: `ecef7f5` (branch `claude/modello-m2`, PR #51). Il codice del modello è lo stesso della
prova 39 (`969e5d3`); fra le due versioni cambiano solo gli script delle prove. Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 60 run a 16³ in 2 ore e 17 minuti. Versione e hardware sono in ogni riga di
`combinazioni16/run.jsonl`.

## Perché

Nella prova 39 nessuna aggiunta batte la baseline 6 (0,766) da sola, ma tre cambiano qualcosa di
preciso, e le prime due tirano in direzioni opposte:
- la **normalizzazione** (model.md §4.5) porta la memoria lunga L a 0,62 (memoria di lavoro 0,99)
  e abbassa MC300 a 52;
- **NMDA** (§3.7) porta MC300 a 69,6 e abbassa la memoria di lavoro a 0,72;
- le **lontane per neurone con λ 2** (§1.1) aggiungono ~+0,007 su entrambi i semi.

Se gli effetti si sommassero, normalizzazione + NMDA darebbe insieme la memoria breve di NMDA e
quella lunga della normalizzazione. NMDA viene provata anche a metà forza (ρ 0,1), perché con ρ 0,2
la memoria di lavoro scende.

Non c'è nessun meccanismo nuovo: sono combinazioni di parametri già descritti in model.md, con gli
stessi valori della prova 39.

## Impostazione

- **Rete**: baseline 6 (`cb5bc76a56`), 16³, semi 0–1.
- **Combinazioni** (sei): normalizzazione + NMDA; normalizzazione + NMDA ρ 0,1; NMDA ρ 0,1 da
  sola; lontane λ 2 + normalizzazione; lontane λ 2 + NMDA; tutte e tre.
  NMDA: ρ 0,2 (o 0,1), α_s 0,05; normalizzazione con obiettivi automatici; lontane per neurone con
  probabilità ∝ e^(−d/2).
- **Compiti**: la batteria v2 più 15.000 cicli di riposo, come la prova 39. Riferimenti presi
  dalla prova 39 (stesso codice del modello, stessi semi).

## Risultati

![sintesi](combinazioni_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt).

| variante | (S v2 + L)/2 | semi | S v2 | L | MC300 | accumulo | mem. lavoro |
|---|---|---|---|---|---|---|---|
| **baseline 6** (39) | 0,766 | 0,761 / 0,771 | 0,94 | 0,59 | 61,1 | 0,83 | 0,92 |
| **lontane λ 2** (39) | **0,773** | 0,770 / 0,776 | 0,95 | 0,60 | 62,3 | 0,84 | 0,96 |
| normalizzazione (39) | 0,752 | | 0,88 | 0,62 | 52,5 | 0,88 | 0,99 |
| NMDA (39) | 0,709 | | 0,89 | 0,53 | 69,6 | 0,86 | 0,72 |
| normalizzazione + NMDA | 0,497 | 0,528 / 0,465 | 0,84 | **0,15** | 59,4 | 0,36 | **0,08** |
| normalizzazione + NMDA ρ 0,1 | 0,695 | 0,680 / 0,710 | 0,84 | 0,55 | 54,2 | 0,91 | 0,74 |
| NMDA ρ 0,1 | 0,744 | 0,733 / 0,754 | 0,92 | 0,57 | 64,9 | 0,84 | 0,85 |
| lontane λ 2 + normalizzazione | 0,756 | 0,751 / 0,760 | 0,89 | 0,62 | 54,1 | 0,88 | 0,97 |
| lontane λ 2 + NMDA | 0,713 | 0,706 / 0,720 | 0,89 | 0,54 | **70,3** | 0,83 | 0,79 |
| tutte e tre | 0,506 | 0,527 / 0,484 | 0,85 | 0,16 | 61,3 | 0,41 | 0,07 |

**1. Normalizzazione e NMDA non si sommano: insieme si annullano.** Ci si aspettava la memoria
breve di NMDA più la memoria lunga della normalizzazione. Si ottiene il contrario: la memoria di
lavoro crolla a 0,08 (0,99 e 0,72 da sole), l'accumulo a 0,36, il totale a 0,50. Con NMDA a metà
forza il danno è minore (0,695), ma il totale resta sotto a entrambe le aggiunte da sole. Il
meccanismo non è stato misurato. Un'ipotesi: la memoria di lavoro della baseline sta nei pesi di
Hebb e nella soglia (prova 22). La normalizzazione riporta la somma delle afferenze al valore
iniziale, e la corrente lenta di NMDA tiene a lungo più alto il segnale dei neuroni appena attivi.
Insieme, la normalizzazione potrebbe togliere ai pesi proprio i rinforzi che NMDA allunga. Da
verificare guardando i pesi, se la combinazione tornerà utile.

**2. NMDA a metà forza è un compromesso migliore di NMDA piena.** 0,744 contro 0,709: la memoria di
lavoro risale a 0,85 e MC300 resta sopra la baseline (64,9). Non batte comunque la baseline 6.

**3. Le lontane λ 2 non cambiano gli scambi.** Con la normalizzazione o con NMDA danno quasi
esattamente i valori di quelle aggiunte da sole (0,756 contro 0,752; 0,713 contro 0,709; MC300
70,3, il massimo della prova). Sono neutre e un po' positive, come nella prova 39.

**4. A riposo nessuna combinazione si muove** (Δ ~10⁻⁹, EEG 0). I "picchi" 0,2–0,75 delle tracce di
riposo sono tutti alla frequenza 1/15.000 con ampiezza 10⁻⁸–10⁻⁷: è la deriva verso il punto fisso
(prove 38–39). Nei compiti non c'è nessuna riga spettrale.

## Conclusione

Con i valori fissi della letteratura nessuna combinazione batte la baseline 6. La migliore resta
**lontane per neurone λ 2 da sola (0,773)**. Lo scambio fra memoria breve e memoria di lavoro
(pannello a destra) non si scioglie sommando aggiunte che tirano in direzioni opposte, e le due
più forti si danneggiano a vicenda. Le prove a mano finiscono qui: i geni nuovi (ρ e α_s di
NMDA, normalizzazione sì/no, λ delle lontane, k e U della STP della prova 41) vanno al GA, che può
trovare intensità intermedie che qui non sono state provate.

## Rigenerare

```
# Pi 4, ~2 ore e 20 minuti
PYTHONPATH=../../.. GA10_LATO=16 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python combinazioni.py combinazioni16 3
PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
```
