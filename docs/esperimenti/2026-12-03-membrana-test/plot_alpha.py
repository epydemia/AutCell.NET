import sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def welch(x, L=512):
    x = x - np.polyval(np.polyfit(np.arange(len(x)), x, 1), np.arange(len(x)))
    w = np.hanning(L); segs = [x[i:i+L]*w for i in range(0, len(x)-L+1, L//2)]
    return np.fft.rfftfreq(L), np.mean([np.abs(np.fft.rfft(s))**2 for s in segs], axis=0)
files = sys.argv[2:]; out = sys.argv[1]
fig, ax = plt.subplots(len(files), 2, figsize=(14, 2.6*len(files)), gridspec_kw={"width_ratios": [3, 1]})
for i, (f, lab) in enumerate(p.split("=", 1) for p in files):
    x = np.load(f)[500:]
    ax[i, 0].plot(np.arange(500, 4000), x, lw=.5); ax[i, 0].set_title(lab, fontsize=10, loc="left"); ax[i, 0].set_ylabel("attività")
    fr, P = welch(x); ax[i, 1].loglog(fr[1:], P[1:]); ax[i, 1].grid(alpha=.3, which="both")
    ref = P[2] * (fr[1:]/fr[2])**-1.0; ax[i, 1].loglog(fr[1:], ref, "k--", lw=.7, label="1/f")
ax[-1, 0].set_xlabel("ciclo"); ax[-1, 1].set_xlabel("frequenza (cicli⁻¹)"); ax[0, 1].legend(fontsize=8)
plt.tight_layout(); plt.savefig(out, dpi=100)
