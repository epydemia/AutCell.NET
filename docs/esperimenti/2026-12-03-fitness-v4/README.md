# Fitness v4: niente più gobbe scambiate per 1/f, 3 dicembre 2026

Versione: `812fc37` (branch `claude/membrana`), backend NumPy, Mac M1, fitness `eegscore4.py` (confronto con `eegscore3.py`). *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Mac M1 (vedi "Macchine" in `CLAUDE.md`).

Seguito del [giro evolutivo 4](../2026-12-03-evolutivo-membrana/README.md). Primo dei
prossimi passi in `CLAUDE.md`: correggere la fitness prima di altri giri evolutivi.
Fatto sul Mac M1.

## Perché

La fitness v3 (`eegscore3.py`) stima la pendenza del fondo β con un fit robusto che
scarta i punti sopra la retta (i picchi). Una "gobba" larga, con il fondo piatto alle
basse frequenze e la potenza che cala sopra il picco, viene così letta come un fondo
1/f con β 1–2. Nel giro 4 il seme 1 della rete a guadagno 18 e α 0,35 prendeva EEG 1,00
con uno spettro di questo tipo. È la terza volta che una fitness viene aggirata.

## La correzione (`eegscore4.py`)

Una sola misura nuova, **β_basso**: la pendenza dello spettro alle frequenze più basse,
**sotto il picco del ritmo**, da 0,003 a min(0,03, f_picco/2) cicli⁻¹. Si usa uno spettro
di Welch con segmenti da 1024 (risoluzione doppia del fit principale), per avere almeno
5 punti nella banda. In un vero 1/f la potenza continua a salire fino alle frequenze più
basse (β_basso ≈ β); in una gobba o sotto un ginocchio è piatta o scende (β_basso ≤ 0).

β_basso entra come **fattore moltiplicativo** sul totale, come la penalità per le
alternanze già presente: vale 1 da β_basso 0,7 in su e cala come una gaussiana di
larghezza 0,3 sotto. Non basta come voce pesata: in una prima versione era nella voce
"aperiodico" (45%) e le gobbe restavano a 0,53, perché picco, entropia e burst di una
gobba sono "da EEG". Se sotto il picco restano meno di 5 punti (ritmo sotto ~0,02
cicli⁻¹) la verifica non è possibile e il fattore vale 1. Tutto il resto è identico
alla v3.

## Calibrazione su segnali sintetici (`sintetici.py`)

Dieci realizzazioni da 3.500 campioni per famiglia (la durata usata dal GA dopo il
transitorio), media 0,17 e CV 3% come le reti vere. Punteggio EEG medio (minimo):

| segnale | v3 | v4 | β | β_basso |
|---|---|---|---|---|
| EEG β=1 + ritmo 0,08 | 1,00 (0,98) | 0,98 (0,85) | 1,01 | 0,99 |
| EEG β=1,5 + ritmo 0,08 | 0,97 (0,91) | 0,97 (0,91) | 1,52 | 1,50 |
| EEG β=2 + ritmo 0,1 | 0,93 (0,84) | 0,93 (0,84) | 2,00 | 2,01 |
| EEG β=1,5 + ritmo 0,05 | 0,98 (0,88) | 0,98 (0,88) | 1,54 | 1,44 |
| EEG β=1,5 + ritmo 0,02 | 1,00 (0,99) | 0,84 (0,24) | 1,61 | 1,08 |
| rumore bianco | 0,00 | 0,00 | 0,01 | 0,01 |
| oscillazione pura | 0,02 | 0,00 | 0,04 | −0,11 |
| **gobba larga AR(2) a 0,07** | **0,99** | **0,00** | 1,50 | −0,18 |
| **gobba AR(2) + rumore bianco** | **0,99** | **0,00** | 1,00 | −0,20 |
| **gobba a raffiche, fondo piatto** | **0,97** | **0,04** | 1,27 | −0,05 |
| ginocchio a 0,03 (Lorentziana) | 0,87 | 0,24 | 1,34 | 0,31 |
| alternanza periodo 2 + deriva | 0,00 | 0,00 | 2,01 | 2,01 |

![sintetici](sintetici.png)

Il v3 dava 0,97–0,99 a tutte e tre le gobbe; la v4 le azzera e lascia invariati gli EEG
sintetici. L'unico EEG che perde è quello con un ritmo molto lento (0,02 cicli⁻¹): il
ritmo cade nella decade bassa e in qualche realizzazione la confonde (minimo 0,24).
Nelle reti vere il picco sta sopra 0,05.

## Rivalutazione del giro 4 (`rigenera.py`, `rivaluta.py`)

Le tracce del giro 4 non erano nel repo: le ho rigenerate (82 individui del GA con il
seme 0, più i 24 run di robustezza con i semi 1–4; 2 minuti con 4 processi sull'M1).
Il modello è deterministico: il punteggio v3 ricalcolato coincide con quello registrato
entro l'arrotondamento (5·10⁻⁵). Tracce in `tracce.npz`, risultati in
`rivalutazione.jsonl` (la fitness usa il λ registrato, con lo stesso cancello sul caos).

- **GA (seme 0)**: le reti con fitness ≥ 0,99 scendono da 24 a **13**. Le 13 sono tutte
  sulla ricetta del giro 4 (guadagno 18–36, α 0,28–0,35, β 1,3–1,8, β_basso 0,73–1,49,
  λ 0,06–0,17): **la ricetta regge**. Le reti con EEG ≥ 0,8 scendono da 49 a 24.
- **Robustezza (semi 1–4)**: sui 20 run distinti, quelli con uno spettro da EEG
  (punteggio ≥ 0,8) sono **5, non 13**. Le gobbe vere erano 8: le reti sono meno
  robuste di quanto sembrava.

![spettri](spettri.png)

Spettri (segmenti da 1024; in arancione la banda di β_basso; punteggiata una retta 1/f^1,5
di riferimento) e tracce dei casi chiave:

- **Gobbe** (seme 1 e seme 3 della rete a guadagno 18, `a217b9d510`): la potenza *sale*
  dalle basse frequenze fino al picco a 0,06–0,1; la traccia è un'oscillazione stazionaria
  senza fluttuazioni lente. v3 1,00/0,91/1,00 → v4 0. **Correzione al README del giro 4**:
  lì il seme 3 era descritto come "1/f con un picco netto"; lo spettro a risoluzione più
  alta mostra che sotto il picco è piatto, quindi è una gobba anche lui.
- **Veri 1/f** (seme 2 della stessa rete, `c97c364bfe` seme 2, `db9959b0f4` seme 3,
  `e1aab71249` seme 3, la rete `8aa9fcf6e1` con il seme 0 del GA): stati up/down, con
  raffiche alternate a lunghe pause quiete, e uno spettro che scende da 0,003 in su.
  v4 = v3.
- **Casi di confine** (v4 0,2–0,55): `7f45e0ff6f` è piatta fino a 0,03 e poi scende,
  cioè un ginocchio, quindi la penalità è giusta. `82dd672a2d` e `c97c364bfe` seme 3
  invece hanno stati up/down chiari, ma solo 2–3 passaggi in 3.500 cicli, e la stima a
  bassissima frequenza è rumorosa.

## Limiti

- **Durata dei run**: con 3.500 cicli utili la decade bassa (0,003–0,03) contiene una
  ventina di punti di uno spettro stimato su 5 segmenti. Per le reti con stati up/down
  lenti β_basso è rumoroso e il punteggio può oscillare tra 0,3 e 1. Run più lunghi
  (8.000–10.000 cicli, ~10 s a 16³ sull'M1) renderebbero la misura molto più stabile.
- Un ritmo sotto ~0,03 cicli⁻¹ si confonde con il fondo (vedi sintetici).
- La fitness resta **saturata a 1** per le reti buone: il GA non distingue tra di loro.
  Un modo per distinguerle è la valutazione su più semi (primo dei prossimi passi).

## Prossimi passi

1. Usare `eegscore4.py` nel prossimo GA, con **valutazione su 3–4 semi** e run più
   lunghi (ora sono economici sull'M1).
2. Valutare se allungare il transitorio o la finestra di misura per gli stati up/down.

## File

- `eegscore4.py`: la fitness v4.
- `sintetici.py`, `sintetici.json`, `sintetici.png`: calibrazione.
- `rigenera.py`, `tracce.npz`: tracce del giro 4 rigenerate.
- `rivaluta.py`, `rivalutazione.jsonl`: confronto v3/v4 sulle reti vere.
- `spettri.py`, `spettri.png`: spettri e tracce dei casi chiave.
