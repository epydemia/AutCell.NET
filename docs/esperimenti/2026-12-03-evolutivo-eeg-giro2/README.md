# Sweep evolutivo, giro 2 (fitness ricalibrata e vincolo sul caos), 2–3 dicembre 2026

Versione: `f92ff76` (branch `claude/keen-fermi-6c1ri5`), backend NumPy, Raspberry Pi 4, fitness `eegscore2.py`. *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Seguito di [`../2026-12-02-evolutivo-eeg`](../2026-12-02-evolutivo-eeg/README.md), dove
la fitness era stata "aggirata": spettri quasi bianchi e reti fortemente caotiche
(λ ≈ +3).

## Cosa cambia rispetto al giro 1

- **Fitness ricalibrata** (`eegscore2.py`) su segnali sintetici "da EEG": rumore 1/f^β
  con β 1–2, più un ritmo a 0,08 cicli⁻¹ con inviluppo variabile. Su quei segnali le
  misure valgono β 1–2, picco 1,3–3,6 log10, entropia 0,33–0,86, burst 0,5–0,8. Il
  rumore bianco dà β ≈ 0, entropia 0,99, picco 0,5, burst 0,53: con la vecchia
  fitness superava 3 voci su 4.

  Nuovi obiettivi e pesi:

  | voce | obiettivo | peso |
  |---|---|---|
  | β | 1–2 | 45% |
  | picco | 1,2–3 | 25% |
  | entropia | 0,45–0,85 | 15% |
  | burst | 0,55–0,8 | 15% |

  Un EEG sintetico ottiene 1, il rumore bianco circa 0,3.
- **Vincolo sul caos**: la fitness EEG è moltiplicata per un fattore che vale 1 per
  λ tra 0 e 0,2 e cala come una gaussiana (larghezza 0,1) fuori. λ è calcolato con il
  metodo corretto, che rinormalizza anche `conc` e riallinea i contatori: 400 cicli
  gemelli dopo la misura.
- 4.000 cicli per individuo invece di 2.500; `hebb.rate` fino a 0,2, `refractory` da
  1,1.
- Generazione 0: 6 reti dello sweep a griglia (le più vicine a λ = 0,1), i 4 migliori
  del giro 1 e 2 casuali.
- 8 generazioni da 12, circa 2 ore e 20 minuti su Raspberry Pi 4. Le reti in modalità
  frequenza richiedono circa 7 minuti l'una, quelle in ampiezza circa 2,5.

## Risultati del giro 2

- Il vincolo funziona: i 4 campioni del giro 1 (fitness EEG 0,29–0,49) e gli
  individui casuali in modalità frequenza hanno λ tra 2 e 4 e prendono 0.
- **Stagnazione**: il migliore arriva a 0,550 nella generazione 1 e non si muove più
  fino alla 7. La popolazione converge su due famiglie con lo stesso punteggio:
  - guadagno 6, pendenza 3,3, inibizione 65%, refrattario 2,6 (λ +0,12);
  - guadagno 3,6, pendenza 2,2–2,7, inibizione 42%, refrattario 4,3–4,9 (λ +0,12…+0,15).
- **β resta sempre negativo** (da −0,8 a −1,9). Il termine β, che vale il 45%, è
  quasi a zero per tutti, quindi il tetto pratico è circa 0,55. Le altre tre voci sono
  già soddisfatte.

## Test mirato: cosa genera le fluttuazioni lente?

Ipotesi: la soglia **moltiplicativa** è omeostatica e porta l'attività media di ogni
neurone a `0,9 / refrattario` con costante di tempo `refrattario`. È un termostato
rapido che schiaccia le fluttuazioni lente. Sulla migliore del giro 2 (guadagno 6,
pendenza 3,27, inibizione 65%, refrattario 2,61), 4.000 cicli
(`test_lento.py`, `test_lento.jsonl`):

| variante | fitness | EEG | λ | β | picco | entropia | attività |
|---|---|---|---|---|---|---|---|
| base (moltiplicativa) | 0,529 | 0,53 | +0,122 | −1,35 | 1,76 | 0,78 | 25% |
| **additiva** | 0,471 | 0,47 | +0,074 | **+0,02** | 1,38 | 0,90 | 22% |
| **additiva, passo 0,5** | 0,489 | 0,49 | +0,063 | **+0,06** | 1,12 | 0,93 | 22% |
| additiva, refrattario 10 | 0,481 | 0,48 | +0,052 | −0,60 | 1,22 | 0,92 | 22% |
| 2 livelli | 0,001 | 0,00 | −0,007 | −2,16 | 9,97 | 0,20 | 16% |
| 2 livelli + additiva | 0,006 | 0,01 | −0,011 | −2,60 | 9,73 | 0,21 | 16% |
| refrattario 6, pendenza 1,5 | congelata al ciclo 1.450 | | | | | | |
| additiva, refrattario 12, pendenza 1,5 | 0,091 | 0,41 | +0,322 | −0,59 | 0,90 | 0,96 | 18% |

- **La soglia additiva sblocca β** (da −1,35 a circa 0) e tiene il caos debole (λ
  intorno a 0,06). Sembrava il meccanismo che mancava.
  - **Correzione (giro 3)**: con le varianti additive il 67–71% della potenza è sopra
    0,3 cicli⁻¹, cioè l'attività alterna ciclo per ciclo (periodo circa 2). La banda
    del fit (fino a 0,3) non lo vedeva. Con la fitness v3, che toglie il trend e
    penalizza la potenza sopra 0,3, queste varianti prendono 0. Il β "sbloccato" era
    quindi in buona parte un artefatto.
- Con 2 livelli la rete diventa un'oscillazione quasi perfetta (picco circa 10 unità
  log10): pessimo per l'obiettivo EEG.
- **Cautele**: con la soglia additiva le fluttuazioni sono piccolissime (±0,3% di
  attività). Una parte della potenza lenta potrebbe essere deriva non stazionaria
  (soglie e pesi che si assestano), non vero 1/f. Va verificato con run più lunghi o
  togliendo il trend. Inoltre lo spettro sopra 0,03 cicli⁻¹ resta piatto.
- Sensibilità: la variante "base" dà 0,529 contro 0,550 nel giro 2. Le differenze
  sono negli arrotondamenti dei parametri (inibizione 0,65 contro 0,6499…), segno di
  dinamica caotica e di un punteggio con rumore di qualche centesimo.

![test](test_lento.png)

## Prossimo passo

Giro 3: stesso algoritmo, con i geni `threshold_rule` (moltiplicativa/additiva) e
`threshold_step` (0,02–2, scala log). Si parte dalle 5 migliori del giro 2, ciascuna in
versione moltiplicativa e additiva, più 2 casuali.
