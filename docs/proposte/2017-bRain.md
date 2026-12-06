# bRain (2017): proposta originale del proprietario

Documento originale: [`2017-bRain.doc`](2017-bRain.doc) (Word 97, marzo–dicembre 2017).
Qui sotto un riassunto delle idee e di cosa c'entrano con AutCell.NET (dicembre 2026).

## Le idee

1. **Ecologia invece di fitness fissa.** Una popolazione di reti ("pioggia di cervelli")
   vive in un ambiente di problemi-preda. Risolvere un problema dà energia proporzionale
   alla sua complessità; neuroni, collegamenti e sinapsi consumano energia. Le prede
   mangiate si estinguono, quindi una rete che sa fare una sola cosa muore di fame se non
   impara problemi più complessi. Si premiano insieme generalità e semplicità, con
   "compatibilità verso il basso" (non si dimenticano i compiti vecchi). Dinamica
   preda–predatore alla Volterra; riproduzione in "spore" quando la popolazione si dimezza.
2. **Multiverso.** Un algoritmo genetico di secondo livello sui parametri degli universi
   (costi energetici, regole); un universo che dopo N generazioni non produce reti capaci
   viene distrutto e rimpiazzato da incroci dei migliori.
3. **Embriologia.** La rete cresce da una cellula seguendo il genoma, con geni regolatori;
   anche le regole di espressione possono mutare (non solo l'unità morfologica).
   Crescita e divisione dipendono dall'energia disponibile.
4. **Connessioni asimmetriche e irregolari.** I rami crescono come grafi (Plant, Dewdney);
   un ramo si collega a un soma con probabilità volume del soma / volume della cella.
   Un neurone che invia un assone non ne riceve necessariamente uno: diverso dall'intorno
   cubico simmetrico di WinAutcell.
5. **Ritardi di conduzione.** Lo stimolo di un neurone al livello `lv` dell'intorno arriva
   dopo `lv` cicli (sub `sequenza`, `tempi`, `attivaneurone` in appendice 2), per poter
   memorizzare sequenze (es. note musicali).

## Rapporto con AutCell.NET (dicembre 2026)

- Punto 5: i ritardi per livello c'erano già (`docs/model.md` §2), ma tutti gli
  esperimenti fino al 22 usavano 1 livello, quindi ritardo 1 ovunque (correzione del
  6 dicembre: prima qui era scritto che i ritardi mancavano). Con 2–3 livelli la rete genera
  ritmi propri, regolari come un orologio ([esperimento 23](../esperimenti/2026-12-06-ritardi/README.md));
  l'effetto sui compiti è l'esperimento 24. Lo scopo originale, memorizzare sequenze, non
  è ancora stato misurato con un compito apposta.
- Punto 1: la svolta dell'[esperimento 14](../esperimenti/2026-12-04-carico/README.md)
  (premiare le reti che eseguono meglio i compiti) va in questa direzione; mancano il costo
  per sinapsi/neurone e l'esaurimento delle prede (un curriculum automatico).
- Punti 2–4: cambi grossi di modello (crescita, topologia diretta), non ancora affrontati.
