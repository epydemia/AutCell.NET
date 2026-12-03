# Ottimizzazione della velocità, 3 dicembre 2026

Versione: `853a548` (passo 1) e `5f1ac65` (passo 2), branch `claude/velocita`; Raspberry Pi 4 e Mac M1 (`eb5f715`). *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 e Mac M1 (vedi "Macchine" in `CLAUDE.md`); thread e processi indicati nelle tabelle di `docs/prestazioni.md`.

Risultati e spiegazioni in [`../../prestazioni.md`](../../prestazioni.md).

## Perché

I prossimi esperimenti richiedono molti più run: ogni individuo del GA valutato su 3–4
semi, run 2–3 volte più lunghi per stimare le basse frequenze, reti più grandi. Sul
Pi 4 un giro evolutivo durava già 1–2 ore.

## Impostazione

- Configurazione: la ricetta con la membrana (guadagno 18, α 0,35, 1 livello, solo
  Hebb), lati da 16 a 64.
- Passo 1: ottimizzazioni del backend NumPy che lasciano i risultati identici bit per
  bit (verificato con `ref.py`).
- Passo 2: un backend Numba con un ciclo completo in un kernel compilato, validato
  statisticamente contro NumPy (`valida.py`).

## Risultati

- NumPy è limitato dalla banda di memoria (~70% del tempo in Hebb e in Δw). Il passo
  1 (presinaptici con alone, `run.weight_stats_every`) guadagna il 4–16%; riscrivere
  Hebb "in place" non dà nulla ed è stato scartato.
- Numba con 4 thread è 5–7 volte più veloce di NumPy. Non è identico bit per bit ma
  le statistiche coincidono (punteggio EEG 1,000/0,887/0,940 con Numba contro
  1,000/0,883/0,912 con NumPy su 3 semi).
- ms/ciclo con Numba e 4 thread, da 16³ a 64³: Pi 4 1,6 / 10 / 33 / 67; Mac M1 0,21 /
  1,11 / 3,6 / 8,4.
- Per il GA sull'M1: 8 processi × 1 thread, ~1.150 cicli/s a 32³.

## Limiti

- Numba supporta solo la legge di Hebb (Kandel e retrodiffusione solo in NumPy).
- I due backend non vanno mescolati nello stesso confronto.

## File

- `bench.py`: ms/ciclo per lato (`python bench.py numpy|numba 16 32 48`; `REPO=…` per
  misurare un'altra copia del repo, `BENCH=stats` per `weight_stats_every = 100`).
- `ref.py`: salva (`save`) e confronta (`check`) traiettorie di 6 configurazioni, per
  verificare che un'ottimizzazione del backend NumPy lasci i risultati identici bit per
  bit.
- `valida.py`: la rete migliore del giro 4 con i due backend e 3 semi (punteggio EEG,
  β, attività). Richiede gli script del giro 4 accanto (`robust.py`, `ga4.py`,
  `eegscore3.py`).
