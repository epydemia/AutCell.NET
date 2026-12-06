# Baseline 3 (6 dicembre 2026): lo stato dopo gli esperimenti 20–22, prima di bRain

Versione: `f5e0760` (branch `claude/baseline-3`, l'esperimento 22 senza nessuna modifica al
motore); tag `baseline-2026-12-06`. Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi, 70 run: 14 a 32³ in 77 minuti, 56 a 16³ in circa 1 ora e mezza.
Versione e hardware sono in ogni riga di `baseline3/lunghi.jsonl`.

## Perché

Fissare lo stato del modello prima dei ritardi di conduzione di bRain (esperimento 23 in
poi), come la baseline 2 lo aveva fissato prima dei compiti lunghi. Rispetto alla baseline 2
ci sono la batteria completa dei compiti (prova 20), i parametri della soglia η e λ (prova
22) e due ricette nuove.

## Cosa si è misurato

La batteria completa della prova 20 (stessa funzione `lunghi.evaluate`, run lunghi): compiti
brevi (MC, QC, XC, NARMA-10), accumulo, memoria di lavoro, ritmo nel silenzio a P 20/60/200,
contesto. Nuovi in questa baseline (`baseline3.py`):
- 16³, 4 semi: le due ricette della prova 22, "prestazioni η 0,5" e "GA8 λ 1-20";
- 32³, 2 semi: la rete α 0,1–1.

Le altre righe vengono dalle prove 20 e 21, misurate allo stesso modo. Controllo di
riproducibilità: la MC di "prestazioni η 0,5" coincide al millesimo, seme per seme, con quella
della prova 22.

## La tabella

![baseline 3](baseline3.png)

| rete | lato | S brevi | MC | accumulo W 400 | memoria 200–400 / 400–700 | ritmo P 20 / 60 / 200 | contesto | L lunghi | (S+L)/2 | EEG |
|---|---|---|---|---|---|---|---|---|---|---|
| prestazioni (α 1) | 16³ | **0,88** | **29,1** | 0,83 | 0,86 / 0,59 | 0,40 / 0,18 / 0,05 | 0,75 | 0,55 | 0,711 | 0 |
| prestazioni α 0,91 | 16³ | 0,86 | 27,9 | 0,86 | 0,99 / 0,86 | 0,48 / 0,19 / 0,05 | 0,75 | 0,65 | 0,757 | 0 |
| prestazioni η 0,5 | 16³ | **0,88** | 28,9 | 0,85 | 0,95 / 0,72 | 0,45 / 0,26 / 0,16 | 0,76 | 0,63 | 0,756 | 0 |
| GA8 migliore | 16³ | 0,65 | 20,5 | 0,88 | 0,95 / 0,74 | 0,87 / 0,85 / 0,30 | 0,72 | 0,84 | 0,748 | 0,09 |
| GA8 λ 1-20 | 16³ | 0,57 | 17,4 | 0,83 | 0,99 / 0,92 | 0,80 / 0,37 / 0,07 | 0,71 | 0,71 | 0,643 | 0,14 |
| α 0,1–1 | 16³ | 0,63 | 18,0 | 0,89 | 1,00 / 0,92 | 0,84 / 0,86 / 0,40 | 0,75 | 0,90 | 0,766 | 0,05 |
| **α 0,1–1** | **32³** | 0,68 | 21,6 | 0,91 | 1,00 / 0,90 | **0,99 / 0,99** / 0,38 | 0,72 | **0,94** | **0,810** | 0,07 |

S = prestazione composta dei compiti brevi; L = media di accumulo, memoria di lavoro
(riscalata, caso → 0) e ritmo a P 60; EEG medio sui compiti senza ritmo imposto. Il
controllo del caso della memoria di lavoro è 0,24–0,27 in tutte le reti (atteso 0,25).

![tracce](baseline3_tracce.png)

Le tracce (attività media dei neuroni senza ingresso, seme 0) non mostrano rampe né derive
(media identica nelle due metà). A 32³ si vedono le risposte ai simboli e ai battiti, e nel
silenzio del ritmo nessun battito "fantasma" nella media: il ritmo è tenuto dentro la rete,
neurone per neurone.

## Cosa dice

1. **La rete di riferimento è α 0,1–1, e migliora con la dimensione.** A 32³ è la migliore
   mai misurata sulla batteria completa (0,810): memoria di lavoro ~1 a 700 cicli, ritmo nel
   silenzio quasi perfetto a P 20 e 60 (0,99), e anche la memoria breve sale (MC 18 → 22).
2. **Per i compiti brevi** restano le ricette delle prestazioni: α 1 (MC 29) oppure, quasi
   alla pari e con più memoria lunga, α 0,91 o η 0,5 (0,757 e 0,756).
3. **La soglia che dimentica (λ 1/20) non conviene**: memoria di lavoro alta (0,92) ma
   perde il ritmo (P 60 da 0,85 a 0,37) e la memoria breve. La memoria nei pesi di Hebb
   tiene un simbolo, non un tempo.
4. **Il conflitto breve/lungo resta**: nessuna rete ha insieme S e L sopra 0,8.
5. **L'EEG non c'è** (≤ 0,14) in nessuna rete senza talamo.

## Configurazioni di riferimento

Scritte e verificate da `crea_config.py`: caricate, danno esattamente i parametri dei run.
- [`configs/baseline3-alfa-eterogeneo.toml`](../../../configs/baseline3-alfa-eterogeneo.toml):
  α 0,1–1 (g 8, inibizione 0,65), la rete di riferimento;
- [`configs/baseline3-prestazioni-a091.toml`](../../../configs/baseline3-prestazioni-a091.toml):
  prestazioni con α 0,91, la ricetta per i compiti brevi con memoria lunga.

Entrambe a 16³; per 32³ basta `grid.shape = [32, 32, 32]`.

## Riproduzione

```
python baseline3.py baseline3 3         # ~3 ore sul Pi 4 (riprende da sola)
python crea_config.py                   # configurazioni in configs/
python grafici.py > risultati.txt
```
