# Esperimento 19, "scala": le reti del GA sulle prestazioni a 32³ e 48³, 4–5 dicembre 2026

Versione: `d1bf391` (branch `claude/ga-prestazioni`), backend Numba, EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba;
Python 3.14.4, NumPy 2.5.5, Numba 0.68.1. 76 run in circa 5 ore (un run a 32³ dura
10 minuti, a 48³ 36 minuti). Versione e hardware sono in ogni riga di `scala/scala.jsonl`.

## Perché

La prova 18 ha trovato, a 16³, una zona stretta in cui le reti eseguono meglio i compiti
(g 3,9 inh 0,62 α 1, al bordo del caos) e ha mostrato che con il talamo sul 50% dei neuroni
quasi tutte le reti brave hanno anche un EEG alto. Dalla prova 10 sappiamo però che a 32³
le ricette trovate a 16³ possono cambiare regime. Domande: la ricetta regge su reti più
grandi? E l'EEG sotto talamo?

## Impostazione (`scala.py`)

- Reti: la rete di riferimento (g 4 inh 0,65 α 1) e le 4 migliori dell'ultima generazione
  della prova 18, saltando le quasi-copie:
  - GA 1: g 3,88 inh 0,619 α 1
  - GA 2: g 3,32 inh 0,598 α 1
  - GA 3: g 3,88 inh 0,621 α 0,905
  - GA 4: g 3,21 inh 0,632 α 1
- 32³: tutte e 5 le reti, senza talamo, con talamo sul 50% e con talamo su tutti i neuroni
  (k 0,05, τ 20); semi 0–3.
- 48³: riferimento e GA 1, senza talamo e con talamo sul 50%; semi 0–3.
- Run da 15.000 cicli (a 16³ erano 10.000): compiti sugli ultimi 7.000, EEG sugli ultimi
  5.000. Misure come nelle prove 17–18 (stessa funzione `evaluate`). La "copia del talamo"
  è l'r² dell'attività spiegata dal talamo ritardato di 0–30 cicli (come nella prova 17).
- Il confronto a 16³ viene dalle prove 17 (riferimento, 4 semi) e 18 (reti del GA, 3 semi),
  con run da 10.000 cicli.

## Risultati

![sintesi](scala_sintesi.png)

Tabelle complete in [`risultati.txt`](risultati.txt). Medie su 4 semi (3 per le reti del
GA a 16³):

| rete | ambiente | MC 16³ | MC 32³ | MC 48³ | EEG 16³ | EEG 32³ | EEG 48³ | copia del talamo 16³ → 48³ |
|---|---|---|---|---|---|---|---|---|
| riferimento | senza talamo | 26,2 | 32,7 | 35,2 | 0 | 0 | 0 | — |
| riferimento | talamo sul 50% | 24,1 | 30,2 | 32,7 | 0,82 | 1,00 | 1,00 | 0,77 → 0,93 → 0,97 |
| GA 1 | senza talamo | — | 34,8 | 35,8 | — | 0 | 0 | — |
| GA 1 | talamo sul 50% | 27,3 | 32,8 | 33,7 | 0,65 | 0,99 | 0,99 | 0,60 → 0,88 → 0,95 |
| GA 2 | talamo sul 50% | 25,9 | 30,6 | | 0,76 | 0,98 | | 0,62 → 0,89 |
| GA 3 | talamo sul 50% | 24,6 | 27,7 | | 0,90 | 0,97 | | 0,93 → 0,93 |
| GA 4 | talamo sul 50% | 22,1 | 25,6 | | 0,99 | 1,00 | | 0,94 → 0,97 |

1. **La memoria cresce con la rete**: da 24–27 a 16³ a 30–33 a 32³ e 33–36 a 48³. I
   compiti non lineari migliorano poco (QC e XC da ~9,5 a ~10,5, NARMA da 0,27 a 0,24). La
   prestazione composta satura (MC conta al massimo 25) e quasi non distingue più le
   reti: 0,82–0,89 per tutte.
2. **L'ordine tra le reti resta, il vantaggio del GA si riduce.** Con il talamo sul 50%,
   GA 1 supera il riferimento di 3,2 di MC a 16³, di 2,6 a 32³ e di 1,0 a 48³. GA 3 (α
   0,905) e GA 4 (guadagno 3,2) restano le peggiori. La ricetta "g ≈ 4, inh ≈ 0,62–0,65,
   α 1" regge; non serve rifarla per ogni dimensione.
3. **Il talamo costa sempre circa 2–2,5 di MC**, a ogni dimensione e per ogni rete (su
   tutti i neuroni costa circa 1 in più che sul 50%).
4. **Senza talamo l'EEG è sempre 0**: l'attività media è quasi piatta (CV 0,002–0,004 a
   32³ e 48³) con solo picchi stretti di risonanza intorno a 0,1 cicli⁻¹. Le fluttuazioni
   dei singoli neuroni si annullano nella media.
5. **Con il talamo l'EEG è quasi perfetto (0,95–1,00 su tutti i run), ma è il talamo
   copiato**: a 32³ e 48³ il talamo spiega l'88–98% dell'attività. Nelle tracce (sotto) i
   run a 32³ e a 48³ con lo stesso seme sono quasi identici tra loro, perché il talamo è lo
   stesso. A 16³ le reti migliori aggiungevano ancora qualcosa di loro (copia 0,6–0,8,
   EEG più basso); a 48³ quasi nulla. **Più la rete è grande, più l'EEG misura l'ingresso e non la rete.**
6. **Il caos**: tutte le reti restano vicine a λ 0 (medie tra −0,01 e +0,02), tranne GA 1 a 48³ con
   λ +0,08 su tutti i semi (il riferimento a 48³ ha +0,01). Le sue prestazioni non ne
   soffrono (MC 35,8, la più alta); le tracce sono pulite. È l'unico segnale che la zona
   ottima si sposti un poco con la dimensione.

![tracce](scala_tracce.png)

Le tracce non hanno rampe né derive (transitorio scartato: 10.000 cicli). Senza talamo lo
spettro è piatto con un picco di risonanza; con il talamo è lo spettro del rumore OU
(piatto fino a ~0,01, poi pendenza −2), con la risonanza della rete appena visibile.

## Conclusioni

1. La ricetta delle prestazioni trovata a 16³ **regge a 32³ e 48³**, e la memoria cresce
   con la rete (MC 35 a 48³). Il GA a 16³ non è stato inutile, ma il suo vantaggio sul
   riferimento si riduce al crescere della rete.
2. Il talamo esterno dà un EEG alto a ogni dimensione, ma a 32³ e oltre **l'attività media
   è quasi solo la copia del talamo**. Con un ingresso comune e una rete grande, l'EEG v4
   non dice più niente della rete: per ottenere un fondo generato dalla rete serve una
   sorgente interna di fluttuazioni lente correlate (sincronia), non un ingresso esterno.
3. Questo rafforza le due proposte aperte: i **ritardi di conduzione** (proposta bRain del
   2017), che possono generare ritmi propri, e un **anello talamo–corteccia** con un punto
   di lavoro fisso al posto della media mobile (l'anello della prova 17 creava
   un'oscillazione artificiale).

## Riproduzione

```
python scala.py scala 4          # ~5 ore sul Pi 4 (riprende da sola)
python grafici.py > risultati.txt
```

Le tracce (attività media degli ultimi 5.000 cicli e talamo, chiave `_th`) sono in
`scala/tracce.npz`. Alla fine il log mostra avvisi del `resource_tracker` di
multiprocessing (pulizia dei semafori alla chiusura); i 76 run sono tutti salvati.
