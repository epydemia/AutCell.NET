# Sweep a griglia, 2 dicembre 2026

Versione: `f92ff76` (branch `claude/keen-fermi-6c1ri5`), backend NumPy, Raspberry Pi 4; misure in `sweep.py`. *(Indicata a posteriori: è l'ultimo commit che ha modificato il pacchetto `autcell` prima dei run.)*

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi in parallelo da 1 thread.

Prima esplorazione sistematica dei parametri neuronali, per cercare una
configurazione **viva, al bordo del caos e con un'attività simile a un EEG**,
candidata per esperimenti di apprendimento.

## Impostazione

- Rete 16×16×16 (4.096 neuroni), 1 livello, bordi periodici; tutti gli altri
  parametri come `configs/default.toml` (solo Hebb, dimenticanza 0,5, seme 0).
- 120 configurazioni, tutte le combinazioni di:

  | parametro | valori |
  |---|---|
  | `neuron.gain` | 1, 2, 3, 4, 6 |
  | `neuron.slope` | 2,5, 4, 6, 8 |
  | frazione inibitoria (`init.excitatory_inhibitory`) | 46% (7/6, l'originale), 55%, 65% |
  | `neuron.refractory` | 3, 8 |

- Per ogni configurazione: 1.500 cicli di transitorio, poi 1.000 cicli con una
  copia gemella perturbata (ε = 10⁻⁴) per l'esponente di Lyapunov massimo
  (metodo di Benettin su attività, soglie e pesi, come `autcell lyapunov`).
- **Interruzione anticipata**: dal ciclo 300, ogni 50 cicli, se negli ultimi
  200 l'attività media è < 0,1%, oppure la variabilità relativa è < 10⁻⁴,
  oppure i neuroni vivi sono < 1%, la rete è dichiarata congelata e si passa
  oltre (circa 10 s invece di circa 130 s). Le prime 5 configurazioni sono state
  eseguite per intero prima che il criterio esistesse.
- Misure sull'attività globale (dopo i primi 500 cicli): media, variabilità
  (CV), pendenza β dello spettro tra 0,005 e 0,2 cicli⁻¹, rapporto picco/mediana
  dello spettro, frequenza del picco, tempo di autocorrelazione.
- Raspberry Pi 4 Model B (CPU), 4 processi in parallelo, circa 50 minuti in tutto.
- File: `sweep.py` (lo script), `risultati.jsonl` (una riga per
  configurazione), `mappa_lyapunov.png`, `reti_vive.png`.

![mappa](mappa_lyapunov.png)

## Risultati

**110 reti su 120 si congelano.** Non è un'attività spenta: ogni neurone si
ferma esattamente al valore che la soglia omeostatica impone, `0,9 / refrattario`
(0,30 con refrattario 3 e 0,11 con refrattario 8). È un punto fisso stabile, senza
dinamica.

**Le 10 reti vive**, ordinate per λ:

| guadagno | pendenza | inibizione | λ | attività | CV | picco | regime |
|---|---|---|---|---|---|---|---|
| 4 | 2,5 | 65% | −0,007 | 26% | 0,007 | — | quasi ferma, deriva lenta |
| 6 | 4 | 65% | −0,007 | 27% | 0,007 | — | quasi ferma, deriva lenta |
| 6 | 4 | 55% | −0,002 | 29% | 0,010 | ~10 cicli | oscillazione quasi periodica |
| 4 | 2,5 | 55% | −0,001 | 29% | 0,015 | ~10 cicli | oscillazione quasi periodica |
| 3 | 2,5 | 46% | +0,001 | 30% | 0,023 | ~10 cicli | ciclo limite, quasi sinusoidale |
| 6 | 2,5 | 65% | +0,069 | 24% | 0,021 | ~5 cicli | debolmente caotica |
| 4 | 2,5 | 46% | +0,097 | 32% | 0,062 | ~10 cicli | caotica |
| 6 | 4 | 46% | +0,127 | 31% | 0,059 | ~10 cicli | caotica |
| 6 | 2,5 | 55% | +0,174 | 29% | 0,048 | ~10 cicli | caotica, spettro largo |
| 6 | 2,5 | 46% | +0,396 | 35% | 0,093 | ~10 cicli | molto caotica (configurazione originale) |

Nessuna rete viva ha neuroni morti per apoptosi.

### Cosa si impara

1. **Servono sigmoide ripida e refrattario breve.** Con refrattario 8 si congelano
   tutte e 60; con refrattario 3 sopravvivono solo pendenza 2,5 e (a guadagno 6)
   pendenza 4.
2. **Conta il rapporto guadagno/pendenza, non i due valori separati.** Guadagno 4 con
   pendenza 2,5 (rapporto 1,6) e guadagno 6 con pendenza 4 (1,5) danno la stessa
   sequenza al variare dell'inibizione. Ipotesi: la soglia adattiva riscala da sola
   il livello di `net`, quindi resta solo la ripidità effettiva. Va verificato.
3. **L'inibizione è la manopola del caos.** A rapporto guadagno/pendenza fisso
   (circa 1,5–1,6): 46% caotica, 55% al bordo, 65% ordinata o quasi ferma.
4. **Il ritmo di circa 10 cicli** (picco a 0,093–0,100 cicli⁻¹, con armoniche a
   0,2 e 0,3) c'è in quasi tutte le reti vive. Non viene dai ritardi (1 ciclo) né
   dal singolo neurone: un neurone isolato con ingresso costante si assesta senza
   oscillare. Ipotesi: oscillazione collettiva attività → soglia adattiva →
   inibizione. Con il 65% di inibizione a guadagno 6 il picco passa a circa 5
   cicli, quindi il ritmo dipende dal bilancio E/I. Se un ciclo vale un ritardo
   sinaptico (2–5 ms), 10 cicli sono 20–50 Hz, cioè banda beta/gamma.
5. **Attenzione: λ ≈ 0 qui non significa "criticità ricca".** Le tre reti con λ
   vicino a 0 sono oscillazioni quasi periodiche o un ciclo limite, che ha λ = 0
   per definizione. Le reti con lo spettro più largo, più simile a un EEG, sono
   quelle **debolmente caotiche** (λ tra +0,07 e +0,17). Le due con inibizione 65%
   e λ = −0,007 negli ultimi cicli sono piatte: probabilmente si congelano più
   lentamente e il criterio non le ha fermate in tempo.
6. La configurazione originale (guadagno 6, pendenza 2,5, inibizione 46%) è la più
   caotica (λ = +0,40 su 16³; +0,15 era la stima precedente su 32³ con un altro
   transitorio).

![reti vive](reti_vive.png)

## Limiti

- Un solo seme e una sola dimensione (16³): le soglie tra i regimi possono
  spostarsi con la dimensione della rete.
- Hebb sempre attivo, Kandel e retrodiffusione mai provati, sempre 1 livello.
- 1.500 cicli di transitorio non bastano per le reti che derivano lentamente:
  soglia media e pesi a volte salgono ancora alla fine.
- La "somiglianza con un EEG" è giudicata solo dallo spettro dell'attività globale.

## Prossimi passi

- **Sweep evolutivo**: partire dalle reti vive come prima generazione, incrociare i
  parametri (ogni gene da uno dei due genitori o la media) con piccole mutazioni
  casuali e qualche individuo casuale nuovo per generazione. Estendere il genoma a
  pesi iniziali, dimenticanza di Hebb, livelli, regole di plasticità.
- Definire la fitness: rete viva e non congelata, λ debolmente positivo, spettro
  largo (bassa dominanza del picco, pendenza 1/f), e in prospettiva una misura
  diretta di apprendimento (memory capacity con ingresso e readout lineare).
- Verificare l'ipotesi sul ritmo: il periodo deve cambiare con il refrattario
  (2–2,5 e 4–5) a parità del resto.
- Rendere più severo il criterio di congelamento (finestra più lunga o pendenza
  della deriva).
