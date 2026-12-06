# Showcase: AutCell per chi non è del mestiere

Una pagina (`index.html`) e un video narrato di 2'37" che mostrano cosa fa una rete AutCell:
i tre regimi (spenta, caotica, al bordo del caos), il gioco della memoria (ricordare un colore
per centinaia di cicli) e il metronomo (continuare un ritmo nel silenzio).

Idee per demo interattive future: [`IDEE.md`](IDEE.md).

Versione: branch `claude/showcase`, dalla `614a017`. Hardware: Raspberry Pi 4, Python 3.14.4,
NumPy 2.5.5, Numba 0.68.1; voce Piper `it_IT-paola-medium`, montaggio con PIL e ffmpeg.

## Rigenerare

```
python dati.py dati                 # simula le scene → dati/ (16 MB; metronomo R_off 0,94, memoria 0,98)
G=../esperimenti/2026-12-05-ga-batteria/ga8/generazioni.jsonl   # il GA della prova 21, mostrato nel video
SCALA=1 CRF=23 python video.py dati $G autcell_showcase.mp4          # 720p (~8 MB)
SCALA=1.5 CRF=17 python video.py dati $G autcell_showcase_1080p.mp4                 # 1080p poco compresso, per YouTube (~40 MB)
```

I video e i dati non sono nel repository (si rigenerano). La pronuncia scelta da Daniele è
"Àut-cèll" (nel testo della narrazione, dizionario `VOCE` di `video.py`).
