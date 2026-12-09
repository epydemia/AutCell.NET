# Esperimento 38, "rumore intrinseco" (passo M1 del modello completo), 9 dicembre 2026

Versione: `20f489f` (branch `claude/modello-m1`), parametro nuovo `neuron.noise_sigma`
([model.md §3.6](../../model.md)) e stimatore MR di m (§7.4). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 100 run a 16³ in 2 ore e 40 minuti. Versione e hardware sono in ogni riga
di `rumore16/run.jsonl`.

## Perché

La baseline 5, senza ingresso, si congela a un punto fisso (prova 36). Nel cervello un ingresso
sinaptico casuale arriva sempre, e la letteratura dice che la sua forza decide il regime
(Zierenberg e colleghi 2018): con il rumore giusto la rete dovrebbe muoversi da sola, in un
regime riverberante (m ≈ 0,98–0,995, come la corteccia a riposo). Domande:

1. con un rumore indipendente per neurone la rete smette di congelarsi?
2. in che regime va (m)?
3. che cosa costa ai compiti?

## Impostazione

- **Rete**: baseline 6 (`cb5bc76a56`, vincitore della prova 37), 16³, semi 0–1.
- **Rumore**: gaussiano, σ_n · ξ(i, t) sommato a `net` di ogni neurone a ogni ciclo, acceso
  anche durante i compiti. σ_n ∈ {0; 0,01; 0,03; 0,1; 0,3; 1} a guadagno invariato, più
  guadagno ×0,85 e ×1,15 a σ 0 e 0,1.
- **Compiti**: la batteria della prova 37 (base, accumulo, memoria, ritmo60) più **riposo**:
  nessun ingresso, 5.000 cicli scartati e 15.000 misurati. Dal riposo: m e τ (stimatore MR
  sull'attività media), CV e deriva dell'attività, quota di neuroni fermi, EEG, picco spettrale.

## Risultati

![sintesi](rumore_sintesi.png)

Tabella completa in [`risultati.txt`](risultati.txt).

| σ_n | guadagno | (S v2 + L)/2 | S v2 | L | MC300 | mem. lavoro | riposo: m | CV attività | Δ |
|---|---|---|---|---|---|---|---|---|---|
| **0** | ×1 | **0,766** | 0,94 | 0,59 | 61 | 0,92 | (1,00) | 0,000 | 3·10⁻⁹ |
| 0,01 | ×1 | 0,431 | 0,60 | 0,27 | 45 | 0,27 | 0,32 | 0,000 | 4·10⁻⁴ |
| 0,03 | ×1 | 0,275 | 0,45 | 0,10 | 36 | 0,05 | 0,32 | 0,000 | 1·10⁻³ |
| 0,1 | ×1 | 0,192 | 0,35 | 0,03 | 26 | 0,00 | 0,32 | 0,000 | 4·10⁻³ |
| 0,3 | ×1 | 0,146 | 0,28 | 0,02 | 17 | 0,01 | 0,32 | 0,001 | 1·10⁻² |
| 1 | ×1 | 0,089 | 0,17 | 0,01 | 8 | 0,01 | 0,33 | 0,005 | 4·10⁻² |
| 0 | ×0,85 | 0,726 | 0,86 | 0,59 | 51 | 0,93 | (1,00) | 0,000 | 2·10⁻⁹ |
| 0,1 | ×0,85 | 0,165 | 0,31 | 0,02 | 20 | 0,00 | 0,33 | 0,000 | 4·10⁻³ |
| 0 | ×1,15 | 0,746 | 0,94 | 0,55 | 76 | 0,83 | (1,00) | 0,000 | 4·10⁻⁹ |
| 0,1 | ×1,15 | 0,234 | 0,42 | 0,04 | 37 | 0,01 | 0 (nessuna correlazione) | 0,001 | 4·10⁻³ |

Δ è la variazione media per ciclo dei neuroni a riposo; EEG 0 ovunque.

**0. Controllo.** Senza rumore la baseline 6 a 16³ fa 0,766, lo stesso punteggio che ha a 32³
nella prova 37 (0,767).

**1. Il rumore distrugge le capacità, anche il più piccolo.** Con σ 0,01 il punteggio quasi si
dimezza (0,766 → 0,431). Crolla soprattutto la memoria lunga: L 0,59 → 0,27, memoria di lavoro
0,92 → 0,27. Da σ 0,1 in su la memoria lunga è zero. La memoria breve resiste un po' di più
(MC300 61 → 45 → 26). Cambiare il guadagno del 15% in su o in giù non cambia niente.

**2. Senza rumore la rete a riposo è un punto fisso.** Δ ~10⁻⁹, CV 0. La m ≈ 1 misurata a σ 0 è
un artefatto: l'attività scende lentissimamente verso il punto fisso (τ 1.300–28.000 cicli,
ampiezza 10⁻⁷), e lo stimatore vede quella deriva come una correlazione perfetta. Non è
criticità.

**3. Con il rumore la rete è fortemente contrattiva.** m ≈ 0,32 a ogni σ: una perturbazione si
spegne in circa un ciclo. I neuroni si muovono (nessuno resta fermo), ma solo perché il rumore
li spinge; l'attività media non si muove (CV ≤ 0,5%), perché il rumore indipendente si media su
4.096 neuroni e la rete non lo amplifica. Nessun EEG.

**4. Tracce.** Nessuna oscillazione nei compiti. Le sei tracce di riposo a σ 0 hanno un "picco"
0,33–0,71, ma alla frequenza 1/15.000 e con ampiezza 10⁻⁷: è la deriva lenta del punto 2, non
un ritmo.

## Conclusione

La baseline 6 calcola con una dinamica deterministica, molto precisa e lontana dalla criticità
(m 0,32). Il rumore additivo non la rende viva: la rende sorda. La memoria lunga, che sta in
piccoli spostamenti della soglia e dei pesi (prova 22), è la prima a sparire.

Il regime riverberante della letteratura non si ottiene aggiungendo rumore a questa rete: serve
una dinamica interna che amplifichi le fluttuazioni (m vicino a 1). Il rumore va quindi lasciato
spento nelle baseline e ripreso solo insieme a un meccanismo che porti m vicino a 1 (STP, NMDA,
guadagno evoluto insieme al rumore). È quello che misura la prova 39 (M2–M8 sulla baseline 6).

## Rigenerare

```
# Pi 4, ~2 ore e 40 minuti
PYTHONPATH=../../.. GA10_LATO=16 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python rumore.py rumore16 3
PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
```
