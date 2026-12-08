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

## Conferma (esperimento 30), 8 dicembre

Versione `cf2c4f6`, stesso hardware, 3 processi; 96 run in 4 ore e 46 minuti (20:55–01:41).
Script [`conferma9.py`](conferma9.py), dati in `conferma9/conferma9.jsonl`.

**Perché**: la fitness usa 2 semi, e nella prova 21 un vincitore su 2 semi era sparito
nella conferma. Le prime 3 reti dell'ultima generazione sono la stessa famiglia (J 4 M 5,
geni quasi uguali), quindi si conferma una rete per famiglia: "lunga" (il vincitore,
0,810), "breve" (0,776) ed "equilibrata" (0,765). I riferimenti sono la baseline 4 (α J2)
e α M4 J2, fragile nella prova 27. Tutte sono provate a 16³ sui semi nuovi 2–5; il
vincitore e la baseline 4 anche a 32³ (semi 0–1).

![conferma](conferma9_sintesi.png)

| rete | lato | semi | (S+L)/2 | peggiore | S2 | L | acc | wm | ritmo | MC300 | C2 | NARMA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GA lunga (J4 M5) | 16³ | 4 | 0,794 | 0,742 | 0,66 | **0,93** | 0,94 | 0,91 | 0,94 | 51 | 83 | 0,29 |
| **GA breve (J4 M2)** | 16³ | 4 | **0,808** | **0,798** | **0,89** | 0,72 | 0,88 | 0,84 | 0,45 | **57** | **180** | **0,17** |
| GA equilibrata (J3 M5) | 16³ | 4 | 0,797 | 0,755 | 0,70 | 0,89 | 0,94 | 0,84 | 0,89 | 51 | 110 | 0,28 |
| α J2 (baseline 4) | 16³ | 4 | 0,744 | 0,731 | 0,61 | 0,88 | 0,89 | 0,89 | 0,85 | 38 | 96 | 0,27 |
| α M4 J2 | 16³ | 4 | 0,673 | **0,329** | 0,56 | 0,79 | 0,86 | 0,71 | 0,79 | 35 | 89 | 0,36 |
| **GA lunga (J4 M5)** | 32³ | 2 | **0,818** | 0,816 | 0,69 | **0,95** | 0,90 | 0,95 | 0,99 | 55 | 87 | 0,29 |
| α J2 (baseline 4) | 32³ | 2 | 0,789 | 0,775 | 0,67 | 0,90 | 0,79 | 0,92 | 0,99 | 49 | 95 | 0,27 |

Per seme (16³, semi 2 / 3 / 4 / 5):
- GA lunga 0,828 / 0,805 / 0,800 / 0,742;
- GA breve 0,798 / 0,825 / 0,798 / 0,811;
- GA equilibrata 0,814 / 0,808 / 0,810 / 0,755;
- baseline 4 0,749 / 0,735 / 0,762 / 0,731.

A 32³ i semi 0 / 1 danno 0,820 / 0,816 per il vincitore e 0,775 / 0,803 per la baseline 4.
Nessun neurone letto fermo o morto. EEG 0 quasi ovunque, massimo 0,57 (GA lunga, seme 5,
memoria di lavoro: è l'oscillazione descritta sotto).

**1. Il GA regge: tutte e tre le famiglie battono la baseline 4 su tutti i semi nuovi.** In
media +0,05–0,06 a 16³ (0,79–0,81 contro 0,74), e su ogni seme preso da solo. Per la rete
lunga il margine sul seme 5 è minimo (0,742 contro 0,731). A **32³** il vincitore fa
**0,818** contro 0,789, meglio su entrambi i semi: è il nuovo record della batteria con il
punteggio v2. Più neuroni aiutano soprattutto la memoria lunga (0,95) e la MC300 (55).

**2. L'ordine fra le famiglie cambia, e le differenze fra loro sono rumore.** Il vincitore
del GA (0,810 sui semi 0–1) scende a 0,794 sui semi nuovi. La rete breve, terza nel GA,
sale a 0,808 ed è la più stabile (peggiore seme 0,798). Fra le tre famiglie ci sono
0,014, meno della variazione fra un seme e l'altro. Si sceglie la famiglia in base a che
cosa serve:
- **la breve** per calcolo e memoria breve (C2 180, NARMA 0,17), ma perde il ritmo nel
  silenzio (0,45);
- **la lunga** per la memoria di centinaia di cicli (0,93–0,95).

**3. Le connessioni lontane portano oscillazioni collettive su alcuni semi.**

![tracce della conferma](conferma9_tracce.png)

Il seme peggiore delle due famiglie con M 5 (lunga ed equilibrata, entrambe seme 5) ha
un'oscillazione regolare di periodo ~40 cicli (picco-picco ~2% dell'attività media), sia
nel compito base sia nella memoria di lavoro. Costa soprattutto il ritmo nel silenzio (0,84 e 0,71 contro
0,94–0,98 sugli altri semi), ma non fa crollare la rete. α M4 J2 invece crolla di nuovo
sul seme 3 (0,329, MC300 17, memoria di lavoro 0,35), lo stesso seme della prova 27,
con un'oscillazione più forte. La rete breve (M 2) e la baseline 4 (M 0) non oscillano su
nessun seme. Con α basso e η ~0,55 il danno è molto minore che nella rete α 0,1–1, ma
il rischio resta: è la stessa lezione della prova 27.

**4. A 32³ l'oscillazione non c'è** (vincitore, semi 0–1): forse la rete più grande la
smorza, ma con 2 semi non si può dire.

**Conseguenze**:
- **Candidata baseline 5**: la rete lunga a 32³ (0,818), oppure la breve a 16³, la più
  stabile fra i semi. La decisione spetta a Daniele.
- Le connessioni lontane vanno tenute con un controllo delle oscillazioni (una penalità
  nel GA, o una misura della riga spettrale nelle tracce).
- Il conflitto breve/lungo si è spostato, non è sparito: la rete breve ha S2 0,89 e L 0,72,
  la lunga S2 0,66 e L 0,93.

## Rigenerare

```
python rivaluta.py > rivaluta.txt     # punteggio S v2 sulle reti delle prove 26–28
python ga9.py ga9 3 6                 # il GA, ~10,5 ore sul Pi a 3 processi (riprende da solo)
python conferma9.py conferma9 3       # la conferma, ~5 ore
python grafici.py > risultati.txt     # tabelle e grafici del GA e della conferma
```
