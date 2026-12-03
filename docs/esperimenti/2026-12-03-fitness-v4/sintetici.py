"""Calibrazione della fitness v4 (e confronto con la v3) su segnali sintetici noti.

Ogni famiglia viene generata con 10 realizzazioni da 3.500 campioni (la durata usata dal
GA dopo il transitorio), su un livello medio di 0,17 con CV ~3% come le reti vere.
Uso: python sintetici.py   → stampa la tabella e salva sintetici.json e sintetici.png
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "../2026-12-03-evolutivo-membrana"))
import eegscore3 as v3
import eegscore4 as v4

N = 3500


def powerlaw(rng, beta, fknee=0.0):
    f = np.fft.rfftfreq(N); f[0] = f[1]
    amp = (f ** 2 + fknee ** 2) ** (-beta / 4)
    X = amp * (rng.normal(size=len(f)) + 1j * rng.normal(size=len(f)))
    x = np.fft.irfft(X, N); return (x - x.mean()) / x.std()


def lowpass(rng, fc):
    X = np.fft.rfft(rng.normal(size=N)); X[np.fft.rfftfreq(N) > fc] = 0
    x = np.fft.irfft(X, N); return x / x.std()


def rhythm(rng, f0):
    """Ritmo a raffiche: portante a f0 con fase che deriva, inviluppo positivo lento."""
    env = np.exp(0.8 * lowpass(rng, 0.01)); env /= env.mean()
    ph = 2 * np.pi * f0 * np.arange(N) + 0.3 * np.cumsum(rng.normal(size=N)) * 0.05
    x = env * np.cos(ph); return x / x.std()


def ar2(rng, f0, r):
    e = rng.normal(size=N + 500); x = np.zeros_like(e); a1, a2 = 2 * r * np.cos(2 * np.pi * f0), -r * r
    for t in range(2, len(e)): x[t] = a1 * x[t - 1] + a2 * x[t - 2] + e[t]
    x = x[500:]; return (x - x.mean()) / x.std()


FAMILIES = {
    # --- attesi alti (EEG) ---
    "EEG β=1 + ritmo 0,08": (True, lambda r: powerlaw(r, 1.0) + 0.6 * rhythm(r, 0.08)),
    "EEG β=1,5 + ritmo 0,08": (True, lambda r: powerlaw(r, 1.5) + 0.5 * rhythm(r, 0.08)),
    "EEG β=2 + ritmo 0,1": (True, lambda r: powerlaw(r, 2.0) + 0.3 * rhythm(r, 0.1)),
    "EEG β=1,5 + ritmo 0,05": (True, lambda r: powerlaw(r, 1.5) + 0.5 * rhythm(r, 0.05)),
    "EEG β=1,5 + ritmo 0,02": (True, lambda r: powerlaw(r, 1.5) + 0.6 * rhythm(r, 0.02)),
    # --- attesi bassi ---
    "rumore bianco": (False, lambda r: r.normal(size=N)),
    "oscillazione pura": (False, lambda r: np.sin(2 * np.pi * 0.08 * np.arange(N)) + 0.05 * r.normal(size=N)),
    "gobba larga AR(2) 0,07": (False, lambda r: ar2(r, 0.07, 0.85)),
    "gobba AR(2) + 5% bianco": (False, lambda r: ar2(r, 0.07, 0.9) + 0.3 * r.normal(size=N)),
    "gobba a raffiche, fondo piatto": (False, lambda r: rhythm(r, 0.07) + 0.4 * ar2(r, 0.07, 0.7)),
    "ginocchio a 0,03 (Lorentziana)": (False, lambda r: powerlaw(r, 2.0, fknee=0.03)),
    "alternanza periodo 2 + deriva": (False, lambda r: np.cos(np.pi * np.arange(N)) + 0.5 * powerlaw(r, 2.0)),
}


def level(z):
    return 0.17 + 0.005 * z


if __name__ == "__main__":
    out = {}
    print(f"{'segnale':34s} {'v3':>12s} {'v4':>12s} {'β':>6s} {'β_basso':>8s}")
    for name, (eeg, gen) in FAMILIES.items():
        s3, s4, b, bl = [], [], [], []
        for seed in range(10):
            x = level(gen(np.random.default_rng(seed)))
            a, _ = v3.score(x); c, ft = v4.score(x)
            s3.append(a); s4.append(c); b.append(ft.get("beta", np.nan)); bl.append(ft.get("beta_low", np.nan))
        out[name] = dict(eeg=eeg, v3=s3, v4=s4, beta=b, beta_low=bl)
        print(f"{name:34s} {np.mean(s3):5.2f} ({min(s3):.2f}) {np.mean(s4):5.2f} ({min(s4):.2f}) "
              f"{np.nanmean(b):6.2f} {np.nanmean(bl):8.2f}  {'EEG' if eeg else ''}")
    json.dump(out, open(os.path.join(HERE, "sintetici.json"), "w"), indent=1)

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    names = list(out); y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(y + 0.2, [np.mean(out[n]["v3"]) for n in names], 0.4, label="v3", color="#bbbbbb")
    ax.barh(y - 0.2, [np.mean(out[n]["v4"]) for n in names], 0.4, label="v4",
            color=["#2a7ab9" if out[n]["eeg"] else "#d9534f" for n in names])
    ax.set_yticks(y, names); ax.invert_yaxis(); ax.set_xlim(0, 1.05)
    ax.set_xlabel("punteggio EEG medio (10 realizzazioni)"); ax.grid(axis="x", alpha=.3)
    ax.set_title("Fitness v3 e v4 su segnali sintetici (blu: EEG atteso, rosso: non EEG)")
    ax.legend(); plt.tight_layout(); plt.savefig(os.path.join(HERE, "sintetici.png"), dpi=110)
