# Prova 55: pausa lunga fra i due stimoli (Kaggle, in corso)

**Versione**: branch `claude/pausa-lunga` (il commit esatto è scritto in ogni riga dei risultati).
**Hardware**: Kaggle, 2 × Tesla T4, JAX (un processo per GPU, `BatchSimulation` con 3 semi insieme).
**Rete**: baseline 7 (`configs/baseline7.toml`) a 16³, semi 0–5.

## Obiettivo e perché

Nelle prove 52–54 i due stimoli sono separati da 20 cicli: l'uscita impara la regola del primo
stimolo (con `normalizza`) e, con lo strato di espansione, lo XOR. Ma 20 cicli sono poca memoria.
Qui si chiede:

1. **Quanto dura la memoria del primo stimolo?** Con pausa 20, 60 e 150 cicli, l'uscita impara
   ancora la regola del primo stimolo e lo XOR? E il d′ del primo stimolo, misurato sia alla fine
   della pausa sia durante il secondo stimolo, come cala con la pausa?
2. **Leggere insieme cubo ed espansione** tiene la rapidità della lettura lineare sulle regole che
   il cubo già separa (prova 52: primo stimolo in ~140 prove) e lo XOR dell'espansione (prova 53),
   invece di pagare il rallentamento di due volte della sola espansione?

Il 32³ della prova 54 non ha cambiato nulla, quindi si resta a 16³ e si usa la GPU per allungare
il compito.

## Il meccanismo nuovo: lettura "cubo ×c + espansione"

L'uscita riceve gli stati del cubo e le uscite dell'espansione (`Espansione`, 1.000 unità,
fan_in 32, f 20%, model.md §4.8) affiancati: z = [c · y_norm, h_norm], dove ogni componente è
centrata e divisa per la sua deviazione standard mobile (τ 1.000, come `normalizza`) e la parte del
cubo è moltiplicata per un peso c; poi `RewardOutput(normalizza=False)`.

Perché: con la sola espansione la direzione "primo stimolo", che il cubo offre già come una
direzione lineare, va ritrovata fra le combinazioni rettificate, e l'apprendimento è due volte più
lento (prova 53); con il cubo accanto l'uscita può usare quella direzione direttamente e prendere
dall'espansione solo l'interazione per lo XOR. Il peso serve perché il passo di `RewardOutput` è
η/s con s la media di |x|²: con c = 1 i 4.096 ingressi del cubo portano l'80% di |x|², il passo
sulle direzioni dell'espansione diventa 5 volte più piccolo e lo XOR non si impara (prova 56: 1 su
6). Sul banco della prova 52 (prova 56) c = 0,5 dà lo XOR in 240 prove e il primo stimolo in 125,
c = 0,25 in 158 e 159: meglio sia del cubo da solo (primo 138, XOR mai) sia dell'espansione da sola
(primo 259, XOR 286). Qui si provano c = 0,5 e 0,25.

## Come

`pausa.py`: A o B per 20 cicli, pausa P (20, 60, 150), A o B per 20, pausa finale 20 (fissa: cambia
solo il ritardo); stimoli sul 10% dei neuroni, ampiezza 0,3 · gain; stesse sequenze casuali e semi
delle prove 52–54. 1.500 prove per pausa. Su ogni cubo 16 strati d'uscita imparano in parallelo
ad anello chiuso: 4 letture (cubo, espansione, cubo ×0,5 + espansione, cubo ×0,25 + espansione) × 2 regole (primo, XOR) × 2 semi
d'uscita. Decisione negli ultimi 10 cicli del secondo stimolo, R̄ per sequenza, decadimento su
errore λ 0,1 se R̄ ≤ −0,8. d′ lungo la differenza delle medie sulle ultime 400 prove.

**Controllo** (Pi, 16³, cubo 0, pausa 20, 120 prove): la lettura "cubo" tocca il 90% del primo
stimolo a 115 prove come nella prova 52, e la lettura "espansione" dà le stesse accuratezze della
prova 53 blocco per blocco; le letture pesate danno le accuratezze di `unione.py` della prova 56
(a meno di una prova qua e là: lì gli stati sono registrati in float16).

Quaderno: `kaggle_pausa.ipynb` (clona il branch, lancia tutto, impacchetta `pausa.zip`).

## Risultati

In attesa dei risultati da Kaggle.
