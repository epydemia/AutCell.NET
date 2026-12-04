# Esperimento 17, "talamo 2": robustezza, talamo non uniforme, anello chiuso, 4 dicembre 2026

Versione: `02e5647` (branch `claude/talamo-2`), backend Numba, fitness EEG v4
(`../2026-12-03-fitness-v4/eegscore4.py`, usata solo come misura).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba,
280 run in 78 minuti. Versione e hardware sono in ogni riga di `talamo2/talamo2.jsonl`.

## Perché

L'[esperimento 16](../2026-12-04-talamo/README.md) ha trovato EEG alto e prestazioni alte
nella stessa rete con un talamo esterno debole e lento, ma su 2 semi e con lo spettro in
gran parte copiato dall'ingresso. Prima di toccare il modello (decisione di Daniele) si
finiscono i test con il talamo esterno:
- **a) robustezza**: il risultato regge su 8 semi?
- **b) talamo non uniforme**: se il talamo arriva solo a una parte dei neuroni, la memoria
  costa meno?
- **c) anello chiuso**: se il talamo "ascolta" la corteccia, il ritmo e il fondo li genera
  il sistema invece del rumore esterno?

## Impostazione (`talamo2.py`)

Come nella prova 16: ingresso del compito u bianco nel 20% dei neuroni (ampiezza 0,3 ·
guadagno), compiti sugli ultimi 7.000 di 10.000 cicli, EEG sull'attività media dei neuroni
senza ingresso del compito (ultimi 5.000 cicli), λ sotto carico. Il talamo è una corrente
k · guadagno · s_c(t) sui neuroni della maschera del canale c; s è un rumore di
Ornstein-Uhlenbeck (deviazione standard 1, memoria τ).

Reti (16³, inibizione 0,65): **g 4 α 1** (la migliore per i compiti), **g 8 α 0,1–1** e
**g 6 α 0,03–1** (le migliori con α eterogeneo della prova 15).

- a) k 0 / 0,02 / 0,05 con τ 20, e k 0,05 con τ 1 (quasi bianco) per le reti eterogenee;
  semi 0–7 (88 run).
- b) τ 20, k 0,05 e 0,1: un canale su un 25% o 50% casuale dei neuroni (`frac25`,
  `frac50`), oppure 2 o 4 canali indipendenti su fette lungo x (`zone2`, `zone4`); semi
  0–3 (96 run).
- c) τ 20, k 0,05: s(t) = a·s(t−1) + √(1−a²)·(σ·ξ(t) + fb·z(t−1)), con z l'attività media
  di tutta la rete standardizzata con media e varianza mobili (orizzonte 1.000 cicli,
  anello spento nei primi 500). fb = −2, −1 (anello inibitorio, come il nucleo
  reticolare), +1, +2 (eccitatorio); σ = 1 o 0,3 (rumore proprio del talamo); semi 0–3
  (96 run).

Misure nuove (`grafici.py`):
- **copia del talamo**: r² della regressione lineare dell'attività sui valori del talamo
  ai ritardi 0–30, tutti i canali;
- **copia del rumore** (solo c): la stessa regressione, ma sul talamo che ci sarebbe con il
  solo rumore proprio (anello aperto). Indica quanto dell'attività viene dall'esterno e
  quanto è generato dall'anello.

Il talamo è salvato in `tracce.npz` solo per l'anello chiuso; negli altri casi si
ricostruisce dal seme. Tabelle complete: [`risultati.txt`](risultati.txt).

## Risultati

![sintesi](talamo2_sintesi.png)

### a) Robustezza (8 semi)

| rete | k | τ | prestazione | MC | EEG v4 | semi con EEG ≥ 0,7 | β | copia del talamo |
|---|---|---|---|---|---|---|---|---|
| g 4 α 1 | 0 | — | 0,85 ± 0,03 | 25,3 ± 1,8 | 0,00 | 0/8 | −0,81 | — |
| g 4 α 1 | 0,02 | 20 | 0,82 ± 0,04 | 24,1 ± 1,8 | 0,48 ± 0,34 | 4/8 | +0,69 | 0,70 |
| g 4 α 1 | 0,05 | 20 | 0,76 ± 0,08 | 21,7 ± 2,8 | **0,95 ± 0,04** | **8/8** | +1,09 | 0,92 |
| g 8 α 0,1–1 | 0 | — | 0,61 ± 0,04 | 17,3 ± 1,5 | 0,00 | 0/8 | +0,51 | — |
| g 8 α 0,1–1 | 0,02 | 20 | 0,57 ± 0,04 | 15,9 ± 1,6 | 0,88 ± 0,03 | 8/8 | +1,78 | 0,88 |
| g 8 α 0,1–1 | 0,05 | 1 | 0,52 ± 0,04 | 14,3 ± 1,5 | 0,07 ± 0,09 | 0/8 | +0,55 | 0,96 |
| g 6 α 0,03–1 | 0,02 | 20 | 0,47 ± 0,03 | 12,1 ± 1,1 | 0,83 ± 0,04 | 8/8 | +2,14 | 0,97 |
| g 6 α 0,03–1 | 0,05 | 1 | 0,43 ± 0,02 | 11,2 ± 1,0 | 0,24 ± 0,17 | 0/8 | +0,79 | 0,99 |

- **La ricetta regge**: con g 4 α 1 e un talamo con k 0,05 e τ 20 tutti gli 8 semi hanno
  EEG ≥ 0,7 (media 0,95), con prestazione 0,76 e MC 22 (senza talamo 0,85 e 25). Con
  k 0,02 la memoria costa meno ma l'EEG passa la soglia solo in metà dei semi.
- La prova 16 era stata un po' ottimista: sui 2 semi la stessa rete aveva prestazione
  0,86 con talamo; su 8 semi il costo medio è ~0,09 di prestazione e ~3,6 di MC.
- **Il talamo quasi bianco non basta**: le reti eterogenee prendono EEG 0,07 e 0,24 in
  media, nessun seme sopra 0,7. Il β 0,5–0,9 della prova 16 si conferma, ma il fondo che la
  rete produce da sola resta troppo piatto per la v4.

### b) Talamo non uniforme (4 semi, τ 20)

| rete | talamo | k | prestazione | MC | EEG v4 | semi con EEG ≥ 0,7 | copia del talamo |
|---|---|---|---|---|---|---|---|
| g 4 α 1 | tutti i neuroni | 0,05 | 0,75 ± 0,11 | 22,0 ± 3,7 | 0,94 | 4/4 | 0,89 |
| g 4 α 1 | 25% | 0,1 | 0,78 ± 0,03 | 23,4 ± 1,3 | 0,71 | 2/4 | 0,73 |
| g 4 α 1 | **50%** | **0,05** | **0,81 ± 0,03** | **24,3 ± 1,2** | **0,79** | **4/4** | 0,73 |
| g 4 α 1 | 50% | 0,1 | 0,74 ± 0,04 | 22,2 ± 1,4 | 0,93 | 4/4 | 0,90 |
| g 4 α 1 | 2 fette | 0,05 | 0,73 ± 0,11 | 21,4 ± 3,3 | 0,91 | 4/4 | 0,80 |
| g 4 α 1 | 4 fette | 0,1 | 0,57 ± 0,08 | 17,5 ± 2,0 | 0,96 | 4/4 | 0,89 |

- **Metà dei neuroni è il compromesso migliore**: con il talamo sul 50% dei neuroni,
  g 4 α 1 ha EEG ≥ 0,7 in tutti i semi con prestazione 0,81 e MC 24, cioè costa meno della metà
  di quanto costa il talamo su tutti i neuroni. Anche la copia del talamo scende (0,73).
- Più canali indipendenti su fette **non aiutano**: a parità di k costano di più (4 fette,
  k 0,1: MC 17,5). Il segnale medio somma canali scorrelati, quindi serve più ampiezza
  per lo stesso EEG.
- Per le reti eterogenee il quadro è lo stesso, a livelli più bassi (prestazione 0,4–0,5).

### c) Anello chiuso (4 semi, τ 20, k 0,05)

| rete | anello | σ | prestazione | MC | EEG v4 | dev. std talamo | copia del talamo | copia del rumore |
|---|---|---|---|---|---|---|---|---|
| g 4 α 1 | aperto | 1 | 0,75 | 22,0 | 0,94 | 1,0 | 0,89 | 0,89 |
| g 4 α 1 | −1 | 1 | 0,71 | 22,0 | 0,00 | 1,4 | 0,94 | 0,75 |
| g 4 α 1 | −2 | 0,3 | 0,57 | 18,7 | 0,00 | 2,0 | 0,99 | 0,10 |
| g 4 α 1 | +1 | 1 | 0,46 | 13,4 | 0,94 | 6,0 | 0,98 | 0,20 |
| g 4 α 1 | +1 | 0,3 | 0,51 | 14,7 | 0,75 | 5,9 | 0,99 | 0,04 |
| g 4 α 1 | +2 | 1 | 0,14 | 5,3 | 0,64 | 12,4 | 0,99 | 0,07 |
| g 8 α 0,1–1 | −1 | 0,3 | 0,61 | 17,1 | 0,00 | 0,3 | 0,74 | 0,24 |
| g 8 α 0,1–1 | +1 | 1 | 0,15 | 4,7 | 0,86 | 6,5 | 0,99 | 0,09 |

![tracce](talamo2_tracce.png)

- **Anello inibitorio**: il talamo si oppone alle fluttuazioni della corteccia e le
  spegne. L'EEG va a 0 (spettro piatto o crescente). Le prestazioni restano vicine a
  quelle senza talamo (g 8 α 0,1–1: 0,61, uguale a k = 0). È uno stabilizzatore, non una
  sorgente di EEG.
- **Anello eccitatorio**: il talamo si autoamplifica (deviazione standard 6–13 volte il
  rumore proprio) e la copia del rumore scende a 0,02–0,2. **Per la prima volta le
  fluttuazioni lente sono generate dal sistema e non copiate dall'esterno.** Ma le tracce
  mostrano che non è un fondo 1/f: è un'**oscillazione lenta regolare** (periodo ~530
  cicli, ultimo pannello), che la v4 premia perché lo spettro scende ripido sopra il
  picco. Il periodo dipende quasi certamente dall'orizzonte di 1.000 cicli della media
  mobile con cui standardizzo z: quando la media mobile raggiunge l'attività, z cambia
  segno e l'anello si inverte. È quindi un **oscillatore di rilassamento costruito
  dall'anello come l'ho scritto**, non una proprietà della rete.
- In più l'anello eccitatorio costa molta memoria (MC 4–15), perché la sua ampiezza
  effettiva è 6–13 volte quella del talamo aperto. Nella prova 16 il talamo aperto con
  k 0,2–0,5 costava allo stesso modo.

## Conclusioni

1. **La ricetta "talamo esterno debole e lento" è robusta**: g 4 α 1 con k 0,05 e τ 20 ha
   EEG ≥ 0,7 su 8 semi su 8, con prestazione 0,76 e MC 22.
2. **Con il talamo su metà dei neuroni costa meno della metà**: EEG ≥ 0,7 in 4 semi su 4,
   prestazione 0,81 e MC 24 (senza talamo 0,85 e 25). È il miglior compromesso trovato
   finora.
3. Il fondo 1/f resta **quasi tutto copiato** dal talamo (copia 0,7–0,9). Con un talamo
   quasi bianco nessuna rete lo produce da sola in modo robusto.
4. L'anello chiuso, nella forma provata, non serve: l'inibitorio spegne le fluttuazioni,
   l'eccitatorio diventa un oscillatore di rilassamento il cui periodo dipende dalla
   standardizzazione con media mobile. Un anello più realistico (talamo che integra
   l'attività rispetto a un livello fisso, con saturazione, e k ridotto per mantenere
   l'ampiezza) potrebbe dare risultati diversi: da provare se interessa.

## Prossimi passi proposti

- Il GA sulle prestazioni (rimandato dalla prova 16), con un talamo esterno fisso sul 50%
  dei neuroni (k 0,05, τ 20) come "ambiente". In questo modo misuriamo se l'evoluzione
  trova reti che sopportano meglio il talamo, cioè che hanno EEG alto e prestazioni alte
  insieme.
- In alternativa o in parallelo: i ritardi di conduzione proposti in
  [bRain](../../proposte/2017-bRain.md), il primo cambio del modello da provare.

## Riproduzione

```
python talamo2.py talamo2 4      # ~80 minuti sul Pi 4 (riprende da solo)
python grafici.py > risultati.txt
```

