# Idee per le demo interattive dello showcase

Demo da fare in futuro, per chi non è del mestiere. Ogni idea dice che cosa mostra, come
funzionerebbe e che cosa va verificato prima di costruirla. Nessuna è ancora iniziata.

## 1. "Batti un ritmo, la rete lo prosegue" (proposta il 6 dicembre)

**Che cosa mostra.** L'utente batte un ritmo, anche sincopato. Quando smette, la rete lo
continua da sola. È la versione interattiva del metronomo dello showcase, che prosegue
solo un battito regolare nel silenzio (compito `rhythm`, R nel silenzio 0,94–0,99).

**Come funzionerebbe.**
1. L'utente batte per 2–4 battute (tasto, tocco o microfono); ogni colpo entra nella rete
   come impulso su un canale di ingresso.
2. Mentre batte, un lettore lineare (ridge, come nei compiti) impara in tempo reale a
   prevedere "arriva un colpo al prossimo passo".
3. Quando smette, la previsione del lettore rientra nella rete come ingresso (anello
   chiuso, come la generazione di segnali di Jaeger con le echo state network), e la
   rete prosegue il ritmo.
4. Si sentono i colpi (Web Audio) e si vede la rete 3D pulsare, con i colpi dell'utente e
   quelli della rete in colori diversi.
5. Misura onesta sullo schermo: per quante battute la rete tiene il ritmo, contro un
   controllo senza rete (il lettore che vede solo l'ingresso non può proseguire).

**Dove gira.** Nel browser: il modello portato in JavaScript a 16³ (4.096 neuroni) va in
tempo reale anche su un telefono, non dipende dal Pi e si condivide con un link. Il
porting va confrontato con NumPy sugli stessi semi, come per i backend.

**Da verificare prima.**
- Un ritmo sincopato chiede di ricordare tutta la battuta (8–16 passi, 100–200 cicli),
  non solo il periodo: le reti con α 0,1–1 tengono la memoria di lavoro fino a 700 cicli,
  quindi è plausibile ma non provato.
- L'anello chiuso può divergere o spegnersi: prova di fattibilità in Python (ritmi di
  8–16 passi, quante battute tiene) prima di costruire la pagina.
