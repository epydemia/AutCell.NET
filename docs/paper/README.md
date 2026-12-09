# Bozza di articolo

[`autcell-paper.md`](autcell-paper.md): il lavoro fatto finora (esperimenti 1–36) in forma
di articolo. È una bozza: autori da completare, bibliografia da verificare (volumi e pagine),
esperimento 37 (GA sulle due popolazioni) in corso e non incluso. [`autcell-paper.pdf`](autcell-paper.pdf) è la stessa
bozza impaginata.

Rigenerare (pandoc e Chromium di Playwright):

```
python figure/progressi.py; python figure/topologia.py
pandoc autcell-paper.md -s --embed-resources --resource-path=.:../esperimenti -c stile.css -o /tmp/paper.html
node pdf.js /tmp/paper.html autcell-paper.pdf      # da una cartella con playwright installato
```
