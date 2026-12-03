# Giro evolutivo 4: membrana con memoria, 3 dicembre 2026

Versione: `812fc37` (branch `claude/membrana`), backend NumPy, Raspberry Pi 4, fitness `eegscore3.py`. *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Seguito del [primo test della membrana](../2026-12-03-membrana-test/README.md). Primo
giro evolutivo con il modello modificato ([`membrana.md`](../../membrana.md)).

## Impostazione

- Come il giro 3 (16³, fitness v3 `eegscore3.py`, 8 generazioni da 12, λ corretto),
  con queste differenze:
  - nuovo gene **`alpha`** (`neuron.membrane_alpha`, 0,05–1, scala log); `gain` fino a 40;
  - 5.000 cicli, di cui i primi **1.500 scartati** (con la membrana l'attività sale
    lentamente per ~1.000 cicli);
  - λ con il metodo dei gemelli esteso al potenziale `V`;
  - criterio di congelamento più tollerante (finestra 500 cicli, variabilità < 10⁻⁴,
    dal ciclo 1.000), perché le reti con membrana hanno pause quiete che il vecchio
    criterio poteva scambiare per morte.
- Generazione 0: la rete A della baseline con α = 1 (controllo) e con le combinazioni
  guadagno/α del test mirato (12/0,5, 24/0,5, 24/0,2, 12/0,2, 18/0,35, 18/0,5, 30/0,3),
  la B a guadagno 14,3 e α 0,2, più 3 casuali.
- File: `ga4.py`, `individui.jsonl`, `migliori.json`, `log.txt`; robustezza:
  `robust.py`, `robustezza.jsonl`, `plot_robust.py`.

## Risultati del giro

| generazione | migliore | media | vive |
|---|---|---|---|
| 0 | 1,000 | 0,41 | 8/12 |
| 1 | 1,000 | 0,53 | 8/12 |
| 2 | 1,000 | 0,76 | 10/12 |
| 3 | 1,000 | 0,33 | 5/12 |
| 4 | 1,000 | 0,58 | 7/12 |
| 5 | 1,000 | 0,62 | 9/12 |
| 6 | 1,000 | 0,64 | 9/12 |
| 7 | 1,000 | 0,58 | 7/12 |

- 82 valutazioni, **24 con fitness ≥ 0,99** (il massimo dei giri 2 e 3 era 0,55).
- Già in generazione 0 due reti arrivano a 1,00: guadagno 18 con α 0,35 e guadagno 30
  con α 0,30. Le tracce sono state controllate prima di considerarle valide
  (`migliori_tracce.png`): spettro che segue 1/f per quasi due decadi, picco moderato,
  ritmo a raffiche, nessuna alternanza, nessuna deriva.
- **La ricetta** delle reti a 1: guadagno 18–33, **α 0,29–0,35** (`τ_m` ≈ 3 cicli),
  inibizione 65%, refrattario 2,6, pendenza ~3,3, solo Hebb, modalità ampiezza, soglia
  moltiplicativa; β 1,3–2,0, λ +0,07…+0,15. L'evoluzione ha scartato Kandel,
  retrodiffusione, modalità frequenza e soglia additiva.
- **La zona buona è stretta**: in generazione 3 la media crolla perché piccoli
  spostamenti uccidono i figli. Refrattario da 2,6 a 1,3–2,1 → λ 0,4–2,8; α da 0,35 a
  0,44 → λ +2,6; lievi cambi di inibizione o pendenza → congelata.
- Con la fitness saturata a 1, dalla generazione 1 in poi il GA non distingue più tra le
  reti buone.

![tracce](migliori_tracce.png)

## Robustezza: stessi parametri, semi diversi

Le 6 migliori (5 distinte: una era un duplicato) rifatte con i semi 1–4 (il GA usa il
seme 0), che cambiano pesi e stato iniziali.

![robustezza](robustezza.png)

Su 20 run distinti:

- **13 hanno uno spettro da EEG** (punteggio EEG ≥ 0,8, β 1,0–1,8). L'1/f non è un
  colpo di fortuna del seme 0 (*correzione*: con la
  [fitness v4](../2026-12-03-fitness-v4/README.md) 8 di questi 13 risultano gobbe; i
  veri 1/f sono 5 su 20);
- **il caos varia molto da seme a seme**: λ da 0,003 a 0,50 con gli stessi parametri.
  Per questo solo 9 su 20 hanno fitness ≥ 0,7: il punteggio 1,00 del GA era in parte
  fortunato;
- **6 si congelano**: tutte e 5 le reti con il seme 4, più una con il seme 2. È una
  morte lenta (le fluttuazioni si smorzano in ~3.000 cicli), come nella baseline: le
  reti stanno vicine al bordo dal lato ordinato. Che il seme 4 uccida tutte le reti
  indica che conta lo stato iniziale, non solo i parametri;
- 1 run (guadagno 18, α 0,29, seme 1) cade in un'alternanza veloce (41% della potenza
  sopra 0,3 cicli⁻¹).

![semi](semi_rete18.png)

**Attenzione, un limite della fitness**: guardando le tracce, il seme 1 della rete a
guadagno 18 e α 0,35 prende EEG 1,00 ma il suo spettro **non è 1/f**: è una "gobba"
larga intorno a 0,07 cicli⁻¹ con il fondo piatto alle frequenze basse. Il fit robusto
del fondo, che ignora i picchi, la interpreta come pendenza. Il seme 2 invece mostra un
vero 1/f, con lunghe pause quiete alternate a raffiche (stati up/down); il seme 3 un 1/f
con un picco netto (*correzione*: a risoluzione più alta anche il seme 3 è una gobba, vedi
[fitness v4](../2026-12-03-fitness-v4/README.md); lì i run da EEG vero risultano 5 su 20,
non 13). Quindi la fitness v3 confonde ancora un ritmo a banda larga con un
fondo 1/f: va migliorata (ad esempio misurando β solo sotto il picco, o controllando che
la potenza alle frequenze più basse sia davvero la più alta).

## Conclusioni

1. **La membrana con memoria risolve il problema della baseline**: con α ≈ 0,3 e un
   guadagno 3–5 volte più alto le reti hanno un fondo 1/f con β 1–2, ritmo a raffiche e
   caos debole. ~~Nella maggior parte dei semi è un vero spettro da EEG.~~ Con la fitness
   v4 lo è solo in 5 run su 20 con semi diversi; con il seme 0 del GA restano 13 reti
   a fitness ≥ 0,99, tutte sulla ricetta.
2. La ricetta però è **fragile**: zona stretta nei parametri, caos che varia molto con lo
   stato iniziale, ~1 rete su 4 che si spegne lentamente.
3. Prossimi passi:
   - valutare ogni individuo del GA su **più semi** (fitness = media o minimo), per
     premiare le reti robuste e non quelle fortunate;
   - correggere la fitness per non scambiare una gobba larga per un fondo 1/f (fatto:
     [fitness v4](../2026-12-03-fitness-v4/README.md));
   - adattamento lento ed eterogeneità ([proposte 2–3](../../proposte/2026-12-03-processi-lenti.md))
     potrebbero allargare la zona buona;
   - poi la vera prova: **capacità di apprendere** (memoria degli ingressi, reservoir).
