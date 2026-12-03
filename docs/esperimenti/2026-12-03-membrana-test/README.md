# Primo test della membrana con memoria, 3 dicembre 2026

Versione: `812fc37` (branch `claude/membrana`), backend NumPy, Raspberry Pi 4, fitness `eegscore3.py` (nella cartella del giro 3). *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Prima prova della [membrana con memoria](../../membrana.md) (`neuron.membrane_alpha`)
sulle reti della [baseline](../README.md), 16³, 4.000 cicli, fitness v3, λ con il
metodo corretto esteso al potenziale `V`.

## 1. Parametri della baseline, solo α variato (`alpha_test.py`)

Reti A (guadagno 6, pendenza 3,27, inibizione 65%, refrattario 2,61) e B (guadagno 3,57,
pendenza 2,67, inibizione 42%, refrattario 4,92), più A con soglia additiva.

| α | A | B | A additiva |
|---|---|---|---|
| 1 (controllo) | 0,550 (λ +0,16, β −1,26) | 0,531 (λ +0,22, β −1,61) | 0 (74% di potenza sopra 0,3 cicli⁻¹: alternanza) |
| 0,5 | 0,081: oscillazione quasi pura, λ ≈ 0 | 0,023: idem | — |
| 0,3 / 0,2 / 0,1 / 0,05 | congelata | congelata | congelata (0,3 e 0,1) |

Il controllo con α = 1 riproduce la baseline. λ è un po' più alto che nel giro 3 perché
la distanza nel metodo dei gemelli include ora anche `V`.

Con i parametri della baseline **la membrana spegne la dinamica**: filtra il veloce come
previsto (nella variante additiva la potenza sopra 0,3 cicli⁻¹ passa da 74% a 0), ma il
caos di quelle reti nasceva dalla risposta istantanea. Un neurone più lento ha un
guadagno effettivo più basso alle frequenze del ritmo e l'anello di retroazione si
smorza.

![baseline](alpha_baseline.png)

## 2. Più guadagno (`alpha_gain.py`)

Ipotesi: per compensare il filtro serve più guadagno. Stesse reti con guadagno ×2 e ×4.

| rete | α | fitness | EEG | λ | β | note |
|---|---|---|---|---|---|---|
| A, guadagno 12 | 0,5 | **0,736** | 0,74 | +0,17 | **+0,61** | prima rete con β > 0 senza artefatti e caos nel range |
| A, guadagno 24 | 0,5 | 0,090 | **0,97** | +0,35 | **+1,14** | spettro da EEG, ma caos un po' troppo forte |
| B, guadagno 7,1 | 0,5 | 0,001 | 0,53 | +0,45 | −0,82 | troppo caotica |
| B, guadagno 14,3 | 0,5 | 0,000 | 0,54 | +0,76 | −0,34 | troppo caotica |
| A, guadagno 12 | 0,2 | 0,550 | 0,55 | +0,04 | +3,30 | troppo ripido |
| A, guadagno 24 | 0,2 | 0,670 | 0,67 | +0,06 | +2,56 | pause quiete e raffiche; troppo ripido |
| B, guadagno 7,1 | 0,2 | 0 | 0 | −0,02 | | congelata |
| B, guadagno 14,3 | 0,2 | 0,001 | 0,83 | +0,47 | +0,74 | oscillazione che cresce, non stazionaria |

Verifiche (lezione della baseline: guardare sempre le tracce):
- gli spettri a α = 0,5 scendono davvero lungo la retta 1/f, con un picco sopra e la coda
  veloce che cala; nessuna alternanza (`alpha05_guadagno.png`);
- all'inizio l'attività sale lentamente per ~1.000 cicli. Ricalcolando senza i primi
  1.500 cicli, la A a guadagno 24 e α 0,5 ha ancora β = +1,04 ed EEG 0,98; la A a
  guadagno 12 β = +0,42 ed EEG 0,61;
- a α = 0,2 la A a guadagno 24 mostra **pause quiete interrotte da raffiche**, che
  ricordano gli stati up/down della corteccia nel sonno a onde lente; lo spettro è però
  troppo ripido (β ≈ 2,5). Il "picco" a 0,5 cicli⁻¹ è un piccolo rialzo dello spettro
  all'estremo, non un'alternanza (potenza sopra 0,3 cicli⁻¹ ≈ 0)
  (`alpha02_guadagno.png`).

![alpha 0,5](alpha05_guadagno.png)

![alpha 0,2](alpha02_guadagno.png)

## Conclusioni

1. **La membrana regola la pendenza dello spettro**: α = 1 → β ≈ −1,3; α = 0,5 →
   β 0,6–1,1 (da EEG); α = 0,2 → β 2,5–3 (troppo ripido). Il valore giusto è circa
   α 0,3–0,5, cioè `τ_m` di 2–3 cicli, nel range biologico stimato in
   [`membrana.md`](../../membrana.md).
2. **Serve più guadagno** per restare al bordo del caos: il filtro della membrana riduce
   il guadagno effettivo dell'anello di retroazione.
3. Il tetto di 0,55 della baseline è superato: 0,736 con caos nel range, e uno spettro da
   0,97 appena fuori dal range del caos.

Prossimo passo: giro evolutivo con α come gene, per trovare il compromesso tra guadagno,
α e caos.
