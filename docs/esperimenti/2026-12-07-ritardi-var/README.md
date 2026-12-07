# Esperimento 27, "ritardi eterogenei" (bRain, quinto passo), 7 dicembre 2026

Versione: `84d597b` per la prova principale, `257c3bf` per la conferma (branch `claude/brain-ritardi-var`; opzione nuova `grid.delay_jitter`,
[`model.md`](../../model.md) §2, 10 test). Backend Numba, EEG v4 solo come misura. I
riferimenti M0 e M4 vengono dalla prova 26 (`7a4ac7d`/`153f88d`, stesso motore, stessi
semi, stessi compiti e stessi generatori casuali dei compiti).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 144 run in 3 ore e 55 minuti (00:29–04:24). Versione
e hardware sono in ogni riga di `ritardi_var/ritardi_var.jsonl`.

## Perché

La prova 26 ha mostrato che le connessioni lontane con ritardo peggiorano l'ordine ma
alzano molto la memoria breve, e che a contare è il **ritardo**, non le sinapsi in più
(con ritardo 1 nessun guadagno). Il punto 5 del piano prevedeva ritardi eterogenei, uno
per sinapsi: se il ritardo è l'ingrediente, ritardi diversi sulle sinapsi locali
potrebbero dare la stessa memoria breve **senza** le sinapsi lontane, e quindi senza
mescolare le tracce dei neuroni (la causa probabile del calo della memoria lunga).

## Impostazione

- **Ritardi eterogenei** (`grid.delay_jitter = J`, `delay_seed`): ogni sinapsi ha un
  ritardo pari a quello di base più un intero casuale fra 0 e J, fisso per tutta la run.
  Con 1 livello il ritardo di base è 1, quindi J 2 dà ritardi di 1–3 cicli e J 4 di 1–5.
  Pesi e vicini identici a J 0.
- **Condizioni**: J 2 e J 4 da sole, e con M 4 connessioni lontane (la condizione della
  prova 26 che teneva pari il punteggio complessivo nella rete α). Riferimenti M0 e M4
  della prova 26. Conferma a 32³ non fatta: le connessioni lontane non aiutavano l'ordine.
- **Reti, semi e compiti**: come la prova 26 (α 0,1–1 e prestazioni η 0,5 a 16³, 3 semi;
  ordine, terzo ordine, batteria).

## Risultati

![sintesi](ritardi_var_sintesi.png)

Tabella completa (con i valori per seme) in [`risultati.txt`](risultati.txt).

**Batteria** (S = compiti brevi; L = accumulo, memoria di lavoro riscalata, ritmo P 60):

| rete | cond | S | MC | QC / XC | NARMA | memoria 400–700 | ritmo P 60 | L | (S+L)/2 | per seme |
|---|---|---|---|---|---|---|---|---|---|---|
| α 0,1–1 | M0 (prova 26) | 0,63 | 17,6 | 7,2 / 7,0 | 0,38 | **0,93** | 0,92 | **0,90** | 0,76 | 0,79 0,77 0,73 |
| | J2 | 0,80 | 27,0 | 9,5 / 8,9 | 0,32 | 0,87 | 0,93 | 0,89 | **0,84** | 0,87 0,84 0,81 |
| | J4 | 0,83 | 35,6 | 10,3 / 9,5 | 0,31 | 0,79 | 0,91 | 0,84 | **0,84** | 0,83 0,79 0,89 |
| | M4 (prova 26) | 0,78 | 23,3 | | | 0,59 | 0,77 | 0,74 | 0,76 | 0,82 0,78 0,67 |
| | M4 J2 | **0,85** | 33,0 | 10,5 / 9,7 | 0,28 | 0,73 | 0,97 | 0,85 | **0,85** | 0,82 0,88 0,85 |
| | M4 J4 | 0,79 | **38,2** | | | 0,65 | **1,00** | 0,83 | 0,81 | 0,68 0,89 0,86 |
| prestazioni η 0,5 | M0 (prova 26) | 0,88 | 28,8 | | | **0,64** | 0,25 | **0,53** | **0,71** | |
| | J2 | 0,91 | 47,6 | | | 0,37 | 0,30 | 0,45 | 0,68 | |
| | J4 | 0,91 | **49,7** | | | 0,31 | 0,30 | 0,38 | 0,65 | |
| | M4 (prova 26) | **0,92** | 41,2 | | | 0,41 | 0,34 | 0,46 | 0,69 | |
| | M4 J2 | 0,90 | 49,0 | | | 0,30 | 0,25 | 0,33 | 0,61 | |
| | M4 J4 | 0,88 | **49,8** | | | 0,28 | 0,35 | 0,33 | 0,61 | |

QC, XC e NARMA solo dove servono al confronto (tutti i valori in `ritardi_var.jsonl`).

**Ordine e terzo ordine** (caso 0,25 e 0,5):

| rete | cond | ordine | pos 1 / 2 / 3 / 4 | pos 2–3 | terzo100 |
|---|---|---|---|---|---|
| α 0,1–1 | M0 (prova 26) | **0,60** | 0,77 / 0,39 / 0,41 / 0,81 | **0,40** | **0,98** |
| | J2 | 0,58 | 0,74 / 0,37 / 0,41 / 0,79 | 0,39 | 0,97 |
| | J4 | 0,55 | 0,71 / 0,35 / 0,38 / 0,76 | 0,37 | 0,96 |
| | M4 J2 | 0,51 | 0,64 / 0,33 / 0,38 / 0,70 | 0,36 | 0,92 |
| | M4 J4 | 0,52 | 0,63 / 0,37 / 0,38 / 0,69 | 0,38 | 0,91 |
| prestazioni η 0,5 | M0 (prova 26) | **0,51** | 0,71 / 0,29 / 0,28 / 0,76 | 0,28 | **0,95** |
| | J2 | 0,44 | 0,58 / 0,28 / 0,27 / 0,62 | 0,27 | 0,80 |
| | J4 | 0,41 | 0,51 / 0,28 / 0,27 / 0,55 | 0,28 | 0,71 |
| | M4 J2 | 0,39 | 0,49 / 0,27 / 0,27 / 0,54 | 0,27 | 0,71 |
| | M4 J4 | 0,38 | 0,46 / 0,27 / 0,27 / 0,50 | 0,27 | 0,66 |

Controlli: ordine 0,24–0,25, terzo ordine 0,43–0,46, memoria di lavoro 0,24–0,31, come
atteso. Nessun neurone letto fermo, nessun neurone morto.

![tracce](ritardi_var_tracce.png)

Le tracce (seme 0, ultimi 5.000 cicli) non hanno derive né rampe: media identica nelle due
metà di ogni run. Una cosa nuova nella rete α: con J 4 compare un'**oscillazione
collettiva** di periodo ~16 cicli (riga a ~0,06 cicli⁻¹ nello spettro), più ampia con M 4
J 4 (~2,5% dell'attività media, anche nella memoria di lavoro, dove i simboli sono rari).
Sui semi 0–2 la rete α senza ritardi eterogenei non oscillava (ma vedi la conferma: sui semi 3 e 5 sì, con periodo 10).
È un ritmo regolare, con una riga stretta, non un fondo da EEG.

**1. I ritardi eterogenei attenuano il conflitto breve/lungo nella rete α.** Con J 2 la
memoria breve sale da 17,6 a 27 e i compiti brevi da 0,63 a 0,80, mentre la memoria
lunga resta quasi intatta (0,93 → 0,87) e il ritmo nel silenzio pure (0,92 → 0,93).
Il punteggio complessivo sale da 0,76 a **0,84**, e su **tutti e 3 i semi** (0,87 / 0,84 /
0,81 contro 0,79 / 0,77 / 0,73). Con M 4 J 2 arriva a **0,85** (0,82 / 0,88 / 0,85). È il
valore più alto mai misurato sulla batteria completa, anche più della α 0,1–1 a 32³
(0,81), con una rete 8 volte più piccola. Migliorano anche QC, XC e NARMA (0,38 → 0,28–0,32).

**2. Rispetto alle connessioni lontane, i ritardi locali costano meno.** A parità di
memoria breve (MC 23–27), M 4 fa cadere la memoria lunga a 0,59, J 2 la tiene a 0,87:
conferma l'ipotesi che sia il mescolamento tra neuroni lontani, non il ritardo, a
cancellare le tracce lunghe. J 4 e M 4 J 4 spingono la MC più in alto (36–38) ma iniziano
a pagare sulla memoria lunga (0,65–0,79).

**3. Nella rete delle prestazioni no.** La MC arriva al tetto della misura (47–50) già con
J 2, ma la memoria lunga crolla (0,64 → 0,31–0,37) e l'ordine e il terzo ordine calano:
(S+L)/2 scende da 0,71 a 0,61–0,68. Questa rete ha già la memoria breve al massimo; i
ritardi in più le tolgono l'unica memoria lunga che aveva.

**4. L'ordine non migliora.** Posizioni 2–3 a 0,36–0,39 nella rete α (0,40 senza ritardi
eterogenei), 0,27–0,28 nella rete delle prestazioni. Ritardi di 1–5 cicli non bastano a
tenere l'ordine di simboli che arrivano ogni 10 cicli e vanno ricordati per centinaia.

**5. EEG.** Sopra 0,5 solo nei run d'ordine della rete α (10 run nuovi, ampiezza ≤ 1,3%, picchi a
0,03–0,1 cicli⁻¹). Media sulla rete α 0,10–0,14, contro 0,07 senza ritardi eterogenei: un
poco più alta, per l'oscillazione di periodo 16. Nessun fondo 1/f.

## Conferma (7 dicembre, 04:40–06:37)

Versione: `257c3bf` (la run è partita con `a9dd936` più la modifica non ancora committata
che è diventata `257c3bf`: modalità `R27_CONF` e lato della rete impostato in ogni job;
nel jsonl compare `a9dd936`). Stesso hardware, 3 processi × 1 thread; 52 run in 2 ore.

Per la lezione della prova 21, un vincitore su 3 semi va confermato prima di adottarlo.
Sola batteria, rete α 0,1–1: M0, J2 e M4 J2 sui **semi nuovi 3–5** a 16³; M0 e J2 a
**32³**, semi 0–1. Un primo tentativo di prova aveva mostrato che il compito base non
impostava il lato (girava sempre a 16³): corretto prima di lanciare, e i tempi lo
confermano (base 391–627 s a 32³ contro 63–105 s a 16³). Le prove 26 e 27 non ne sono
toccate (tutte a 16³, tempi coerenti).

![conferma](conferma.png)

Tabella completa in [`conferma.txt`](conferma.txt).

| rete | cond | S | MC | QC / XC | NARMA | memoria 400–700 | ritmo P 60 | L | (S+L)/2 | per seme |
|---|---|---|---|---|---|---|---|---|---|---|
| 16³, semi 3–5 | M0 | 0,62 | 17,6 | 7,1 / 7,0 | 0,41 | **0,93** | 0,74 | 0,86 | 0,74 | 0,74 0,77 0,71 |
| | J2 | 0,82 | 29,4 | 9,9 / 9,3 | 0,31 | 0,87 | **0,81** | **0,87** | **0,84** | 0,82 0,87 0,84 |
| | M4 J2 | **0,85** | **30,7** | 10,5 / 9,7 | **0,29** | 0,65 | 0,73 | 0,75 | 0,80 | **0,65** 0,85 0,91 |
| 32³, semi 0–1 | M0 | 0,68 | 21,6 | 7,5 / 7,2 | 0,38 | **0,91** | 0,99 | **0,91** | 0,79 | 0,79 0,79 |
| | J2 | **0,81** | **32,7** | 9,9 / 9,0 | **0,32** | 0,89 | **0,99** | 0,90 | **0,86** | 0,85 0,87 |

**1. J 2 è confermato.** Sui semi nuovi (S+L)/2 passa da 0,74 a 0,84, meglio su tutti e 3;
con la prova principale sono **6 semi su 6**, con un guadagno medio di +0,09 (da +0,06 a
+0,13). Il quadro è lo stesso: MC +12, compiti brevi +0,20, memoria lunga −0,06.

**2. A 32³ i guadagni si sommano: 0,86.** J 2 porta la 32³ da 0,79 a **0,86** (MC 21,6 → 32,7)
su entrambi i semi, con memoria lunga e ritmo nel silenzio quasi intatti. È il valore più
alto mai misurato sulla batteria completa, con più semi della M4 J2 della prova
principale.

**3. M 4 J 2 non regge.** Sul seme 3 la rete crolla: memoria 400–700 a 0,34, ritmo nel
silenzio a 0,20, (S+L)/2 0,65. Le tracce mostrano perché: un'oscillazione collettiva
lenta e irregolare (periodo ~20–40 cicli, ~5% dell'attività media, contro lo 0,5–1% delle
altre reti) che copre le tracce lunghe. Con le connessioni lontane la rete diventa
fragile: dipende dal seme.

**4. Tracce.** Nessuna deriva (media identica nelle due metà in tutte le 39 tracce). Una
correzione a quanto scritto sopra: anche la rete α **senza** ritardi eterogenei può
oscillare. Sui semi 3 e 5, M0 ha un ritmo regolare di periodo 10 cicli (riga a 0,1
cicli⁻¹, 35–65% della potenza dello spettro, ampiezza ~1%); sui semi 0–2 no. J 2 lo spegne
del tutto (spettro piatto fino a 0,1 e poi in calo). Sul seme 5 era già il seme peggiore
per il ritmo nel silenzio (0,53): un'oscillazione propria compete con il ritmo da
ricordare.

**5. EEG.** Massimo 0,35 (M4 J2 seme 5, accumulo), media ≤ 0,03; a 32³ ≤ 0,08. Nessun
segnale collettivo da EEG.

## Conseguenze

- **Nuova ricetta adottata**: α 0,1–1 con `grid.delay_jitter = 2`, confermata su 6 semi a
  16³ (0,84) e su 2 semi a 32³ (0,86). **Senza** connessioni lontane: M 4 J 2 è fragile.
- Le oscillazioni collettive sono un rischio per la memoria lunga (M4 J2 seme 3, M0 seme
  5) e i ritardi eterogenei di 1–3 cicli le smorzano; con 1–5 (J 4) ne nasce una nuova di
  periodo 16. Va tenuto d'occhio negli spettri.
- Il conflitto breve/lungo (scoperta 7) **non è duro** come sembrava: un ingrediente
  strutturale (ritardi diversi per sinapsi) sposta il bordo, cosa che il GA sui 4 geni
  della prova 21 non riusciva a fare. `delay_jitter` (e M) diventano geni per un GA.
- La MC sbatte ormai contro il tetto della misura (51) in molte condizioni: la prova 28
  (MC con ritardi fino a 200, più neuroni letti) è necessaria per distinguere le reti.
- L'ordine resta il punto debole: né le connessioni lontane né i ritardi eterogenei lo
  migliorano. Serve probabilmente un meccanismo diverso (moduli, apprendimento).

## Rigenerare

```
R27_MSTAR=4 python ritardi_var.py ritardi_var 3   # 144 run, ~4 ore sul Pi a 3 processi (riprende da sola)
python grafici.py > risultati.txt                 # tabelle e grafici; legge anche ../2026-12-06-lontane
R27_CONF=1 python ritardi_var.py conferma 3       # conferma: 52 run, ~2 ore
python conferma.py > conferma.txt                 # tabella e grafico della conferma
```
