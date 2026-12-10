# Esperimento 45, "rigidità" (uscita plastica dopo un cambio di regola), 10 dicembre 2026

Versione: `7f16d2a` (branch `claude/m6-rigidita`), il modello completo M1–M8 con lo strato
d'uscita plastico ([model.md §4.8](../../model.md)). Backend **Numba**.

Hardware: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread Numba; Python 3.14.4, NumPy
2.5.5, Numba 0.68.1. 40 run a 16³ in circa 2 ore e 40 minuti. Versione e hardware sono in ogni
riga di `rig16/run.jsonl`.

## Perché

Nella [prova 44](../2026-12-10-uscita/README.md) lo strato d'uscita plastico fa imparare alla
baseline 6 un'associazione dal premio, ma dopo un'inversione della regola un seme su quattro
resta bloccato: sbaglia sempre, il premio non dipende più dall'esplorazione, il premio meno la sua
media va a 0 e la regola si ferma. Qui si provano due rimedi e si misura se costano qualcosa
quando serve una memoria lunga.

## I meccanismi nuovi: frustrazione e decadimento, perché e come funzionano

Entrambi sono in `autcell/output_layer.py` e sono spenti per default (la prova 44 resta uguale).

**Frustrazione (esplorazione che cresce con gli errori).** Chi usa lo strato passa a `step` una
`scala` che moltiplica σ quando si estrae un nuovo ξ. Qui la scala dipende dal premio medio dello
stimolo presentato:

```
scala = 1 + κ · max(0, −R̄_s)          R̄_s fra −1 (sempre sbagliato) e +1 (sempre giusto)
```

*Perché*: se la rete sbaglia sempre è perché il margine è molto più grande dell'esplorazione (σ√2
≈ 0,7 sul margine, contro 3–12). Alzare σ fa tornare qualche risposta giusta, e con quella un
premio che dipende da ξ. È l'idea dell'esplorazione guidata dall'incertezza o dalla delusione
(Doya 2002 sul ruolo della noradrenalina e della serotonina). Perché il passo resti la
perturbazione dei nodi con σ variabile, la traccia ora somma ξ/σ_c² invece di ξ e la divisione per
σ² è uscita dalla formula di W: con σ fisso è identico a prima (i test lo controllano).

**Decadimento dei pesi.** A ogni premio W ← (1 − λ)·W.

*Perché*: dopo l'apprendimento M ≈ 0 e W resta fermo, ma gli errori rari fanno salti grandi e il
margine cresce (prova 44, punto 7). Con il decadimento il margine scende finché tornano errori
rari, quindi resta dell'ordine dell'esplorazione, e un cambio di regola si vede subito nel premio.
È il "weight decay" classico e, in biologia, l'oblio lento delle sinapsi non rinforzate.

## Impostazione

- **Rete e compito**: come la prova 44 (baseline 6, 16³, Hebb acceso; A → X, B → Y, premio ±1,
  decisione sugli ultimi 10 cicli dello stimolo). η 0,05, σ 0,5, τ_e 10. 1.000 prove.
- **Due inversioni**: alla prova 400 la regola diventa A → Y, B → X, alla 700 torna quella di
  prima. Semi 0–5.
- **Condizioni**: riferimento (come la 44), frustrazione κ 4 e κ 10, decadimento λ 0,003 e 0,01,
  κ 4 + λ 0,003. Più un controllo di costo: decisione 100 cicli dopo lo stimolo con κ 4 + λ 0,003,
  senza inversioni, semi 0–3, da confrontare con la stessa condizione della prova 44 (0,98).
- **Misura della ripresa**: prove dopo l'inversione finché le ultime 50 hanno almeno il 90% di
  risposte giuste ("mai" se non succede prima dell'inversione successiva o della fine).

## Risultati

![sintesi](rigidita_sintesi.png)

Tabella completa e controllo delle tracce in [`risultati.txt`](risultati.txt).

| condizione | prove al 90% | ripresa, 1ª inversione | ripresa, 2ª inversione | inversioni riprese | ultime 50 | \|W\| finale |
|---|---|---|---|---|---|---|
| riferimento | 58–99 | 50–94 | 57–94, **mai** (s4) | 11 / 12 | 0,83 | 8,5 |
| frustrazione κ 4 | 58–98 | 50–86 | 57–99, **mai** (s4) | 11 / 12 | 0,83 | 7,0 |
| frustrazione κ 10 | 58–108 | 50–80 | 50–91, **mai** (s4) | 11 / 12 | 0,84 | 6,0 |
| decadimento λ 0,003 | 58–104 | 51–86, **mai** (s0, s4) | 50–85 | 10 / 12 | **1,00** | 3,0 |
| **decadimento λ 0,01** | 61–98 | 50–73, 282 (s4) | 50–70, 223 (s4) | **12 / 12** | 0,99 | 2,1 |
| κ 4 + λ 0,003 | 58–98 | 51–84, 171, 249 | 51–85, 285 | **12 / 12** | 0,99 | 2,8 |
| decisione 100 cicli, κ 4 + λ 0,003 | 529–608 | — | — | — | **0,70** (prova 44: 0,98) | 52,6 |

**1. La frustrazione da sola non basta.** κ 4 e κ 10 non cambiano quasi nulla: il seme 4 resta
bloccato dopo la seconda inversione. Con κ 10 qualche risposta giusta torna (0,06–0,14 per
blocco) e il margine sbagliato scende da −12,7 a −7,3 in 300 prove, ma troppo piano. Il motivo: con
la perturbazione dei nodi il passo su W va come ξ/σ_c², cioè come 1/σ_c. Più esplorazione dà più
risposte giuste ma passi più piccoli, e i due effetti quasi si annullano.

**2. Il decadimento λ 0,01 riprende tutte le inversioni.** 12 inversioni su 12, quasi tutte in
50–73 prove. Nel seme 4 la ripresa arriva dopo 223–282 prove, **di colpo** (figura, pannello in
basso a sinistra): il decadimento accorcia W per 200 prove finché il margine sbagliato diventa
confrontabile con l'esplorazione, poi le prime risposte giuste danno un premio informativo e la
regola impara in poche decine di prove. Il prezzo è piccolo: qualche errore sparso anche a regime
(0,98–1,00 per blocco), e |W| resta basso (2,1).

**3. λ 0,003 è troppo lento.** In 300 prove non basta ad accorciare un margine sbagliato grande
(s0 e s4 dopo la prima inversione). La combinazione κ 4 + λ 0,003 riprende tutto, ma in 171–285
prove nei casi difficili.

**4. Perché alcuni semi si bloccano: la fase cieca dopo l'inversione.** Il guaio non è solo che la
regola si ferma, ma come ci arriva. Subito dopo l'inversione la rete sbaglia sempre e R̄ è ancora
vicino a +1, quindi per una ventina di prove M ≈ −2 e i passi sono grandi. Ma il premio non dipende
da ξ (si sbaglia comunque), quindi quei passi sono **casuali** rispetto al compito: una passeggiata
aleatoria con passi grandi. Nel seme 4 ha spinto il margine dalla parte sbagliata, da +3,6 (vecchia
regola) a −12 (rispetto alla nuova) e |W| da 3 a 9. Poi R̄ arriva a −1, M va a 0 e la rete resta lì.
Che succeda o no dipende dal caso: lo stesso seme 0 si riprende in 58 prove nel riferimento e mai
con λ 0,003. Rimedio provato nella 45b: una media del premio più rapida (τ 5 invece di 20), che
accorcia la fase cieca. Non funziona (punto 7).

**5. Il decadimento costa sulla memoria lunga.** Con la decisione 100 cicli dopo lo stimolo,
κ 4 + λ 0,003 arriva a 0,70 nelle ultime 50 prove contro 0,98 della prova 44, ed è instabile
(blocchi da 0,98 che tornano a 0,46–0,66). Lì la traccia dello stimolo è debole e servono pesi
grandi (|W| 50–70): il decadimento li tira giù e l'apprendimento è più lento del decadimento. Il λ
giusto dipende quindi dal compito: va scalato con la forza del segnale (per esempio un decadimento
relativo al margine, non ai pesi), oppure lasciato al GA.

**6. Tracce.** Attività media del cubo 0,28–0,30, deviazione standard ~2·10⁻³, riga più forte al
periodo della prova (40 cicli; 140 con la decisione posticipata): il ritmo imposto dal compito.
Nessun neurone morto. Lo strato d'uscita non agisce sul cubo, quindi le tracce sono uguali in tutte
le condizioni con lo stesso seme.

## Conclusione

- Il decadimento dei pesi λ 0,01 rende l'uscita **flessibile**: riprende 12 inversioni su 12,
  anche quelle in cui il riferimento resta bloccato. La frustrazione da sola non serve.
- Il decadimento però costa quando il segnale è debole (decisione 100 cicli dopo lo stimolo: 0,70
  contro 0,98). Il compromesso fra stabilità e flessibilità è reale; per ora λ resta spento per
  default e si sceglie per compito.
- Prossimo passo (45b, sotto): accorciare la fase cieca con una media del premio più rapida, e
  misurare il costo del decadimento da solo sulla decisione 100 cicli dopo.

## 45b: media del premio più rapida e costo del decadimento da solo

Versione `02b6695`, stesso hardware, 26 run in circa 2 ore. Script `rigidita_b.py` (stesso codice
della 45, altre condizioni), risultati in [`risultati_b.txt`](risultati_b.txt) e `rig16b/`.

**Perché.** Il punto 4 suggeriva che il blocco nasca nella fase cieca dopo l'inversione, che dura
quanto la media del premio R̄ impiega a scendere (τ_R 20 prove). Con τ_R 5 la fase cieca è quattro
volte più corta. Inoltre la 45 misurava il costo sulla decisione 100 cicli dopo con frustrazione e
decadimento insieme; qui c'è il decadimento da solo.

![sintesi 45b](rigidita_b_sintesi.png)

| condizione | ripresa, 1ª inversione | ripresa, 2ª inversione | inversioni riprese | ultime 50 |
|---|---|---|---|---|
| R̄ rapida (τ 5) | 52–86, **mai** (s1, s2) | 50, **mai** (s0, s3, s4) | 7 / 12 (2 solo perché la regola torna quella vecchia) | 0,59 |
| R̄ rapida + λ 0,003 | 50–77, 215, **mai** (s0) | 50–65, 149, 238 | 11 / 12 | 1,00 |
| R̄ rapida + λ 0,01 | 50–69, 119–193 | 50–91, 184–198 | 12 / 12, più lenta che con τ_R 20 | 1,00 |

| decisione 100 cicli dopo | ultime 50 | |W| |
|---|---|---|
| nessun decadimento (prova 44) | 0,98 | 66,9 |
| λ 0,003 | 0,87 | 45,3 |
| λ 0,01 | 0,71 | 35,3 |

**7. La media rapida peggiora, e la previsione era sbagliata.** Con τ_R 5 si riprendono solo 7
inversioni su 12, contro 11 con τ_R 20. La fase cieca quindi non è solo un danno: le ~20 prove con
M ≈ −2 sono una **ricerca casuale** con passi grandi, ed è quella che nel riferimento riporta quasi
sempre la rete vicino alla soluzione in ~50 prove. Il seme 4 della 45 era il caso sfortunato della
stessa ricerca. Accorciandola si toglie il meccanismo che di solito funziona. Con il decadimento
la ripresa arriva comunque, ma più tardi (λ 0,01: 119–198 prove nei casi difficili, contro 50–73).
Il seme 3 dopo la seconda inversione resta al 50%: con R̄ separata per stimolo può succedere che uno
stimolo sia ripreso e l'altro no.

**8. Il costo del decadimento cresce con λ.** Con la decisione 100 cicli dopo lo stimolo, λ 0,003
arriva a 0,87 (0,92 nell'ultimo blocco), λ 0,01 a 0,71: il decadimento tiene W più piccolo di
quello che serve per leggere una traccia debole. λ 0,01 rende flessibile il compito facile ma
costa nel difficile, λ 0,003 il contrario.

### Conclusione complessiva (45 + 45b)

- Per un compito che cambia regola: **λ 0,01 con τ_R 20** (12 inversioni su 12, quasi tutte in
  50–73 prove). La frustrazione non serve, una media del premio più rapida peggiora.
- Per un compito con un segnale debole (memoria lunga): λ piccolo o nullo.
- Un λ fisso non va bene per tutti i compiti. Due strade: un decadimento che dipende dalla
  sicurezza (solo quando R̄ è alto da molto, cioè quando non si impara più nulla), oppure λ come
  gene del GA insieme a η e σ. Per ora `decay` resta 0 per default.

## Rigenerare

```
# Pi 4, ~2 ore e 40 minuti
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python rigidita.py rig16 3
PYTHONPATH=../../.. python grafici.py > risultati.txt
# 45b, ~2 ore
PYTHONPATH=../../.. OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 python rigidita_b.py rig16b 3
PYTHONPATH=../../.. python grafici.py b > risultati_b.txt
```
