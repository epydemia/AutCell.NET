"""Spettri e tracce dei casi chiave: dove v3 e v4 sono d'accordo e dove no."""
import os, sys, json
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eegscore4 as v4
CASI = sys.argv[1].split(",") if len(sys.argv) > 1 else [
    "8aa9fcf6e1_s1", "8aa9fcf6e1_s2", "8aa9fcf6e1_s3", "c97c364bfe_s2", "c97c364bfe_s3", "a217b9d510_s0",
    "7f45e0ff6f_s0", "4e3e63a1b2_s0", "82dd672a2d_s0", "e1aab71249_s3", "db9959b0f4_s3", "8aa9fcf6e1_s0"]
OUT = sys.argv[2] if len(sys.argv) > 2 else "spettri.png"
T = np.load(os.path.join(HERE, "tracce.npz")); R = {r["name"]: r for r in map(json.loads, open(os.path.join(HERE, "rivalutazione.jsonl")))}
n = len(CASI); fig, ax = plt.subplots(n, 2, figsize=(12, 2.0 * n), gridspec_kw=dict(width_ratios=[1, 2]))
for i, k in enumerate(CASI):
    x = T[k].astype(float)[1500:]; tt = np.arange(len(x)); d = x - np.polyval(np.polyfit(tt, x, 1), tt)
    L = 1024; w = np.hanning(L)
    P = np.mean([np.abs(np.fft.rfft(d[j:j + L] * w)) ** 2 for j in range(0, len(d) - L + 1, L // 2)], axis=0); f = np.fft.rfftfreq(L)
    r = R[k]; m = f > 0
    ax[i, 0].loglog(f[m], P[m], lw=1); ax[i, 0].axvspan(v4.LOW[0], min(v4.LOW[1], r["fpeak"] / 2), color="orange", alpha=.2)
    fr = np.array([0.003, 0.3]); ax[i, 0].loglog(fr, P[m][2] * (fr / f[3]) ** -1.5, "k:", lw=.8)
    ax[i, 0].set_title(f"{k}  v3={r['eeg3']:.2f} v4={r['eeg4']:.2f}  β={r['beta']:.2f} βb={r['beta_low']:.2f}", fontsize=8)
    ax[i, 1].plot(np.arange(1500, 5000), x, lw=.5); ax[i, 1].set_title(f"g={r['gain']:.1f} α={r['alpha']:.2f} λ={r['lyap']:+.3f}", fontsize=8)
    ax[i, 0].tick_params(labelsize=7); ax[i, 1].tick_params(labelsize=7)
plt.tight_layout(); plt.savefig(os.path.join(HERE, OUT), dpi=90)
