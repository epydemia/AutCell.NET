"""Esperimento 52: d' lungo la differenza delle medie sugli stati registrati (finestra di decisione
"durante", cicli 50–60), con e senza normalizzazione per neurone, come il lettore della prova 50.
Uso: python dprime.py CARTELLA_STATI [prove finali, default 400]"""
import os, sys, json
import numpy as np
REGOLE = {"secondo": lambda q: q[1] == "A", "primo": lambda q: q[0] == "A", "XOR": lambda q: q[0] == q[1]}


def dprime(X, y, seed=0):
    idx = np.random.default_rng(seed).permutation(len(y)); out = []
    for te in np.array_split(idx, 5):
        tr = np.setdiff1d(idx, te)
        p = X[te] @ (X[tr][y[tr]].mean(0) - X[tr][~y[tr]].mean(0))
        a, b = p[y[te]], p[~y[te]]
        out.append((a.mean() - b.mean()) / np.sqrt(0.5 * (a.var() + b.var()) + 1e-12))
    return float(np.mean(out))


if __name__ == "__main__":
    ST = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    for f in sorted(os.listdir(ST)):
        if not f.startswith("stati_s"): continue
        s = f[7:-4]
        X = np.load(os.path.join(ST, f), mmap_mode="r")[-N:, 50:60].astype(np.float32).mean(1)
        qs = np.load(os.path.join(ST, f"seq_s{s}.npy"))[-N:]
        Xc = X - X.mean(0); sd = Xc.std(0); Xz = Xc[:, sd > 1e-6] / sd[sd > 1e-6]
        r = {rg: dict(grezzo=round(dprime(Xc, np.array([g(q) for q in qs])), 1),
                      normalizzato=round(dprime(Xz, np.array([g(q) for q in qs])), 1)) for rg, g in REGOLE.items()}
        print(json.dumps(dict(stati=ST, cubo=int(s), **r), ensure_ascii=False))
