# Esperimento 31, "due popolazioni" (bRain, fase B), 8 dicembre 2026

Versione: `9b73997` (branch `claude/brain-fase-b`). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 97 run in 2 ore e 24 minuti (06:40–09:04). Versione e
hardware sono in ogni riga di `popolazioni/popolazioni.jsonl`.

## Perché

Il GA con i ritardi (prove 29–30) ha trovato due famiglie che si dividono il lavoro:

- la **breve** (`feb3ad04b4`: guadagno 3,88, inibizione 0,58, α 0,36–1, η 0,64, J 4 M 2)
  ha la memoria breve migliore (S v2 0,90, C2 181) ma perde il ritmo nel silenzio (0,45);
- la **lunga** (`52d21b97b9`: guadagno 6,43, inibizione 0,50, α 0,039–0,49, η 0,58, J 4
  M 5) tiene la memoria lunga (L 0,94) ma ha S v2 0,66.

Nessuna rete del GA aveva S2 e L sopra 0,8 insieme. Nel cervello convivono circuiti con
costanti di tempo diverse. Qui si mettono le due reti nello stesso cubo e si guarda se un
unico lettore prende il meglio di entrambe. È il terzo punto della fase B del
[piano](../../proposte/2026-12-05-piano.md): "due popolazioni nello stesso cubo".

## Impostazione

- **Modello**: nuovo `Simulation.gain_map` e `Simulation.th_rate_map`, cioè guadagno ed
  η della soglia per neurone (backend NumPy e Numba; MLX li rifiuta). Valgono `None` per
  default, e allora il modello è identico a prima. Test in `tests/test_neuron_maps.py`.
  Suite completa: 144 passati, 32 saltati.
- **Rete mista** (`popolazioni.py`, classe `Mista`): configurazione della rete lunga
  (16³, J 4 M 5). Nei neuroni della popolazione veloce:
  - guadagno e η della breve;
  - α estratto log-uniforme in 0,36–1;
  - frazione inibitoria 0,58 (segno per neurone presinaptico, principio di Dale come in
    `init_state`; i segni di tutti i neuroni vengono riestratti con la frazione della
    loro popolazione);
  - 3 delle 5 connessioni lontane entranti azzerate, che con Hebb restano a 0. Restano le
    stesse 2 della breve;
  - corrente d'ingresso proporzionale al guadagno del neurone (ampiezza C_IN · guadagno),
    come nelle reti pure.
- **Varianti**:
  - mista 25, 50 e 75: il 25, 50 o 75% dei neuroni veloci, sparsi a caso;
  - moduli 50: le due metà del cubo lungo x, cioè due lastre 8 × 16 × 16. Con i bordi
    periodici le superfici di contatto sono due.
- **Batteria** come la prova 29 (S v2 + L, 1.000 neuroni letti scelti a caso fra tutti),
  semi 0–5. Le reti pure hanno già gli stessi run nelle prove 29 (semi 0–1) e 30 (semi
  2–5). Nella tabella c'è anche la baseline 4 dalle stesse prove.
- **Controllo**: la rete lunga pura (seme 0, ritmo60) rifatta con il codice nuovo deve dare
  lo stesso numero della prova 29.

## Risultati

![sintesi](popolazioni_sintesi.png)

Tabella completa, con i valori per seme, in [`risultati.txt`](risultati.txt).

| rete | (S v2 + L)/2 | seme peggiore | S v2 | L | accumulo | mem. lavoro | ritmo | MC300 | C2 | NARMA | picco |
|---|---|---|---|---|---|---|---|---|---|---|---|
| veloce pura (breve) | 0,803 | 0,776 | **0,90** | 0,71 | 0,84 | 0,83 | 0,45 | 57,8 | **181** | **0,17** | 0,05 |
| lenta pura (lunga) | 0,799 | 0,742 | 0,66 | **0,94** | 0,92 | 0,93 | 0,96 | 51,2 | 86 | 0,29 | **0,82** |
| mista 25 | 0,847 | **0,825** | 0,75 | **0,94** | 0,91 | **0,95** | **0,97** | 53,4 | 124 | 0,25 | 0,09 |
| mista 50 | 0,842 | 0,815 | 0,81 | 0,87 | 0,90 | 0,92 | 0,79 | 55,0 | 148 | 0,22 | 0,05 |
| mista 75 | 0,837 | 0,807 | 0,86 | 0,81 | 0,88 | 0,89 | 0,65 | 56,8 | 167 | 0,19 | 0,04 |
| **moduli 50** | **0,856** | 0,821 | 0,85 | 0,86 | 0,90 | 0,87 | 0,82 | **57,9** | 157 | 0,20 | 0,09 |
| baseline 4 (α J 2) | 0,748 | 0,709 | 0,62 | 0,88 | 0,86 | 0,91 | 0,87 | 37,2 | 100 | 0,26 | 0,63 |

Medie sui 6 semi. "Picco" è la quota massima della potenza in una riga spettrale, sulle
tracce dei neuroni senza ingresso nei compiti base e memoria, su tutti i semi.

**Controllo**: la rete lunga pura rifatta dà R_off 0,9788786241782196, identico alla prova
29: il codice nuovo non cambia le reti pure. Nessun neurone letto fermo o morto. Nessuna
deriva: in 97 tracce la media delle due metà differisce meno di 0,5 deviazioni standard.

![tracce](popolazioni_tracce.png)

**1. Le due popolazioni si sommano.** Ogni rete mista batte entrambe le reti pure: +0,04–0,05
in media, e anche il seme peggiore di ogni mista (0,807–0,825) supera la media delle pure.
Su 5 semi su 6 tutte le miste superano la migliore rete pura dello stesso seme.
L'eccezione è la mista 75 sul seme 3: 0,807 contro 0,825 della breve. Con un quarto di
neuroni veloci la memoria breve sale da 0,66 a 0,75 (C2 86 → 124), e quella lunga resta
quella della rete lenta (L 0,94, memoria di lavoro 0,95, ritmo 0,97). Fra le reti valutate dal GA
nessuna con L ≥ 0,94 aveva S2 sopra 0,7.

**2. La frazione veloce è una manopola.** Da 25 a 75% di neuroni veloci S2 sale (0,75 →
0,81 → 0,86) e L scende (0,94 → 0,87 → 0,81), quasi in linea retta: il ritmo nel silenzio
è la parte di L che si perde per prima (0,97 → 0,65). Il punteggio medio cambia poco
(0,847 → 0,837): la miscela sposta il compromesso senza pagarlo.

**3. Moduli meglio che impasto.** A parità di quota (50%) due metà separate danno più
memoria breve (S2 0,85 contro 0,81, MC300 57,9 contro 55,0) con L quasi uguale (0,86 contro
0,87). Le due popolazioni si disturbano meno se stanno ciascuna nel suo "territorio". Il
prezzo è un seme con memoria di lavoro più bassa (0,71 sul seme 2).

**4. La miscela spegne le oscillazioni.** La rete lenta pura sul seme 5 ha la riga di
periodo 42 cicli già vista nella prova 30, con l'82% della potenza. Nelle reti miste la
riga più forte non supera il 9% della potenza, su tutti i semi: lo spettro è largo. La
popolazione veloce, che da sola non oscilla, smorza il ritmo collettivo di quella lenta.

**5. EEG.** 0,00 in tutti i run delle reti miste. Il valore più alto della tabella (0,57)
è l'oscillazione della lenta pura sul seme 5: una riga, non un fondo 1/f.

## Conseguenze

- Le due popolazioni sono il quarto passo vero dopo l'α eterogeneo, i ritardi J 2 e il GA
  con i ritardi: **0,856 a 16³** contro 0,80 delle migliori reti pure. La candidata per
  la baseline 5 è una rete a due popolazioni, non una delle reti pure del GA.
- Da provare:
  - **moduli con il 25% di neuroni veloci**: la mista 25 ha il seme peggiore più alto, i
    moduli la media più alta;
  - **la scala**: le due migliori a 32³;
  - **un GA sui due insiemi di geni più la frazione** e la forma dei moduli. Qui le due
    popolazioni sono state ottimizzate ciascuna da sola, non per stare insieme.
- Un'idea da verificare: il lettore usa le due popolazioni per cose diverse? Basta
  rifare la regressione con i soli neuroni di una popolazione.

## Rigenerare

```
python popolazioni.py popolazioni 3   # 97 run, ~2,5 ore sul Pi a 3 processi (riprende da sola)
python grafici.py > risultati.txt     # legge anche i run delle reti pure nelle prove 29 e 30
```
