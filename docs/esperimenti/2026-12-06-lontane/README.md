# Esperimento 26, "connessioni lontane" (bRain, quarto passo), 6–7 dicembre 2026

Versione: `7a4ac7d` per i primi 8 run, poi `153f88d` (branch `claude/brain-lontane`; stesso
motore, la seconda serializza solo i lettori ridge tra i processi per non esaurire la
memoria del Pi; i risultati non cambiano). Opzione nuova del modello `grid.long_range`
([`model.md`](../../model.md) §1.1). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 216 run, gli ultimi 208 in 4 ore (20:22–00:20,
dopo un riavvio per memoria esaurita). Versione e hardware sono in ogni riga di
`lontane/lontane.jsonl`.

## Perché

La prova 25 ha mostrato che le reti a 1 livello ricordano l'ordine di 4 simboli solo agli
estremi: le posizioni centrali restano a 0,26–0,40. La prova 24 aveva indicato la strada
per bRain: intorno locale piccolo più **poche connessioni lontane con ritardo**. Una
catena di ritardi è una memoria ordinata per costruzione, quindi l'ipotesi era che le
connessioni lontane alzassero le posizioni centrali. Criterio fissato prima: posizioni
2–3 sopra 0,4.

## Impostazione

- **Connessioni lontane** (`grid.long_range = M`, `long_min` 4, `long_max` 7): ogni neurone
  riceve, oltre ai 26 vicini, M sinapsi da neuroni a distanza di Chebyshev 4–7, con gli
  stessi spostamenti per tutti i neuroni (scelti con `long_seed`). Pesi locali identici a
  quelli senza connessioni lontane (generatore separato).
- **Condizioni**: M 0 (riferimento), M 4, 8, 16 con il ritardo vero (= distanza, 4–7
  cicli), M 8 e 16 con ritardo 1 (controllo: stesse sinapsi, senza ritardo). Guadagno e
  ampiezze d'ingresso invariati: con M 16 le sinapsi sono il 60% in più, ma il controllo
  ha le stesse sinapsi, quindi separa l'effetto del ritardo da quello delle sinapsi.
- **Reti** (16³, nessun talamo): α 0,1–1 e prestazioni η 0,5, le migliori sull'ordine
  nella prova 25. 3 semi.
- **Compiti**:
  - `ordine10`, come nella prova 25, più un lettore sulla sola log θ degli stessi 500
    neuroni (colonna "θ");
  - `terzo100`: A B C A B D ripetuta, un simbolo ogni 100 ± 33 cicli; dopo B il successivo
    dipende dal simbolo di due passi prima (caso 0,5). Sostituisce il secondo ordine della
    prova 25, che era troppo facile;
  - la batteria della prova 24: compiti brevi (S), accumulo, memoria di lavoro, ritmo P 60.

## Risultati

![sintesi](lontane_sintesi.png)

Tabella completa (con i valori per seme) in [`risultati.txt`](risultati.txt).

**Ordine e terzo ordine** (medie su 3 semi; caso 0,25 e 0,5):

| rete | cond | ordine | pos 1 / 2 / 3 / 4 | pos 2–3 | ordine, solo θ | terzo100 |
|---|---|---|---|---|---|---|
| α 0,1–1 | M0 | **0,60** | 0,77 / 0,39 / 0,41 / 0,81 | **0,40** | 0,39 | **0,98** |
| | M4 | 0,49 | 0,61 / 0,34 / 0,34 / 0,66 | 0,34 | 0,31 | 0,83 |
| | M8 | 0,46 | 0,56 / 0,34 / 0,32 / 0,60 | 0,33 | 0,34 | 0,85 |
| | M16 | 0,46 | 0,55 / 0,32 / 0,34 / 0,61 | 0,33 | 0,34 | 0,80 |
| | M8 rit. 1 | 0,51 | 0,64 / 0,38 / 0,36 / 0,66 | 0,37 | 0,34 | 0,81 |
| | M16 rit. 1 | 0,44 | 0,55 / 0,33 / 0,32 / 0,57 | 0,32 | 0,31 | 0,75 |
| prestazioni η 0,5 | M0 | **0,51** | 0,71 / 0,29 / 0,28 / 0,76 | 0,28 | **0,53** | **0,95** |
| | M4 | 0,44 | 0,58 / 0,27 / 0,27 / 0,63 | 0,27 | 0,50 | 0,82 |
| | M8 | 0,43 | 0,55 / 0,28 / 0,27 / 0,60 | 0,28 | 0,48 | 0,77 |
| | M16 | 0,39 | 0,47 / 0,28 / 0,27 / 0,53 | 0,27 | 0,43 | 0,68 |
| | M8 rit. 1 | 0,48 | 0,66 / 0,28 / 0,28 / 0,72 | 0,28 | 0,50 | 0,92 |
| | M16 rit. 1 | 0,46 | 0,60 / 0,29 / 0,27 / 0,67 | 0,28 | 0,46 | 0,85 |

**Batteria** (S = compiti brevi; L = accumulo, memoria di lavoro riscalata, ritmo P 60):

| rete | cond | S | MC | accumulo | memoria 200–400 / 400–700 | ritmo P 60 | L | (S+L)/2 |
|---|---|---|---|---|---|---|---|---|
| α 0,1–1 | M0 | 0,63 | 17,6 | 0,83 | 0,99 / **0,93** | **0,92** | **0,90** | **0,76** |
| | M4 | **0,78** | 23,3 | 0,80 | 0,87 / 0,59 | 0,77 | 0,74 | **0,76** |
| | M8 | 0,69 | 23,9 | 0,53 | 0,79 / 0,55 | 0,52 | 0,54 | 0,61 |
| | M16 | 0,69 | **25,9** | 0,73 | 0,70 / 0,46 | 0,67 | 0,61 | 0,65 |
| | M8 rit. 1 | 0,48 | 13,3 | 0,58 | 0,77 / 0,66 | 0,45 | 0,55 | 0,51 |
| | M16 rit. 1 | 0,40 | 11,2 | 0,76 | 0,76 / 0,70 | 0,49 | 0,63 | 0,52 |
| prestazioni η 0,5 | M0 | 0,88 | 28,8 | 0,66 | 0,89 / **0,64** | 0,25 | **0,53** | 0,71 |
| | M4 | **0,92** | 41,2 | 0,69 | 0,64 / 0,41 | 0,34 | 0,46 | 0,69 |
| | M8 | **0,92** | 47,8 | 0,70 | 0,54 / 0,35 | 0,30 | 0,42 | 0,67 |
| | M16 | 0,91 | **49,1** | 0,55 | 0,42 / 0,31 | 0,36 | 0,35 | 0,63 |
| | M8 rit. 1 | 0,90 | 28,6 | 0,77 | 0,83 / 0,54 | 0,25 | 0,53 | **0,72** |
| | M16 rit. 1 | 0,89 | 27,0 | 0,73 | 0,72 / 0,47 | 0,23 | 0,47 | 0,68 |

Controlli: ordine 0,24–0,26, terzo ordine 0,44–0,48, memoria di lavoro 0,27–0,32, come
atteso. Nessun neurone letto fermo, nessun neurone morto.

![tracce](lontane_tracce.png)

Le tracce (seme 0, ultimi 5.000 cicli) sono pulite: media identica nelle due metà di ogni
run, nessuna deriva né rampa. Nella rete α si vedono le risposte ai simboli (cali brevi
dell'attività dei neuroni senza ingresso), uguali con e senza connessioni lontane. La
rete delle prestazioni ha senza connessioni lontane un'oscillazione di periodo ~5 cicli
(picco a 0,2 cicli⁻¹ nello spettro), che con M 16 si attenua. Con M 16 l'attività media
scende (0,218 → 0,199 nella rete α, 0,275 → 0,255 nelle prestazioni), con e senza ritardo.

**1. Le connessioni lontane non aiutano l'ordine: lo peggiorano.** Il criterio (posizioni
2–3 sopra 0,4) non è raggiunto in nessuna condizione. Il riferimento M0 della rete α è
già a 0,40, e ogni M lo abbassa (0,32–0,37). Calano anche il primo e l'ultimo simbolo e il
terzo ordine (0,98 → 0,75–0,85). Con il ritardo 1 il calo è simile: le sinapsi in più
mescolano le tracce dei singoli neuroni, con o senza ritardo. L'ipotesi "una catena di
ritardi è una memoria ordinata" non regge, almeno con ritardi di 4–7 cicli: i simboli
arrivano ogni 10 cicli e restano in memoria per centinaia, quindi una linea di ritardo
così corta non può tenerne l'ordine.

**2. Sorpresa: le connessioni lontane con ritardo alzano molto la memoria breve.** Nella
rete delle prestazioni la MC passa da 28,8 a 41 (M 4), 48 (M 8) e 49 (M 16), e S sale a
0,92. Con il ritardo 1 la MC resta a 27–29: è il **ritardo** a contare, non le sinapsi in
più. Nella rete α la MC sale da 17,6 a 23–26 con il ritardo vero e scende a 11–13 con il
ritardo 1. Le connessioni lontane lente funzionano come linee di ritardo distribuite: ogni
neurone riceve copie dell'ingresso di 4–7 cicli prima, che si sommano e allungano la
memoria lineare. **MC 49 è vicina al tetto della misura** (51: ritardi 0–50), quindi il
guadagno vero potrebbe essere più grande; va rimisurato con ritardi più lunghi.

**3. Il prezzo è la memoria lunga.** Con le connessioni lontane la memoria di lavoro a
400–700 cicli cala (α 0,93 → 0,46–0,59; prestazioni 0,64 → 0,31–0,41), e con lei il ritmo
nel silenzio della rete α (0,92 → 0,52–0,77). È di nuovo il conflitto breve/lungo della
scoperta 7: l'ingrediente nuovo sposta capacità dalle scale lunghe a quelle brevi, ma non
le aumenta tutte. Il punteggio (S+L)/2 non migliora in nessuna condizione; α M 4 resta pari
(0,76, con S 0,78 invece di 0,63).

**4. Nella rete delle prestazioni l'ordine sta nella soglia.** Un lettore sulla sola log θ
degli stessi neuroni ricorda l'ordine meglio di quello sugli stati (0,53 contro 0,51) e
il primo simbolo altrettanto bene (0,73 contro 0,71); nella rete α no (0,39 contro 0,60).
È coerente con l'ipotesi della prova 25 (il primo simbolo arriva su soglie riposate), ma
non la dimostra.

**5. EEG.** Sopra 0,5 solo in 12 run d'ordine (ampiezza ≤ 1,7%, picchi tra 0,03 e 0,5
cicli⁻¹, legati all'arrivo dei simboli a gruppi) e in due run della batteria breve della rete delle prestazioni
con M 8 (0,51–0,53, picco a 0,2 cicli⁻¹: l'oscillazione di periodo 5 delle tracce). Nessun
segnale collettivo nuovo.

## Conseguenze

- Le connessioni lontane con ritardo **non** sono la strada per l'ordine, e il punto 5
  del piano ("ritardi eterogenei solo se il punto 4 dà un vantaggio") si applica a metà:
  sull'ordine nessun vantaggio, sulla memoria breve un vantaggio grande. La prova 27
  (ritardi eterogenei per sinapsi, da soli e con M 4) era già pronta e parte subito: il
  ritardo è l'ingrediente che conta per la MC, e ritardi diversi per sinapsi potrebbero
  allungare la memoria senza le sinapsi in più.
- Conferma a 32³ non fatta: senza vantaggio sull'ordine non serve.
- La misura della MC va estesa (ritardi fino a 200, più neuroni letti), altrimenti le
  reti migliori sbattono contro il tetto: prova 28 proposta.
- Lezione di metodo: un confronto parziale va fatto sempre con il riferimento della stessa
  prova (stessi semi, stessa versione), non con una prova precedente. Sui primi run il
  confronto con la prova 25 aveva fatto sembrare M 16 un miglioramento.

## Rigenerare

```
python lontane.py lontane 3          # 216 run, ~4 ore sul Pi a 3 processi (riprende da sola)
python grafici.py > risultati.txt    # tabelle e grafici
```
