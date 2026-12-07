# Esperimento 29, "GA con i ritardi" (giro 9), 7 dicembre 2026

Versione: `62c769e` (branch `claude/ga-ritardi`). Il primo lancio (`883a0ae`, log in
`ga9_primo.log`) si è fermato dopo 11 run perché sul seme 1 la serie NARMA-10 del compito
base divergeva; `62c769e` sceglie in modo deterministico la prima serie d'ingresso stabile
(`safe_input`: per il seme 1 la serie successiva, per gli altri semi nessun cambio). Gli 11
run già fatti hanno ingressi identici e sono rimasti in cache. Backend Numba, EEG v4 solo
come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 496 run in 10 ore e 28 minuti (10:21–20:49).
Versione e hardware sono in ogni riga di `ga9/run.jsonl`.

## Perché

Le prove 26–27 hanno mostrato che i ritardi eterogenei (`grid.delay_jitter`, J) e le
connessioni lontane con ritardo (`grid.long_range`, M) spostano il bordo fra memoria breve
e lunga, cosa che il GA della prova 21 sui soli geni guadagno, inibizione e α non
riusciva a fare. La prova 28 ha mostrato che il vecchio punteggio breve S non vedeva più
le differenze. Prima del GA il punteggio breve è stato quindi rivisto.

## Il punteggio breve v2

`autcell.analysis.tasks.capacity_scores` e `short_score_v2`:

S v2 = media di min(MC300 / 60, 1), min(C2 / 200, 1), max(0, 1 − NARMA-10)

MC300 è la memory capacity con ritardi 1–300 e C2 la capacità non lineare di grado 2, come
nella prova 28. Tutto su 30.000 cicli con 1.000 neuroni letti. QC e XC spariscono: erano
casi particolari di C2. Rivalutando le reti delle prove 26–28 ([`rivaluta.txt`](rivaluta.txt))
la classifica di (S+L)/2 cambia poco in testa (α J4 0,786, baseline 4 a 32³ 0,782), ma
ora la rete delle prestazioni J 2 (MC300 59) supera quella senza ritardi (0,69 contro
0,59), cosa che il vecchio S, saturo a MC 25, non vedeva.

## Impostazione

- **Rete** 16³, nessun talamo. Per ogni rete e seme quattro run:
  - compito base v2 (1.000 + 30.000 cicli, MC300, C2, NARMA-10, EEG);
  - accumulo (20.000 cicli), memoria di lavoro (40.000), ritmo60 (13.200), come nella prova 21.
- **Punteggio del seme** = (S v2 + L)/2. **Fitness** = media − deviazione standard sui
  semi 0 e 1.
- **Geni**:
  - guadagno [2, 24];
  - inibizione [0,4, 0,85];
  - α_max [0,1, 1] (log);
  - rapporto α_min/α_max [0,01, 1] (log);
  - η della soglia [0,3, 1] (log);
  - **J** [0, 6] e **M** [0, 8], interi.
- **Popolazione** 14, 6 generazioni, 4 élite, torneo a 3, incrocio e mutazione come nella
  prova 21. La generazione 0 ha 6 reti di riferimento (α 0,1–1 con M0, J2, J4, M4 J2;
  prestazioni η 0,5 con M0 e J2) più 8 casuali.

## Risultati

![sintesi](ga9_sintesi.png)

Tabelle complete in [`risultati.txt`](risultati.txt).

| rete | fitness | semi 0 / 1 | S2 | L | MC300 | C2 | NARMA | geni |
|---|---|---|---|---|---|---|---|---|
| **GA 1, famiglia "lunga"** (gen 5) | **0,810** | 0,810 / 0,811 | 0,68 | **0,94** | 52 | 92 | 0,29 | g 6,4 inh 0,50 α 0,04–0,49 η 0,58 **J 4 M 5** |
| GA, famiglia "breve" (gen 3) | 0,776 | 0,776 / 0,811 | **0,91** | 0,68 | **60** | **182** | 0,15 | g 3,9 inh 0,58 α 0,36–1 η 0,64 J 4 M 2 |
| GA, famiglia "equilibrata" (gen 3) | 0,765 | 0,765 / 0,775 | 0,72 | 0,82 | 51 | 118 | 0,27 | g 6,7 inh 0,42 α 0,03–0,47 η 0,51 J 3 M 5 |
| α 0,1–1 M4 J2 (riferimento) | 0,743 | 0,743 / 0,798 | 0,71 | 0,83 | 43 | 124 | 0,22 | |
| α 0,1–1 J4 (riferimento) | 0,738 | 0,804 / 0,738 | 0,74 | 0,80 | 51 | 123 | 0,21 | |
| α 0,1–1 J2 (baseline 4) | 0,709 | 0,801 / 0,709 | 0,63 | 0,88 | 37 | 107 | 0,26 | |
| α 0,1–1 M0 (riferimento) | 0,675 | 0,700 / 0,675 | 0,48 | 0,90 | 25 | 65 | 0,38 | |
| prestazioni η 0,5 J2 (riferimento) | 0,638 | 0,638 / 0,710 | 0,93 | 0,42 | 56 | 202 | 0,15 | |

**1. Il GA supera i riferimenti, sui 2 semi della fitness.** Il migliore arriva a
**0,810**, contro 0,743 del migliore dei riferimenti. È anche il più stabile fra i semi
(0,810 / 0,811). Il GA ha avuto bisogno dei nuovi geni: per 3 generazioni il migliore è
stato un mutante casuale della generazione 0 (J 3 M 5), poi la famiglia J 4 M 5 l'ha
superato.

**2. Tre famiglie, e il conflitto breve/lungo resta.**
- **Lunga**: α basso ed eterogeneo (0,03–0,5), η ~0,55, J 4 M 5. Memoria lunga quasi al
  massimo: accumulo 0,88, memoria di lavoro 0,96, ritmo nel silenzio 0,98. Memoria breve
  media (MC300 52, C2 92).
- **Breve**: la rete delle prestazioni con J 4 M 2 e α 0,36–1. Ha il calcolo migliore
  (C2 182, NARMA 0,15) ma perde il ritmo nel silenzio (0,46).
- **Equilibrata**: J 3 M 5, guadagno 6,7. Ha tutte e due le memorie attorno a 0,75–0,85.

Nessuna rete ha S2 e L sopra 0,8 insieme: la più vicina è una J 3 M 5 della generazione 5
(0,80 e 0,79 di media, ma 0,846 / 0,746 sui due semi). Fra le reti buone (fitness > 0,3)
la correlazione fra S2 e L è −0,33.

**3. I ritardi sono nella ricetta di tutte le reti buone.** Tutte le reti con fitness
sopra 0,75 hanno J 3–4 e quasi tutte M 5 (grafico a destra). Le connessioni lontane, che
nella prova 26 da sole costavano memoria lunga, qui convivono con una memoria lunga di
0,94. La differenza sta nell'α basso ed eterogeneo e in η ~0,55, che la proteggono.

**4. Le tracce** non mostrano derive, e in 496 run nessun neurone letto è fermo o morto.

![tracce](ga9_tracce.png)

Il vincitore oscilla debolmente sul seme 1 (periodo ~20 cicli, ampiezza ~0,3% dell'attività
media), non sul seme 0. È lo stesso tipo di oscillazione che nella prova 27 aveva fatto
crollare M4 J2 su un seme nuovo: la conferma deve controllarlo.

**5. EEG.** Sopra 0,7 in 4 run su 496.
- I due valori più alti (0,85 e 0,82) vengono da una rete casuale con guadagno 22 e
  fitness 0,51.
- Poi vengono la riga stretta di periodo 16 della α J4 (0,81) e una rete J3 M2 (0,77).
- Le reti migliori hanno EEG 0.
- Come sempre, l'EEG alto sta nelle reti che calcolano poco.

## Conferma (esperimento 30)

In corso: [`conferma9.py`](conferma9.py), versione `cf2c4f6`. Una rete per famiglia, più
baseline 4 e α M4 J2, a 16³ sui semi nuovi 2–5; il vincitore e la baseline 4 anche a 32³
(semi 0–1). 96 run.

## Rigenerare

```
python rivaluta.py > rivaluta.txt     # punteggio S v2 sulle reti delle prove 26–28
python ga9.py ga9 3 6                 # il GA, ~10,5 ore sul Pi a 3 processi (riprende da solo)
python conferma9.py conferma9 3       # la conferma, ~6 ore
python grafici.py > risultati.txt     # tabelle e grafici del GA e della conferma
```
