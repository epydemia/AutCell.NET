# Memory capacity: le reti "da EEG" ricordano meglio? 3 dicembre 2026

Versione: `920830f` (branch `claude/stimoli`), backend Numba, metrica
`autcell/analysis/memory.py` (memory capacity con readout ridge).

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), 4 processi × 1 thread Numba.
Versione e hardware sono salvati anche in ogni riga di `risultati.jsonl`.

## Perché

L'obiettivo del progetto non è solo un'attività che somigli a un EEG, ma una rete che
sappia **apprendere**. Primo passo: misurare quanta informazione sugli ingressi passati
una rete conserva, e se le reti "da EEG" (fondo 1/f, caos debole, trovate con la
membrana) sono migliori delle altre. La teoria del "bordo del caos" predice un massimo
di memoria vicino a λ = 0.

## Impostazione

- Corrente esterna (`Simulation.ext`, `docs/model.md` §3.5) su un 20% dei neuroni scelti
  a caso, con segno ±1 casuale; segnale u(t) uniforme in [−1, 1], indipendente a ogni
  ciclo; ampiezza = c · guadagno, con c = 0,3 e 1 (`net` è proporzionale al guadagno).
- Readout lineare (regressione ridge) da 1.000 neuroni a caso, allenato a ricostruire
  u(t − k) per k = 0…50; r²(k) su dati di test (ultimo 30%); **MC = Σ_{k=1..50} r²(k)**.
  Verifica su segnali sintetici: uno stato con gli ultimi 10 ingressi dà MC = 9,0;
  rumore puro 0,03.
- Reti 16³, 1.500 cicli senza ingresso, poi 6.000 con l'ingresso (500 scartati). λ
  misurato a parte, senza ingresso (`lyapunov_twin`, 400 cicli dopo 1.500).
- 12 reti × 3 semi × 2 ampiezze: famiglia A (pendenza 3,27, inibizione 65%, refrattario
  2,61) senza membrana con guadagno 3–12, A con membrana (inclusa la ricetta EEG del
  giro 4: guadagno 18, α 0,35), una A congelata (α 0,2), la famiglia B senza membrana
  e una B fortemente caotica.
- Script: `memoria.py`, `grafici.py`; dati `risultati.jsonl`; `log.txt`.

## Risultati

![memoria](memoria.png)

| rete | λ (senza ingresso) | MC, c = 0,3 | MC, c = 1 |
|---|---|---|---|
| A, guadagno 3 | −0,013 | 20,2 ± 1,4 | 17,6 ± 1,0 |
| **A, guadagno 4** | −0,012 | **25,5 ± 1,1** | **20,8 ± 1,2** |
| A, guadagno 6 (baseline) | +0,060 | 13,7 ± 2,6 | 14,3 ± 0,2 |
| A, guadagno 8 | +0,185 | 8,1 ± 2,4 | 9,9 ± 0,3 |
| A, guadagno 12 | +0,366 | 4,8 ± 1,0 | 7,5 ± 0,4 |
| A, guadagno 6, α 0,2 (congelata senza ingresso) | −0,012 | 8,3 ± 0,6 | 7,4 ± 0,6 |
| A, guadagno 12, α 0,5 | +0,111 | 8,0 ± 1,2 | 6,5 ± 0,6 |
| **A, guadagno 18, α 0,35 (ricetta EEG)** | +0,143 | **5,1 ± 1,3** | **3,4 ± 0,6** |
| A, guadagno 24, α 0,5 | +0,219 | 6,6 ± 0,2 | 4,4 ± 0,7 |
| A, guadagno 30, α 0,3 | +0,153 | 3,2 ± 0,5 | 2,2 ± 0,1 |
| B, guadagno 3,6 (baseline) | −0,013 | 11,2 ± 0,1 | 10,1 ± 0,1 |
| B, guadagno 14,3, α 0,5 (caotica) | +0,349 | 1,8 ± 0,2 | 3,4 ± 0,3 |

(media ± deviazione standard su 3 semi)

1. **La memoria cala in modo netto con il caos.** Il massimo (MC ≈ 25, cioè ingressi
   ricostruiti quasi perfettamente fino a ~15 cicli prima) è nelle reti **ordinate ma
   vive**, con λ appena sotto 0 (guadagno 3–4): attività 26–28%, nessun neurone fermo.
   Con il caos debole (λ 0,06–0,2) si scende a 8–14, con il caos forte a 2–7.
2. **La ricetta EEG ricorda poco**: MC 3–5, ricostruisce bene solo gli ultimi 1–3 cicli.
   Il guadagno alto che la membrana richiede per restare caotica rende la rete dominata
   dalla propria dinamica interna, e l'ingresso viene "coperto".
3. A parità di λ, le reti con membrana non ricordano meglio di quelle senza (A guadagno
   8, λ 0,19: MC 8–10; A guadagno 24 α 0,5, λ 0,22: MC 4–7). La memoria della membrana
   (τ di 2–3 cicli) è troppo corta per contare.
4. Anche la rete "congelata" senza ingresso (α 0,2) ha MC ≈ 8: guidata dall'ingresso
   risponde in modo quasi lineare, e la membrana lenta le dà qualche ciclo di memoria.

## Interpretazione e cautele

- È il risultato classico del reservoir computing (echo state networks): la memoria
  lineare è massima per dinamiche **contrattive**, appena dal lato ordinato del bordo del
  caos, non dentro il caos. In questo senso il "bordo" c'è (λ ≈ 0), ma il massimo cade
  dal lato ordinato, mentre la fitness EEG cerca λ 0,02–0,2 e quindi spinge lontano dal
  massimo di memoria.
- La memory capacity misura solo la **memoria lineare**. I compiti che richiedono
  calcoli non lineari sugli ingressi passati (es. NARMA, XOR ritardato, la "information
  processing capacity" di Dambre et al. 2012) favoriscono un po' più di non linearità,
  spesso più vicino a λ = 0. Va misurato.
- λ è misurato senza ingresso; un ingresso forte può ridurre il caos (l'ingresso
  "trascina" la rete). Le reti A con guadagno 3–4 vanno ricontrollate: senza ingresso
  sono vive (attività ~27%) ma con λ negativo, quindi forse tendono lentamente a un
  punto fisso.
- Hebb resta attivo durante la misura: i pesi cambiano anche per effetto dell'ingresso.
- 16³, 3 semi, un solo tipo di ingresso e di readout.

## Prossimi passi

1. Compiti non lineari (NARMA-10, XOR ritardato) sulle stesse reti, per vedere se il
   massimo si sposta verso λ ≈ 0 o oltre.
2. Cercare reti che uniscano **spettro da EEG e memoria**: ad esempio un GA con fitness
   = EEG v4 × MC normalizzata, oppure partire dalle reti ordinate con molta memoria
   (guadagno 3–4) e vedere che spettro hanno e se la membrana le rende "da EEG".
3. Apprendimento non supervisionato vero: pattern ripetuti e plasticità di Hebb (la
   memoria qui è dinamica, non nei pesi).
