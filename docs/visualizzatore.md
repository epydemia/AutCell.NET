# Visualizzatore 3D in tempo reale

Richiesto da Daniele il 4 dicembre 2026, sul modello del visualizzatore OpenGL del progetto
originale (`ViewPortOpenGL/ViewPortWindow.cs`).

```
autcell view configs/ga7-migliore.toml                # porta 8765, tutte le interfacce
autcell view configs/default.toml --set 'grid.shape=[16,16,16]' --port 9000
```

Poi aprire `http://<indirizzo del computer>:8765` nel browser, anche da un altro dispositivo
della rete locale (Mac, telefono). Ctrl-C ferma il server.

Se da un altro dispositivo la pagina resta in caricamento, è quasi sempre il firewall del
computer che fa girare il server (sul Pi: ufw con ingresso DROP e solo SSH permesso). Le
regole da aggiungere, o il tunnel SSH in alternativa, sono nel README ("Visualizzatore 3D in
tempo reale").

## Cosa mostra

- **Cubo 3D**: ogni neurone è un punto, arancione se eccitatorio e azzurro se inibitorio, più
  luminoso quanto più è attivo (fino al bianco con un alone). Si ruota trascinando, si
  zooma con la rotellina; un clic su un neurone apre i dettagli (attività, soglia,
  membrana, sinapsi e somma dei pesi eccitatori e inibitori in ingresso, se riceve il
  compito o il talamo).
- **Mostra**: tutto (trasparenza secondo l'attività), una sezione (piano scelto in
  primo piano, il resto in trasparenza; asse x, y o z e posizione) oppure solo il 10% più
  attivo.
- **Colore**: attività, tipo, soglia o membrana (soglia e membrana normalizzate tra minimo e
  massimo del fotogramma).
- **Velocità**: 1×, 10×, 100× cicli per fotogramma (al massimo 25 fotogrammi al secondo);
  pausa.
- **Ingresso esterno**, come negli esperimenti 17–18: il compito (u bianco sul 20% dei
  neuroni, ampiezza · guadagno) e il talamo (rumore di Ornstein-Uhlenbeck sul 50% dei
  neuroni, ampiezza k · guadagno, memoria τ), attivabili e regolabili dalla pagina.
- **Pannello**: attività media, CV dell'elettrodo sugli ultimi 2.000 cicli, cicli al
  secondo, frazione di neuroni vivi; la sezione vista dall'alto; la traccia
  dell'"elettrodo" (attività media dei neuroni senza ingresso del compito, come negli
  esperimenti) e il suo spettro log–log.

## Come funziona

`autcell/viewer/server.py` usa solo la libreria standard: un `ThreadingHTTPServer` serve la
pagina (`index.html`, disegno su canvas 2D senza librerie esterne), le informazioni statiche
(`/api/info`: forma, segno dei neuroni, maschere degli ingressi), i fotogrammi in streaming
con Server-Sent Events (`/api/stream`: il campo scelto a 8 bit in base64 e l'elettrodo di
ogni ciclo), i dettagli di un neurone (`/api/neuron?i=`) e i comandi (`POST /api/control`).
La simulazione gira in un thread a parte.

Il segno dei neuroni non è salvato nello stato: si ricostruisce dai pesi (`w[a, i]` è il peso
dal neurone `i + d_a`), vedi `neuron_sign`.

Prestazioni: a 16³ (4.096 neuroni) la pagina disegna fluida. La velocità massima è 25
fotogrammi al secondo × cicli per fotogramma; sul Pi 4, con un esperimento che occupava i 4
core, a 10× faceva circa 70 cicli al secondo. Oltre ~10.000 neuroni la pagina
disegna i punti come quadratini e conviene la vista "sezione".

`configs/ga7-migliore.toml` è la rete migliore del GA sulle prestazioni (esperimento 18),
identica a quella dei run del GA.
