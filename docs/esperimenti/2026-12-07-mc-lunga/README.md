# Esperimento 28, "MC lunga" (bRain, sesto passo), 7 dicembre 2026

Versione: `bf30132` (branch `claude/mc-lunga`). Il primo lancio (`46f1547`, 3 processi) ha
esaurito la memoria del Pi durante i run a 32³ ed è stato fermato prima che finisse un
run; `bf30132` cambia solo il controllo (sfasa i bersagli invece di copiare gli stati,
stesse coppie stato–bersaglio). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 2 processi × 1 thread; 25 run in 2 ore e 23 minuti (07:17–09:40). Versione
e hardware sono in ogni riga di `mc_lunga/mc_lunga.jsonl`.

## Perché

La memory capacity (MC) della batteria usa ritardi 1–50 e 1.000 neuroni letti su 7.000
cicli: non può superare 50, e nelle prove 26 e 27 molte reti ci erano già vicine (47–50).
Inoltre i compiti brevi S contano la MC solo fino a 25. Serviva un metro più lungo per
distinguere le reti con i ritardi, e per capire se la memoria è limitata dalla rete o dal
lettore.

## Impostazione

- **Ingresso** come nel compito base: u uniforme in [−1, 1] sul 20% dei neuroni, ampiezza
  0,3 · guadagno. 1.000 cicli di riscaldamento, poi **30.000 registrati**.
- **Lettori**: 4.000 neuroni scelti a caso fra tutti (a 16³ quasi tutta la rete, 4.096),
  sottoinsiemi annidati di 500, 1.000, 2.000 e 4.000; ridge 1e-4, 70/30 nel tempo, come
  sempre.
- **Misure**: r²(k) di u(t−k) per k 0–300 (MC50, MC100, MC300 = somme da 1 a 50, 100,
  300); capacità non lineare di grado 2 (C2, come Dambre et al. 2012): Legendre P2(u(t−i))
  e prodotti u(t−i)·u(t−j) per 0 ≤ i < j ≤ 20, 231 bersagli. Il tetto teorico della
  capacità totale (tutti i gradi) è il numero di neuroni letti.
- **Controllo**: stati e bersagli sfasati di metà serie. **Verifica**: MC50 con 1.000
  neuroni sui primi 7.000 cicli, il protocollo della batteria.
- **Reti** (16³, semi 0–2): α 0,1–1 con M0, J2, J4, M4 J2; prestazioni η 0,5 con M0, J2,
  M4 (M = connessioni lontane, prova 26; J = ritardi eterogenei, prova 27). A 32³ (semi
  0–1) α 0,1–1 M0 e J2 (la baseline 4).

## Risultati

![sintesi](mc_lunga_sintesi.png)

Tabella completa (con i valori per seme) in [`risultati.txt`](risultati.txt).

| rete | lato | MC50 (vecchia) | MC300, 1.000 letti | MC300, 4.000 letti | di cui oltre 50 | C2, 1.000 | C2, 4.000 |
|---|---|---|---|---|---|---|---|
| α 0,1–1 M0 | 16³ | 20,4 | 25,4 | 26,5 | 6,0 | 59 | 78 |
| α 0,1–1 J2 | 16³ | 33,2 | 37,3 | 40,6 | 7,4 | 100 | 142 |
| α 0,1–1 J4 | 16³ | 42,4 | 54,4 | 59,6 | **17,2** | 124 | 178 |
| α 0,1–1 M4 J2 | 16³ | 37,8 | 43,7 | 47,5 | 9,7 | 116 | 175 |
| prestazioni η 0,5 M0 | 16³ | 31,3 | 33,4 | 35,2 | 3,9 | 123 | 150 |
| prestazioni η 0,5 J2 | 16³ | **49,1** | **58,7** | **64,5** | 15,3 | **204** | **226** |
| prestazioni η 0,5 M4 | 16³ | 45,2 | 46,4 | 50,7 | 5,5 | 197 | 224 |
| α 0,1–1 M0 | 32³ | 25,1 | 34,9 | 37,6 | 12,6 | 60 | 86 |
| **α 0,1–1 J2 (baseline 4)** | 32³ | 39,2 | 49,8 | 56,2 | **17,0** | 95 | 145 |

MC50 e "oltre 50" con 4.000 neuroni letti. Controllo: MC300 0,03–0,07, C2 0,02–0,04 in
ogni run, cioè l'errore di stima è trascurabile. Nessun neurone letto fermo, nessun
neurone morto.

**Verifica**: la MC50 sul protocollo della batteria torna quella delle prove 26–27 entro
±1,5 in 22 run su 25 (es. 32³ J2: 31,4 / 33,2 contro 32,2 / 33,2). Le tre eccezioni sono reti
α su semi che oscillano (J2 seme 2: 17,7 contro 23,5; J4 seme 1: 31,4 contro 23,9; M4 J2
seme 2: 27,3 contro 31,4): nella rete α la MC su 7.000 cicli cambia da una finestra
all'altra di qualche unità. Le misure su 30.000 cicli sono più stabili.

![tracce](mc_lunga_tracce.png)

Le tracce (seme 0, ultimi 5.000 cicli) non hanno derive: media identica nelle due metà in
tutti i 25 run. Sotto ingresso continuo si vedono le oscillazioni già note: periodo ~16
nella α con J4 e con M4 J2, periodo 5 nella rete delle prestazioni senza ritardi
eterogenei. Nuova un'alternanza di periodo 2 (riga a 0,5 cicli⁻¹) nelle reti con J2,
forte nella rete delle prestazioni J2 seme 0 (73% della potenza), più debole nella α J2
(20–27%).

**1. Il metro vecchio nascondeva molto, e in modo diverso nelle diverse reti.** Con il metro
lungo la classifica cambia: la rete delle prestazioni con J2 arriva a **MC300 64,5**, la α
con J4 a 59,6, la baseline 4 a 32³ a **56,2** (era 39 con la misura vecchia). Le curve r²(k)
hanno due forme. Le reti delle prestazioni hanno una **memoria a scalino**: r² ≈ 1 fino a
un ritardo, poi un crollo netto (J2: ricordo perfetto fino a ~50 cicli, poi niente oltre
80). Le reti α hanno una **coda lunga**: r² cala prima ma resta sopra 0,03 fino a ~200
cicli. Oltre il ritardo 50 la α J2 a 32³ conserva 17 unità di MC, la rete delle
prestazioni M0 meno di 4.

**2. Il limite è la rete, non il lettore.** Da 1.000 a 4.000 neuroni letti la MC300 sale
solo del 4–13%. Con i neuroni letti cresce invece la capacità non lineare: nelle reti α C2
quasi raddoppia tra 500 e 4.000 e non si ferma; nelle reti delle prestazioni con J2 e M4
si ferma a ~225, ed è lì che la rete satura.

**3. I ritardi aggiungono capacità, non la spostano.** A parità di neuroni letti, J2 alza
insieme la memoria lineare e quella non lineare (α 16³: MC300 26,5 → 40,6, C2 78 → 142;
32³: 37,6 → 56,2 e 86 → 145). Nessuno scambio fra lineare e non lineare. Lo scambio che
c'è (prove 26–27) è con la memoria **lunga** (centinaia di cicli, nella soglia e nella
membrana), non con queste capacità.

**4. La scala aiuta soprattutto la coda.** Da 16³ a 32³ la α J2 passa da MC50 33,2 a 39,2,
ma da MC300 40,6 a 56,2: la parte oltre 50 più che raddoppia (7,4 → 17,0). Più neuroni
lenti tengono più a lungo.

**5. EEG.** Un run sopra 0,5: α J4 seme 0, **0,81**, il valore più alto della fase bRain. È
l'oscillazione di periodo ~16 cicli della prova 27 (picco a 0,06 cicli⁻¹), vista qui sotto
ingresso continuo: una riga stretta su un fondo piatto, non un fondo 1/f. Media su tutti i
run 0,03.

## Conseguenze

- **Il punteggio S della batteria va rivisto**: conta la MC solo fino a 25 (`min(MC/25, 1)`)
  e la misura fino a 50, quindi non vede né la differenza fra MC 30 e 64 né la coda lunga.
  Proposta: nella batteria MC300 con 1.000 neuroni su 30.000 cicli, normalizzata su un
  tetto nuovo (es. 60), e C2 al posto di QC + XC.
- La rete delle prestazioni con J2 ha la memoria breve più grande (64,5) ma perde quella
  lunga (prova 27): un GA con i geni dei ritardi dovrà cercare un compromesso, ed è qui che
  la misura nuova serve.
- La baseline 4 (α J2 a 32³) è la rete con la coda più lunga: memoria breve 56, memoria di
  lavoro 0,89 a 400–700 cicli. È la candidata più equilibrata.
- Le reti α oscillano su alcuni semi, e allora la MC su finestre corte è rumorosa: le
  misure nuove vanno fatte su serie lunghe.

## Rigenerare

```
python mc_lunga.py mc_lunga 2      # 25 run, ~2,5 ore sul Pi a 2 processi (riprende da sola; 3 processi esauriscono la memoria a 32³)
python grafici.py > risultati.txt  # tabelle e grafici; per la verifica legge anche le prove 26 e 27
```
