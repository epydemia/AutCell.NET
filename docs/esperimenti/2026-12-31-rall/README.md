# Prova 64: Rall semplificato (31 dicembre 2026)

**Versione**: codice del modello `42d0389` (branch `claude/rall`, dal branch della prova 63
`claude/regola-locale`), scritto in ogni `meta_s*.json` e in ogni riga di `rall/batteria.jsonl`. Il
controllo del seme dei rami e il decodificatore con poche prove sono stati aggiunti a `rall.py` dopo
il lancio, senza toccare il modello. Script e risultati sono nel commit successivo di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1. Tempi:
- registrazione: 50 minuti per base;
- decodificatore e lettura: 27 minuti per base;
- batteria: 3 ore;
- decodificatore con poche prove: 5 minuti;
- controllo: circa 2 ore.

**Rete**: baseline 7 a 16³, 3 cubi (semi 0, 1, 2). Base 1 = baseline 7: i suoi stati sono quelli
della prova 62. Una registrazione di prova con base 1 li riproduce bit per bit.

## Obiettivo e perché

È il passo 1 della [proposta con le idee di Francesco](../../proposte/2026-12-30-idee-francesco.md).
Nella sua nota al documento sui neuroni frattali, Francesco propone di approssimare l'equazione del
cavo di Rall come ordine di grandezza, `base^livello`:
- la base va messa nel GA, partendo da 1,1;
- il livello è la generazione del ramo dendritico su cui sta la sinapsi.

Più il ramo è lontano dal soma, meno la sinapsi pesa sul neurone.

Domande:
- un'attenuazione dendritica così cambia le capacità del cubo?
- con quale base?

La misura usa la lettura che impara della prova 63 (regola delta), che oggi mostra davvero le
differenze, insieme al decodificatore ideale della prova 62 e alla batteria della baseline 7.

## Il meccanismo nuovo: attenuazione per generazione del ramo

Descritto in [`docs/model.md` §3.8](../../model.md). In breve:
- AutCell non ha dendriti con una forma, quindi ogni sinapsi riceve a caso una generazione
  `g = 1…3`, fissa per tutta la vita della rete;
- la probabilità di `g` è proporzionale a `2^g`, perché i rami raddoppiano a ogni generazione e le
  sinapsi distali sono le più numerose (quote 1/7, 2/7, 4/7);
- il peso efficace è `w · base^(−g) / E[base^(−g)]`. La divisione tiene la media dei fattori a 1:
  una base più alta non abbassa il guadagno ricorrente (che è già un gene), cambia solo la
  disomogeneità fra poche sinapsi prossimali forti e molte distali deboli;
- con base 2 i fattori sono 2,33, 1,17 e 0,58; con base 1,3 sono 1,43, 1,10 e 0,84;
- il fattore sta nella dinamica, non in `w`: Hebb e la normalizzazione omeostatica (§4.5) lavorano
  sui pesi come prima, quindi nessuna delle due lo cancella col tempo. È il rischio che la proposta
  segnalava ("la normalizzazione potrebbe compensarla").

Perché non la distanza nell'intorno, come diceva la prima versione del piano: nella baseline 7
`grid.levels` = 1, quindi le 26 sinapsi locali sono tutte allo stesso livello. Un'attenuazione con
la distanza avrebbe toccato solo le 5 connessioni lontane (distanza 4–7). La scelta della
generazione a caso è stata concordata prima della prova.

Opzioni nuove: `synapse.rall_base` (1 = spento, identico bit per bit), `rall_generations` (3),
`rall_seed` (qui uguale al seme della rete). Backend: NumPy e Numba; JAX e MLX la rifiutano. Test in
`tests/test_rall.py`:
- spento = identico;
- media e quote dei fattori;
- un ciclo con Rall = un ciclo con i pesi già moltiplicati;
- NumPy = Numba.

## Come

Basi 1; 1,1; 1,3; 1,6; 2, stessi 3 cubi. `rall.py`:
1. **Stati** (`registra`): `registra3.py` della prova 62 con la base data. Tre stimoli A/B,
   1.500 prove per cubo, 1.000 cicli di riscaldamento.
2. **Decodificatore ideale e lettura** (`analizza`):
   - il decodificatore ridge della prova 62 sugli 8 compiti;
   - la lettura delta della prova 63 (η 0,5 e 1, con l'espansione e "solo cubo"), con 2 semi
     d'uscita per cubo, cioè 6 casi per compito;
   - controllo con le etichette mescolate.
3. **Decodificatore con poche prove** (`poche`): il decodificatore della prova 62 con 1.000 prove
   è al tetto (1,00 quasi ovunque), quindi può mostrare un danno ma non un miglioramento. Allenato
   sulle prime 16–256 prove, con λ scelto sulle prove 800–999 e accuratezza sulle 1.000–1.499, non
   è saturo.
4. **Batteria** (`batteria`): la batteria della baseline 7 a 16³ (ga11 con k 1,12 e
   normalizzazione; compiti base, accumulo, memoria, ritmo60, riposo):
   - (S v2 + L)/2, MC300, memoria di lavoro;
   - 5 basi × 3 semi.
5. **Controllo del seme dei rami**: base 1,3 con `rall_seed` = seme + 100, quindi altre generazioni
   per le stesse sinapsi, con tutte le misure. Qualunque cambiamento della rete cambia la
   traiettoria caotica: il controllo dice quanto della differenza viene dal caso dell'estrazione.

Uso:
- tutto in fila: `catena.sh`, poi `catena2.sh` e `catena3.sh`;
- tabelle e figura: `GA10_LATO=16 PYTHONPATH=../../.. python grafici.py`.

Gli stati (circa 4,4 GB per base) restano fuori dal repository, sul Pi in `~/dev/AutCell-k64-stati`.

## Risultati

Tutte le tabelle sono in [`risultati.txt`](risultati.txt). Figura: `rall_sintesi.png`.

![sintesi](rall_sintesi.png)

**Il cubo resta sano.** Con tutte le basi i neuroni sono tutti vivi. L'attività cala un poco con la
base: 0,33, 0,32, 0,31, 0,30 e 0,28.

**Lettura delta, η 1, con l'espansione** (6 casi per compito; casi stabili, mediana delle prove al
90%, media delle ultime 200):

| compito | base 1 | 1,1 | 1,3 | 1,6 | 2 |
|---|---|---|---|---|---|
| XOR 1-2 | 6/6 (491) 0,99 | 6/6 (302) 1,00 | 6/6 (351) 1,00 | 6/6 (603) 1,00 | 6/6 (716) 1,00 |
| parità | 5/6 (982) 0,94 | 6/6 (668) 0,97 | 6/6 (699) 0,96 | 5/6 (1.153) 0,93 | 0/6 (1.437) 0,72 |
| **stabili su 48** | 47 | 48 | 48 | 47 | 42 |

Gli altri compiti sono 6/6 a 1,00 con tutte le basi.

**Lettura delta, η 1, solo cubo** (la più sensibile al cubo, perché l'espansione non aiuta):

| compito | base 1 | 1,1 | 1,3 | 1,6 | 2 |
|---|---|---|---|---|---|
| XOR 2-3 | 0/6 0,84 | 4/6 0,91 | 6/6 0,93 | 4/6 0,93 | 4/6 0,91 |
| XOR 1-2 | 0/6 0,72 | 0/6 0,83 | 2/6 0,82 | 0/6 0,74 | 0/6 0,74 |
| **stabili su 48** | 18 | 22 | 26 | 22 | 22 |

XOR 1-3 e parità restano al caso con tutte le basi, la maggioranza resta a 0,84–0,86.

**Decodificatore.** Con 1.000 prove resta a 1,00 su tutti i compiti con tutte le basi. Fa eccezione
la parità dal solo cubo: 0,93, 0,98, 0,98, 0,99 e 0,96. Con poche prove, solo cubo (media degli 8
compiti, con 32 / 64 / 128 prove di allenamento):

| base | 1 | 1,1 | 1,3 | 1,6 | 2 |
|---|---|---|---|---|---|
| media | 0,85 / 0,91 / 0,95 | 0,88 / 0,93 / 0,97 | 0,89 / 0,94 / 0,97 | 0,86 / 0,93 / 0,96 | 0,82 / 0,91 / 0,95 |
| XOR 1-3 | 0,63 / 0,75 / 0,86 | 0,69 / 0,82 / 0,94 | 0,69 / 0,86 / 0,96 | 0,60 / 0,83 / 0,97 | 0,58 / 0,74 / 0,96 |
| XOR 1-2 | 0,78 / 0,93 / 0,99 | 0,86 / 0,97 / 1,00 | 0,90 / 1,00 / 1,00 | 0,77 / 1,00 / 1,00 | 0,66 / 0,98 / 1,00 |

**Batteria** (media dei 3 semi):

| base | (S v2 + L)/2 | MC300 | accumulo | memoria di lavoro |
|---|---|---|---|---|
| 1 | 0,775 | 61,9 | 0,90 | 0,98 |
| 1,1 | 0,778 | 62,7 | 0,92 | 0,98 |
| 1,3 | 0,780 | 66,0 | 0,92 | 0,98 |
| 1,6 | 0,766 | 74,4 | 0,89 | 0,94 |
| 2 | 0,606 | 90,8 | 0,79 | 0,44 |

- Per seme, base 1,3 contro base 1: 0,774 / 0,787 / 0,779 contro 0,775 / 0,777 / 0,774.
- Due limiti di misura a 16³, uguali per tutte le basi:
  - a riposo l'attività media è quasi ferma (coefficiente di variazione ~1e-6), quindi l'indice
    EEG vale 0 ovunque e lo spettro non dice nulla. Per questo la figura non lo mostra;
  - il ritmo v2 vale 0 per tutte le basi.

**Tracce.** Le curve di apprendimento della parità (pannello d) sono pulite, senza crolli:
- base 1,1 e 1,3 stanno sopra la base 1 per quasi tutta la corsa;
- base 2 si ferma intorno a 0,70.

Negli ultimi 5 blocchi il blocco peggiore di ogni caso è 0,90–0,96 con base 1,1, 0,84–0,92 con
base 1 e 0,60–0,70 con base 2.

**Controllo del seme dei rami** (base 1,3, `rall_seed` = seme + 100, gli stessi 3 cubi):

| misura | base 1 | 1,3 (rami seme + 0) | 1,3 (rami seme + 100) |
|---|---|---|---|
| delta η 1, stabili su 48 | 47 | 48 | 48 |
| delta η 1, parità | 5/6 0,94 | 6/6 0,96 | 6/6 0,98 |
| solo cubo η 1, stabili su 48 | 18 | 26 | 24 |
| solo cubo, XOR 2-3 | 0/6 0,84 | 6/6 0,93 | 6/6 0,93 |
| decodificatore, parità solo cubo | 0,93 | 0,98 | 0,99 |
| poche prove, solo cubo (32 / 64 / 128) | 0,85 / 0,91 / 0,95 | 0,89 / 0,94 / 0,97 | 0,89 / 0,94 / 0,97 |
| batteria (S v2 + L)/2 | 0,775 | 0,780 | 0,776 |
| MC300 | 61,9 | 66,0 | 65,2 |
| memoria di lavoro | 0,98 | 0,98 | 0,96 |

- Il vantaggio nella lettura si ripete con un'altra estrazione dei rami: non dipende da quali
  sinapsi finiscono su quale ramo, ma dalla distribuzione dei fattori.
- Il vantaggio nella batteria no: 0,776 contro 0,775 della base 1 (per seme 0,777 / 0,785 /
  0,767). Lo 0,780 della prima estrazione è dentro il rumore. Anche MC300 più lungo si ripete
  (65,2).

## Lettura

- **Una U rovesciata, con l'ottimo a 1,1–1,3.** Lo vedono tutte le misure che non sono al tetto:
  - la lettura online (parità, XOR 1-2 più rapido);
  - la lettura solo cubo (da 18 a 26 casi stabili);
  - il decodificatore con poche prove (XOR 1-3 a 128 prove da 0,86 a 0,96);
  - la batteria, ma di poco (0,775 → 0,780), e il controllo non lo conferma (0,776).

  Da 1,6 in su si peggiora. È proprio il valore da cui Francesco proponeva di partire.
- **Base alta: più memoria breve, meno memoria di lavoro.** MC300 sale da 62 a 91 con base 2,
  mentre la memoria di lavoro crolla da 0,98 a 0,44 e la parità online a 0,72. Poche sinapsi
  prossimali molto forti fanno di ogni neurone un ripetitore di pochi ingressi:
  - l'eco dell'ingresso dura di più;
  - gli stati persistenti, che hanno bisogno di molti ingressi deboli, si rompono.

  È lo stesso scambio già visto con NMDA (prova 42) e con la STP che facilita (prova 43).
- **Un'attenuazione moderata rende gli stati più facili da leggere, non più informativi.** Con
  1.000 prove il decodificatore legge tutto con tutte le basi. Con base 1,1–1,3 basta meno
  allenamento e la lettura online impara prima. Gli stati sono separati in modo più regolare,
  non più ricchi.
- **Cautela.** Le differenze fra base 1 e 1,1–1,3 sono piccole e su 3 cubi. Il controllo del seme
  dei rami conferma quelle nella lettura (online, solo cubo, poche prove) e MC300, non quella nella
  batteria, che resta alla pari.

## Conseguenza

- Il Rall semplificato con base moderata (1,3) è un candidato per la prossima baseline: rende gli
  stati del cubo più facili da leggere, senza costi nella batteria. Resta spento di default
  (`rall_base` = 1) finché non lo conferma un'altra misura, per esempio a 32³ o nel GA.
- Basi da 1,6 in su sono da evitare: scambiano memoria di lavoro con eco più lunga.
- Prossimi passi possibili:
  - la base nel GA (passo 2 di questa prova nella proposta), con un intervallo stretto 1–1,6;
  - oppure passare alla prova 65 della proposta (consolidamento), con base 1,3 accesa.

## Letteratura

- Rall W. (1959). Branching dendritic trees and motoneuron membrane resistivity. *Exp Neurol* 1:491–527.
- Rall W. (1967). Distinguishing theoretical synaptic potentials computed for different soma-dendritic
  distributions of synaptic input. *J Neurophysiol* 30:1138–1168. (Citati a memoria, da verificare.)
- Hu, Glatz, Palmer (2026). Local processors: Active dendrites and artificial intelligence.
  *Curr Res Neurobiol* 11:100169 (l'articolo condiviso da Francesco, PR #71).
- Sull'eterogeneità dei pesi sinaptici nelle reti ricorrenti: la distribuzione dei pesi efficaci
  qui è a tre valori con coda verso le sinapsi forti, simile in spirito alle distribuzioni
  lognormali dei pesi corticali (Song e colleghi 2005; Buzsáki e Mizuseki 2014, a memoria).
