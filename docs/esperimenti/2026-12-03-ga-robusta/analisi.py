"""Analisi del giro 5: transitorio a 32³, deriva nella finestra di misura, geni dei migliori.

Uso: python analisi.py   (dalla cartella dell'esperimento, dopo ga5.py)
Stampa le statistiche del report e salva transitorio.png.
"""
import json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt

S = [json.loads(l) for l in open("ga5/semi.jsonl")]
T = np.load("ga5/tracce.npz")   # tracce compresse (rigenerabili con ga5.py)
I = [json.loads(l) for l in open("ga5/individui.jsonl")]
vive = [r for r in S if "eeg" in r]
print(f"run: {len(S)}, con punteggio EEG: {len(vive)}, congelate: {sum(r.get('motivo') == 'congelata' for r in S)}")

# 1. deriva: spostamento della media tra l'inizio (1.500–4.000) e la fine (7.000–10.000) della
#    finestra di misura, in deviazioni standard della parte finale
der, eeg, fit, lam = [], [], [], []
for r in vive:
    x = T[f"{r['key']}_s{r['seed']}"].astype(float)
    a, b = x[1500:4000], x[7000:]
    der.append((a.mean() - b.mean()) / max(b.std(), 1e-9)); eeg.append(r["eeg"]); fit.append(r["fit"]); lam.append(r["lyap"])
der, eeg, fit, lam = map(np.array, (der, eeg, fit, lam))
print(f"|deriva| > 2 std: {int((abs(der) > 2).sum())} su {len(der)}")
for th in (0.5, 0.8):
    m = eeg >= th
    print(f"EEG ≥ {th}: {int(m.sum())} run, con deriva > 2 std {int((abs(der[m]) > 2).sum())}")
m = fit >= 0.8
print(f"fitness del seme ≥ 0,8 (EEG × cancello): {int(m.sum())} run, con deriva > 2 std {int((abs(der[m]) > 2).sum())}")
ok = (fit >= 0.8) & (abs(der) <= 2)
print(f"fitness del seme ≥ 0,8 e senza deriva: {int(ok.sum())} run")
print(f"λ dei run con EEG: mediana {np.nanmedian(lam):.2f}, quota in 0,02–0,2: {np.mean((lam >= 0.02) & (lam <= 0.2)):.2f}")

# 2. transitorio: in quanti cicli l'attività arriva al livello finale (entro 1 std della parte finale)
fine_tr = []
for r in vive:
    x = T[f"{r['key']}_s{r['seed']}"].astype(float)
    b = x[7000:]; sm = np.convolve(x, np.ones(200) / 200, mode="valid")
    fuori = np.where(abs(sm - b.mean()) > b.std())[0]
    fine_tr.append(fuori[-1] + 200 if len(fuori) else 0)
fine_tr = np.array(fine_tr)
print(f"fine del transitorio (media mobile 200 entro 1 std dal livello finale): mediana {np.median(fine_tr):.0f} cicli, "
      f"quota oltre 1.500: {np.mean(fine_tr > 1500):.2f}, oltre 4.000: {np.mean(fine_tr > 4000):.2f}")

# 3. geni dei 10 migliori (minimo e media − std): inibizione al limite?
for nome, k in (("minimo", "fitness"), ("media − std", "media_meno_std")):
    top = sorted(I, key=lambda r: -r[k])[:10]
    print(f"top 10 per {nome}: inibizione {[round(r['ind']['inh'], 2) for r in top]}")

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].hist(fine_tr, bins=40, color="#2a7ab9"); ax[0].axvline(1500, color="r", label="scarto usato (1.500)")
ax[0].set(xlabel="ciclo in cui finisce il transitorio", ylabel="run", title="Transitorio a 32³"); ax[0].legend()
ax[1].scatter(der, eeg, s=8, c=np.where(fit >= 0.8, "#d9534f", "#2a7ab9"))
ax[1].axvline(2, color="k", ls=":"); ax[1].axvline(-2, color="k", ls=":")
ax[1].set(xlabel="deriva nella finestra (std della parte finale)", ylabel="punteggio EEG v4",
          title="Punteggio EEG e deriva (rosso: fitness del seme ≥ 0,8)"); ax[1].set_xscale("symlog")
plt.tight_layout(); plt.savefig("transitorio.png", dpi=100)
