# Prova 65: consolidamento dei pesi d'uscita (1 gennaio 2027)

**Versione**: branch `claude/consolidamento`, dal branch della prova 64 (`claude/rall`, `da898fa`).
Il modello non cambia: tutto è nello script `consolidamento.py`, nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4, NumPy 2.5.5.
Tempi:
- corsa completa: 4 ore (circa un'ora per caso; quasi tutto è la proiezione);
- prove brevi prima della corsa: 30 minuti.

**Dati**: le feature "cubo + espansione" della prova 62 (stati con base 1, `~/dev/AutCell-k62-stati`)
e della prova 64 con base 1,3 (`~/dev/AutCell-k64-stati/b1.3`); 3 cubi × 2 semi d'uscita per stati,
quindi 12 casi per cella.

## Obiettivo e perché

È il passo 2 della [proposta con le idee di Francesco](../../proposte/2026-12-30-idee-francesco.md).
Nella sua nota al documento sui neuroni frattali Francesco propone: se un ramo è saturo e l'errore
resta basso, la dimenticanza va a zero e il ramo non dimentica più.

Domande:
- la lettura di riferimento (regola delta della prova 63) dimentica quello che ha imparato quando
  impara altro?
- un consolidamento per peso, come quello proposto, lo impedisce senza bloccare l'apprendimento
  nuovo?

Si prova prima sui pesi d'uscita, dove c'è l'errore, come diceva la proposta. Il cubo non cambia.

## I meccanismi

Nella lettura delta non c'è un decadimento dei pesi: si dimentica perché l'apprendimento nuovo
sovrascrive i pesi vecchi. Il consolidamento quindi abbassa la **plasticità** di ogni peso:

```
ΔW_ki = η (1 − c_ki) (t_k − u_k) z_i / (|z|² + 1)     regola delta (NLMS) della prova 63
Ā     ← Ā + (ok − Ā) / 50                              accuratezza recente, dal premio
c_ki  ← c_ki + κ s_ki (1 − c_ki)      se Ā ≥ 0,9       consolidamento
c_ki  ← c_ki (1 − ρ)                  altrimenti       lento ritorno alla plasticità
```

Con c = 1 il peso non cambia più. Due criteri per `s`, cioè per quali pesi consolidare:
- **saturo** (Francesco): `s = |W| / max |W|` della stessa uscita, il peso grande;
- **utile** (synaptic intelligence, Zenke, Poole e Ganguli 2017): `s = ω / max ω`, dove ω somma nel
  tempo `(t − u) z_i ΔW_ki`, il contributo di quel peso alla riduzione dell'errore.

κ ∈ {0,002; 0,01; 0,05} per prova, ρ ∈ {0; 0,002; 0,02}.

**Confronto dalla letteratura: proiezione** (orthogonal weights modification, Zeng, Chen, Cui e
Yu 2019). Protegge direzioni dell'ingresso invece di singoli pesi:
- gli ingressi `z` delle prove con Ā ≥ 0,9 si accumulano nelle righe di una matrice Z;
- la correzione usa l'ingresso proiettato `P z`, con `P = I − Zᵀ (αI + Z Zᵀ)⁻¹ Z`:
  `ΔW = η (t − u) (P z)ᵀ / (zᵀ P z + 1)`;
- le direzioni viste molte volte nelle prove riuscite (energia ≫ α) non si correggono più, quindi
  la risposta a quegli stati resta com'è; quelle deboli, come il rumore fra una prova e l'altra,
  restano libere;
- α è in unità di |z|² medio, con valori 0,01, 0,1 e 1. Nelle prove brevi α 30 e 1000 non
  proteggevano nulla;
- `(αI + Z Zᵀ)⁻¹` si aggiorna riga per riga (inversa a blocchi). Una prima versione con una base
  ortonormale a soglia fissa proteggeva anche il rumore e bloccava il secondo dominio (0,50): è
  stata scartata prima della corsa.

**Controlli**: la regola delta senza consolidamento con η 1 (riferimento), 0,5 e 0,25. Serve a
vedere se imparare più piano protegge già da solo.

## Come

Le prove di allenamento vengono dalle prove 0–1299, in ordine casuale. Le prove 1300–1499 sono la
**sonda**: ogni 25 prove si misura l'accuratezza dei pesi fermi, senza imparare, per ogni compito o
dominio.

1. **Domini in sequenza** (dimenticanza catastrofica classica). Lo stesso compito su due metà
   delle sequenze: 600 prove con le sequenze che iniziano con A, poi 600 con quelle che iniziano
   con B. Alla fine si misurano entrambi i domini. Compiti:
   - parità: sulle sequenze A.. è "XOR 2-3 negato", su B.. è "XOR 2-3", quindi i due domini
     chiedono risposte opposte allo stesso segnale (secondo e terzo stimolo). Per tenerli entrambi
     la lettura deve usare la traccia del primo stimolo;
   - XOR 1-2: stesso problema, con il secondo stimolo;
   - terzo: controllo, i due domini non sono in conflitto.

   Un decodificatore che li vede insieme li legge tutti (prova 62), quindi dimenticare non è
   inevitabile.
2. **Cambio di regola A → B → A**, tre segmenti da 500 prove. Coppie:
   - terzo → primo (in conflitto su 4 sequenze su 8);
   - primo → maggioranza (2 su 8);
   - maggioranza → XOR 2-3 (4 su 8);
   - terzo → inverso del terzo (8 su 8).

   Sulle sequenze in conflitto A e B chiedono risposte opposte agli stessi stati. Lì nessuna
   regola può tenere A senza sbagliare B: si misurano il costo su B e la velocità del ritorno ad A.

Uso:
- `python consolidamento.py cons STATI_BASE1,STATI_BASE13 3`;
- tabelle e figura: `python grafici.py`.

## Risultati

Tutte le tabelle, anche per stati e per coppia, sono in [`risultati.txt`](risultati.txt).
Figura: `consolidamento_sintesi.png`.

![sintesi](consolidamento_sintesi.png)

**Domini in sequenza** (sonda a pesi fermi alla fine del secondo dominio, media di parità e
XOR 1-2, 12 casi; la variante migliore di ogni famiglia):

| variante | dominio 1 conservato | dominio 2 imparato | tutte le sequenze |
|---|---|---|---|
| delta η 1 (riferimento) | 0,01 | 1,00 | 0,49 |
| delta η 0,25 | 0,01 | 1,00 | 0,49 |
| saturo κ 0,01 ρ 0 | 0,21 | 0,99 | 0,59 |
| saturo κ 0,05 ρ 0 | 0,65 | 0,61 | 0,63 |
| utile κ 0,05 ρ 0 | 0,43 | 0,87 | 0,64 |
| **proiezione α 0,01** | **1,00** | **1,00** | **1,00** |
| **proiezione α 0,1** | **1,00** | **1,00** | **1,00** |
| proiezione α 1 | 0,85 | 1,00 | 0,92 |

- **La lettura delta dimentica tutto.** Dopo 600 prove sul dominio 2 il dominio 1 scende da 1,00
  a 0,00–0,02, cioè la risposta si inverte: la lettura ha imparato la regola sul segnale comune,
  non la traccia del primo stimolo. Imparare più piano (η 0,25) non cambia nulla.
- **Il consolidamento per peso protegge solo bloccando.** Con κ piccolo o ρ > 0 il dominio 1 si
  perde quasi come prima (0,01–0,21). Con κ 0,05 e ρ 0 il dominio 1 resta a 0,65, ma il dominio 2
  non si impara (0,61): nella parità con i pesi saturi il dominio 2 non arriva mai al 90% in 12
  casi su 12. Il criterio "utile" fa poco meglio (0,43 / 0,87).
- **La proiezione tiene entrambi i domini**, in tutti i 12 casi, e impara il dominio 2 in fretta
  quanto la regola delta (parità al 90% in 52 prove con α 0,01, contro 109). Con α 1 la protezione
  è parziale.
- Nel controllo (terzo) nessuna variante perde nulla.
- **Base 1,3 aiuta la proiezione debole.** Con α 1 il dominio 1 della parità resta a 0,92 con gli
  stati a base 1,3 e a 0,60 con base 1 (XOR 1-2: 0,99 contro 0,88). Con gli stati della prova 64
  le direzioni dei due domini sono più separate. Con le altre varianti le due basi sono uguali.

**Cambio di regola** (media delle 4 coppie, accuratezza online nelle prime 50 prove):

| variante | B, prime 50 | ritorno ad A, prime 50 |
|---|---|---|
| delta η 1 | 0,80 | 0,85 |
| saturo κ 0,05 ρ 0 | 0,51 | 0,55 |
| utile κ 0,05 ρ 0 | 0,58 | 0,52 |
| proiezione α 0,01 | 0,54 | 0,53 |
| proiezione α 0,1 | 0,71 | 0,65 |
| proiezione α 1 | 0,85 | 0,81 |

- Sulle sequenze in conflitto, alla fine di B, A è a 0,00 con tutte le varianti che imparano B,
  come previsto.
- La regola delta torna già in fretta ad A (0,85 nelle prime 50 prove; a fine corsa 1,00 ovunque).
  Nessuna variante fa meglio: quello che si protegge della regola A si paga nel ritorno, perché
  viene protetta anche la regola B.
- La proiezione forte rallenta il cambio, soprattutto sull'inversione completa (terzo → inverso:
  B al 90% in 229 prove invece di 50, ritorno 0,18 invece di 0,97). Con α 1 il cambio è rapido
  quanto con la regola delta (B 0,85 invece di 0,80).

**Tracce** (pannelli b, c, e):
- con la regola delta il dominio 1 crolla nelle prime 25–50 prove del dominio 2;
- con la proiezione α 0,01 il dominio 1 resta piatto a 1,00 per tutta la corsa;
- con il consolidamento per peso forte il dominio 1 scende lentamente e il dominio 2 sale a fatica.
  Nella parità i due restano intorno a 0,8 e 0,3–0,7.

## Lettura

- **Proteggere il singolo peso non basta.** La risposta della lettura è la somma di migliaia di
  pesi. Il compito nuovo la cambia spostando i pesi non ancora consolidati: anche con c alto, basta
  una piccola plasticità residua su molti pesi. Il consolidamento per peso protegge solo quando
  blocca anche l'apprendimento nuovo. Non cambia molto se i pesi da proteggere sono scelti per
  grandezza (Francesco) o per contributo (synaptic intelligence).
- **Va protetta la risposta a certi stati, cioè una direzione dell'ingresso.** La proiezione non
  blocca i pesi: impedisce solo le correzioni che cambierebbero la risposta agli stati già
  imparati. Il dominio 2 ha stati diversi (la traccia del primo stimolo), quindi c'è spazio per
  impararlo senza toccare il dominio 1.
- **Il compromesso resta nei cambi di regola.** Se la regola nuova chiede risposte opposte agli
  stessi stati, proteggere vuol dire non cambiare. Con α 1 si ha un compromesso ragionevole: 0,85
  nei domini e cambi rapidi quanto la regola delta. In biologia servirebbe un segnale di contesto
  che renda diversi gli stati delle due regole, come nel modulo di contesto di Zeng e colleghi.
- **Plausibilità.** La regola delta è locale: ogni peso usa il proprio ingresso e l'errore della
  sua uscita. La proiezione no: ogni correzione dipende da una matrice su tutti gli ingressi. Un
  equivalente biologico possibile è un circuito che decorrela gli ingressi già appresi, per esempio
  l'inibizione, ma qui non è modellato.

## Conseguenza

- La lettura di riferimento dimentica del tutto un dominio imparato prima. Il consolidamento per
  peso proposto da Francesco, anche nella forma con il criterio della synaptic intelligence, non
  risolve: protegge solo bloccando.
- Quello che funziona è proteggere direzioni dell'ingresso (proiezione, α 0,1–1). È un candidato
  per la lettura di riferimento quando i compiti si susseguono. La scelta di α è un compromesso fra
  conservare (α piccolo) e cambiare regola (α grande).
- Prossimi passi possibili:
  - una versione locale della proiezione: ogni uscita con la sua stima della covarianza degli
    ingressi, o uno strato di decorrelazione prima della lettura;
  - un ingresso di contesto nel cubo per i cambi di regola;
  - il consolidamento nel cubo, con i tre fattori: la proposta lo prevedeva, ma qui la versione per
    peso non regge nemmeno sulla lettura;
  - oppure passare alla prova 66 della proposta (potatura con budget energetico).

## Letteratura

- Zenke F., Poole B., Ganguli S. (2017). Continual learning through synaptic intelligence. *ICML*,
  PMLR 70: 3987–3995.
- Zeng G., Chen Y., Cui B., Yu S. (2019). Continual learning of context-dependent processing in
  neural networks. *Nature Machine Intelligence* 1: 364–372 (pagine a memoria). doi:10.1038/s42256-019-0080-x.
- Kirkpatrick J. e colleghi (2017). Overcoming catastrophic forgetting in neural networks. *PNAS*
  114: 3521–3526 (EWC, a memoria).
- Benna M. K., Fusi S. (2016). Computational principles of synaptic memory consolidation. *Nature
  Neuroscience* 19: 1697–1706. Sinapsi a più variabili con scale di tempo diverse; non provato qui.
- Hu, Glatz, Palmer (2026). Local processors: Active dendrites and artificial intelligence.
  *Curr Res Neurobiol* 11: 100169 (sezione 4: plasticità strutturale e dimenticanza).
