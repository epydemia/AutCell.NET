import json, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def welch(x, nperseg=512):
    L=nperseg; w=np.hanning(L); segs=[x[i:i+L]*w for i in range(0,len(x)-L+1,L//2)]
    return np.fft.rfftfreq(L), np.mean([np.abs(np.fft.rfft(s))**2 for s in segs],axis=0)
best = json.load(open("ga3/migliori.json"))[:5]
res = [json.loads(l) for l in open("big/risultati.jsonl")]
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
for r, b in enumerate(best):
    pts = [(16, b["info"]["lyap"], b["info"]["eeg"])] + sorted((x["side"], x["lyap"], x["segnali"]["globale"]["eeg"]) for x in res if x["rank"] == r)
    s, l, e = zip(*pts); i = b["ind"]
    lab = f"#{r+1} g={i['gain']:.1f} inh={i['inh']:.0%}"
    ax[0].plot(s, l, "o-", label=lab); ax[1].plot(s, e, "o-", label=lab)
ax[0].axhspan(0.02, 0.2, color="g", alpha=0.12, label="caos debole (cancello)")
ax[0].set(xlabel="neuroni per lato", ylabel="λ (per ciclo)", title="Il caos cresce con la dimensione", xticks=[16, 32, 48])
ax[1].set(xlabel="neuroni per lato", ylabel="punteggio EEG (senza cancello)", title="Somiglianza EEG del segnale globale", xticks=[16, 32, 48], ylim=(0, 1))
ax[0].legend(fontsize=8); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig("big/scala_lyapunov.png", dpi=110)
# tracce e spettri della #1 a lato 32: globale vs elettrodi
d = np.load("big/act_0_32.npz")
fig, ax = plt.subplots(2, 1, figsize=(12, 7))
for k in d.files:
    x = d[k][500:]; ax[0].plot(np.arange(500, 500 + 1000), x[:1000], lw=.7, label=k)
    f, P = welch(x - x.mean(), nperseg=512); ax[1].loglog(f[1:], P[1:], label=k)
ax[0].set(xlabel="ciclo", ylabel="attività media", title="Rete #1 a lato 32: segnale globale e 'elettrodi' (sfere al centro)"); ax[0].legend()
ax[1].set(xlabel="frequenza (cicli⁻¹)", ylabel="potenza", title="Spettri"); ax[1].legend(); ax[1].grid(alpha=.3, which="both")
plt.tight_layout(); plt.savefig("big/elettrodi_rete1_32.png", dpi=110)
