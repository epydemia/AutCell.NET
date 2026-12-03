# Ottimizzazione della velocità, 3 dicembre 2026

Versione: `853a548` (passo 1) e `5f1ac65` (passo 2), branch `claude/velocita`; Raspberry Pi 4 e Mac M1 (`eb5f715`). *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Risultati e spiegazioni in [`../../prestazioni.md`](../../prestazioni.md).

- `bench.py`: ms/ciclo per lato (`python bench.py numpy|numba 16 32 48`; `REPO=…` per
  misurare un'altra copia del repo, `BENCH=stats` per `weight_stats_every = 100`).
- `ref.py`: salva (`save`) e confronta (`check`) traiettorie di 6 configurazioni, per
  verificare che un'ottimizzazione del backend NumPy lasci i risultati identici bit per
  bit.
- `valida.py`: la rete migliore del giro 4 con i due backend e 3 semi (punteggio EEG,
  β, attività). Richiede gli script del giro 4 accanto (`robust.py`, `ga4.py`,
  `eegscore3.py`).
