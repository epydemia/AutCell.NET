# Esperimento 33, "conferma dei moduli" (bRain, fase B), 8 dicembre 2026

Versione: `30f2dc6` (branch `claude/brain-fase-b`), stesso modello delle prove 31–32
(`9b73997`). Backend Numba, EEG v4 solo come misura.

Hardware: Raspberry Pi 4 (vedi "Macchine" in `CLAUDE.md`), Python 3.14.4, NumPy 2.5.5,
Numba 0.68.1. 3 processi × 1 thread; 24 run in 4 ore e 24 minuti (13:18–17:42). Versione e
hardware sono in ogni riga di `conferma/conferma.jsonl`.

## Perché

Nella [prova 32](../2026-12-08-moduli-scala/README.md) i moduli 50/50 a 32³ hanno fatto
0,893, il record della batteria, ma solo sui semi 0 e 1. Le baseline precedenti sono state
confermate su semi nuovi prima di essere fissate (prove 27 e 30). Due domande:

- i moduli 50/50 reggono su semi mai visti?
- i moduli 25, i migliori a 16³ (0,864), fanno meglio anche a 32³? Non erano mai stati
  provati a quella scala.

## Impostazione

- **Reti** costruite come nelle prove 31–32 (`popolazioni.Mista`): moduli 50 (16 piani
  veloci su 32), moduli 25 (8 piani veloci) e la rete lunga pura come riferimento sugli
  stessi semi.
- **32³, semi 2 e 3**, mai usati a questa scala per queste reti. I semi 0–1 vengono dalle
  prove 30 (rete lunga pura, baseline 4) e 32 (moduli 50, mista 25).
- **Batteria** come le prove 29–32: S v2 + L. Le sigle sono spiegate nel
  [glossario](../../model.md#73-punteggi-glossario-delle-tabelle).

## Risultati

![sintesi](conferma_sintesi.png)

Tabella completa, con i valori per seme, in [`risultati.txt`](risultati.txt).

| rete | semi | (S v2 + L)/2 | seme peggiore | S v2 | L | accumulo | mem. lavoro | ritmo | MC300 | C2 | picco |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **moduli 50** | 2–3 (nuovi) | **0,895** | **0,891** | 0,85 | 0,94 | 0,93 | 0,91 | 0,98 | 64,0 | 152 | 0,06 |
| moduli 25 | 2–3 (nuovi) | 0,857 | 0,852 | 0,79 | 0,92 | 0,94 | 0,86 | 0,97 | 61,2 | 125 | **0,53** |
| lenta pura (lunga) | 2–3 (nuovi) | 0,814 | 0,812 | 0,68 | 0,95 | 0,94 | 0,91 | 0,99 | 54,6 | 86 | 0,31 |
| **moduli 50** | 0–3 | **0,894** | **0,890** | 0,86 | 0,93 | 0,91 | 0,91 | 0,98 | 64,0 | 154 | 0,07 |
| mista 25 (prova 32) | 0–1 | 0,860 | 0,856 | 0,77 | 0,95 | 0,90 | 0,96 | 0,99 | 57,2 | 121 | 0,06 |
| lenta pura (lunga) | 0–3 | 0,816 | 0,812 | 0,69 | 0,95 | 0,92 | 0,93 | 0,99 | 55,0 | 87 | 0,35 |
| baseline 4 (α J 2) | 0–1 | 0,789 | 0,775 | 0,67 | 0,90 | 0,79 | 0,92 | 0,99 | 49,3 | 95 | 0,25 |

Tutti a 32³. "Picco" è la quota massima della potenza in una riga spettrale, sulle tracce dei
compiti base e memoria. Nei run nuovi nessun neurone letto fermo o morto, nessuna deriva.
EEG 0.

![tracce](conferma_tracce.png)

**1. Moduli 50 confermati.** Sui semi nuovi fanno 0,900 e 0,891, come sui semi 0–1 (0,897 e
0,890). Su 4 semi la media è **0,894** e i semi stanno tutti fra 0,890 e 0,900. Sullo
stesso seme battono la rete lunga pura di +0,074–0,083, circa dieci volte la differenza fra
i semi. Memoria breve 0,86, memoria lunga 0,93, MC300 64: il guadagno sta tutto nella
memoria breve (S2 0,69 → 0,86), mentre quella lunga cala appena (0,95 → 0,93).

**2. A 32³ la metà è meglio di un quarto.** I moduli 25 fanno 0,857, 0,04 sotto i moduli
50 e circa come la mista 25. A 16³ era il contrario (0,864 contro 0,856). Con un quarto di
neuroni veloci la memoria breve resta a 0,79 (C2 125 contro 152) e la memoria di lavoro
scende a 0,86. Una spiegazione possibile, da verificare: nel cubo grande una lastra veloce di
8 piani è troppo sottile.

**3. Un'oscillazione nei moduli 25.** Sul seme 3 i moduli 25 hanno una riga di periodo
~120 cicli, con il 53% della potenza, in tutti e quattro i compiti (40–53%). È visibile
nelle tracce. È la stessa famiglia di oscillazioni collettive della rete lenta pura (prova
30, periodo ~40, e qui il seme 2, 31%). Con metà dei neuroni veloci lo spettro resta largo:
nelle tracce base e memoria la riga più forte non supera il 7% della potenza su nessun seme. Sembra che la popolazione
veloce smorzi il ritmo collettivo di quella lenta solo se è abbastanza grande.

## Conseguenze

- **Baseline 5: moduli 50/50 a 32³**, cioè due lastre, la veloce con i geni della rete
  breve e la lenta con quelli della rete lunga del GA. 0,894 su 4 semi, contro 0,816 della
  migliore rete pura e 0,789 della baseline 4.
- Prima del tag serve un modo di scriverla: oggi le due popolazioni sono costruite da
  codice (`popolazioni.py`) e la configurazione toml non le esprime. Proposta: una sezione
  `[popolazioni]` in config (tipo, quota, geni della seconda popolazione).
- Già in corso la [prova 34](../2026-12-08-moduli-isolati/): moduli isolati e lettura per
  modulo.
- Da provare: un GA sui due insiemi di geni più la quota e la forma dei moduli, moduli più
  piccoli e numerosi, fibre fra i moduli.

## Rigenerare

```
python conferma.py conferma 3       # 24 run, ~4,5 ore sul Pi a 3 processi (riprende da sola)
python grafici.py > risultati.txt   # legge anche i run delle prove 30 e 32
```
