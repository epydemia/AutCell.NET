import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
rs = [json.loads(l) for l in open("robust/risultati.jsonl") if json.loads(l)["key"] != "ff6722ca48"]
keys = sorted({r["key"] for r in rs}, key=lambda k: next(r["ind"]["gain"] for r in rs if r["key"] == k))
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for j, k in enumerate(keys):
    rr = sorted((r for r in rs if r["key"] == k), key=lambda r: r["seed"]); i = rr[0]["ind"]
    lab = f"g={i['gain']:.0f} α={i['alpha']:.2f} w={i['w_mean']:.2f}"
    x = [r["seed"] + (j - 2) * 0.08 for r in rr]
    ax[0].plot(x, [r["eeg"] for r in rr], "o", label=lab)
    ax[1].plot(x, [r["lyap"] if np.isfinite(r["lyap"]) else -0.05 for r in rr], "o", label=lab)
ax[1].axhspan(0.02, 0.2, color="g", alpha=.12, label="caos debole")
ax[0].set(xlabel="seme casuale", ylabel="punteggio EEG (senza cancello)", title="Somiglianza EEG per seme", xticks=[1, 2, 3, 4], ylim=(-0.05, 1.05))
ax[1].set(xlabel="seme casuale", ylabel="λ (−0,05 = congelata)", title="Caos per seme", xticks=[1, 2, 3, 4])
ax[0].legend(fontsize=8); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig("robust/robustezza.png", dpi=110)
