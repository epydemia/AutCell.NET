# Prova 53: strato di espansione fra cubo e uscita (12–13 dicembre 2026)

**Versione**: `298f647` (branch `claude/espansione`: `Espansione` in `autcell/output_layer.py`,
test, prima parte del banco), `d762332` (frazioni 30% e 40%, filtri, `anello_esp.py`); `grafici.py`
nel commit di questa prova.
**Hardware**: Raspberry Pi 4 (aarch64, 4 core), 3 processi × 1 thread; Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1.
**Rete**: baseline 7 (`configs/baseline7.toml`) a 16³; gli stati del cubo sono quelli registrati
nella prova 52 (3 cubi × 1.500 prove).

## Obiettivo e perché

Nella prova 52 lo strato d'uscita (`RewardOutput`, model.md §4.8) con l'ingresso normalizzato
impara la risposta al primo e al secondo stimolo di una coppia, ma non lo XOR (stesso stimolo due
volte → X, stimoli diversi → Y): si ferma su 3 sequenze giuste su 4. È il limite di una lettura
lineare: lungo la differenza delle medie lo XOR ha d′ 0,2–0,7 negli stati del cubo, cioè
l'interazione dei due stimoli non ha una direzione propria. Serve una non linearità fra cubo e
uscita. Qui si prova la più semplice e più biologica: uno **strato di espansione fisso**, come le
cellule dei granuli del cervelletto (Marr 1969; Albus 1971; Litwin-Kumar e colleghi 2017).

## Il meccanismo nuovo: `Espansione` (`autcell/output_layer.py`)

Ogni unità di espansione somma pochi neuroni del cubo presi a caso, con segni casuali, e si
accende solo sopra una soglia. Un'unità che pesa sia neuroni con la traccia del primo stimolo sia
neuroni dello stimolo presente supera la soglia solo quando ci sono tutti e due: diventa una
direzione propria per la loro combinazione, che l'uscita lineare sopra può trovare.

A ogni ciclo, con y l'attività del cubo:

```
z  = (y − ȳ) / √(v + 10⁻⁴)        ingresso centrato e normalizzato per neurone (τ 1.000)
u  = P · z                         P fissa e sparsa: n_exp righe, fan_in ingressi a caso per riga,
                                   pesi ±1/√fan_in
h  = max(u − θ, 0)                 uscita rettificata, va a RewardOutput(normalizza=True)
θ ← θ + 0,01 · (1[u > θ] − f)      soglia per unità: resta accesa una frazione f dei cicli
```

θ parte da Φ⁻¹(1 − f), il quantile giusto se u fosse normale. La soglia è omeostatica e locale,
come quella dei neuroni del cubo (§4.2): ogni unità conosce solo la sua attività. P non impara.
Parametri: `Espansione(n_in, n_exp, fan_in=32, frazione=0.1, tau=1000, eta_soglia=0.01, seed)`,
`step(y)` restituisce h. Il test `test_espansione_soglia_omeostatica_e_xor` controlla che la
frazione accesa resti ~f e che su un XOR sintetico il d′ passi da < 1 sull'ingresso a > 3 su h.

## Come

Banco della prova 52 (`../2026-12-11-direzioni-deboli/`): stati del cubo registrati, e sopra
`Espansione` → `RewardOutput(normalizza=True)`, decisione negli ultimi 10 cicli del secondo
stimolo, R̄ per sequenza, decadimento su errore λ 0,1 se R̄ ≤ −0,8 (come la variante
"normalizza" della prova 52). 3 cubi × 2 semi (espansione 5000 + 10·cubo + uscita, uscita
4000 + 10·cubo + uscita).

- `espansione.py`: XOR con n_exp 1.000, 4.000, 16.000 × f 5%, 10%, 20% (fan_in 32), fan_in 8 e
  128 (n_exp 4.000, f 10%), R̄ comune; poi (`lancia.sh`) XOR con f 30% e 40%, e le regole del
  primo e del secondo stimolo sulle quattro configurazioni migliori, per vedere se l'espansione
  danneggia le regole facili. 138 apprendimenti, ~7 ore sul Pi. Per ogni run anche il d′ dello XOR
  sull'uscita dell'espansione (ultime 400 prove, cicli 50–60), da confrontare con lo 0,2–0,7 del
  cubo.
- `anello_esp.py`: conferma ad anello chiuso (cubo vivo → espansione → uscita) della
  configurazione scelta, con gli stessi semi del banco.

Si conta un caso come **imparato** solo se le ultime 200 prove sono ≥ 90% ("stabile"): alcuni
run toccano il 90% una volta e poi ricadono, quindi il primo passaggio sopravvaluta.

## Risultati

Tabelle complete in `risultati.txt`; figura `espansione_sintesi.png`.

![sintesi](espansione_sintesi.png)

1. **Con l'espansione l'uscita impara lo XOR.** Nella prova 52, senza espansione, 0 su 6 in tutte
   le varianti. Qui, casi stabili su 6 e mediana delle prove al 90%:

   | n_exp | f 5% | f 10% | f 20% | f 30% | f 40% |
   |---|---|---|---|---|---|
   | 1.000 | 5 / 6 (419) | 6 / 6 (444) | **6 / 6 (286)** | **6 / 6 (243)** | 6 / 6 (260) |
   | 4.000 | 6 / 6 (405) | 3 / 6 (627) | 6 / 6 (335) | 6 / 6 (278) | |
   | 16.000 | 3 / 6 (446) | 6 / 6 (348) | 6 / 6 (208) | | |

   Nei casi stabili tutte e quattro le sequenze sono giuste (0,96–1,00 ciascuna), non 3 su 4. Le
   curve partono dal caso e salgono a 95–100% fra le prove 150 e 500 (pannello a).
2. **Il d′ dello XOR spiega perché.** Sull'uscita dell'espansione è 3,0 con f 5%, 4,3 con 10%,
   5,3 con 20%, poi scende (4,6 con 30%, 3,8 con 40%); normalizzato per unità ha il massimo al 30%
   (6,9). Negli stati del cubo era 0,2–0,7. Non dipende da n_exp (pannello b): **1.000 unità
   bastano**, 4 volte meno dei neuroni del cubo. La zona buona è f 20–30%, dove anche
   l'apprendimento è più rapido e più regolare.
3. **fan_in**: 8 ingressi per unità sono pochi (4 su 6), 128 vanno bene (6 su 6, 349 prove) ma non
   meglio di 32.
4. **R̄ comune no**: 0 su 6, e di nuovo bloccato su 3 sequenze su 4. Con una sola media del premio
   la sequenza sbagliata non dà un segnale proprio; R̄ per sequenza resta la scelta giusta.
5. **Le regole facili restano, ma più lente.** Con f 20% la regola del primo stimolo è stabile 6 su
   6 con 1.000 e 16.000 unità, 5 su 6 con 4.000 (un caso fermo all'86%); quella del secondo 6 su 6
   ovunque. Ma servono circa il doppio delle prove che senza espansione: primo 259 contro 138,
   secondo 116 contro 52 (pannello d). L'espansione rimescola le direzioni lineari che il cubo già
   offriva, e l'uscita deve ritrovarle fra le combinazioni.
6. **Ad anello chiuso è identico.** Con il cubo vivo, l'espansione (1.000 unità, f 20%) e
   l'uscita ciclo per ciclo, XOR sui cubi 0, 1, 2 (`anello_esp.py`, versione `d762332`, ~36 minuti
   per run): 90% a 271, 108 e 154 prove, ultime 200 1,00, 1,00 e 0,99, uguale al banco blocco per
   blocco. Attività del cubo 0,32–0,33, tutti i neuroni vivi.

## Conseguenza

Una non linearità fissa e locale fra cubo e uscita basta per lo XOR: il cubo contiene
l'informazione, l'espansione la rende lineare. Configurazione consigliata: **1.000 unità, fan_in
32, f 20–30%**. Il prezzo è un apprendimento circa due volte più lento sulle regole che una lettura
lineare già risolve. Prossimo: dare all'uscita sia il cubo normalizzato sia l'espansione, così le
regole facili restano rapide e lo XOR diventa possibile; poi compiti con più di due stimoli.

## File

- `espansione.py`: il banco con l'espansione; `--tabella` stampa la tabella;
- `lancia.sh`: la seconda parte (f 30% e 40%, regole facili);
- `anello_esp.py`: conferma ad anello chiuso;
- `grafici.py` → `risultati.txt`, `espansione_sintesi.png`;
- `esp/espansione.jsonl`: un run per riga (accuratezza a blocchi da 50, prove al 90%, ultime 200,
  per sequenza, d′, frazione accesa); `anello/anello.jsonl`: i run ad anello chiuso con le
  decisioni prova per prova.
