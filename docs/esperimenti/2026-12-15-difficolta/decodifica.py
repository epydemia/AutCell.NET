"""Esperimento 62, passo 3: decodificatore ideale offline.

Misura quanta informazione su ogni compito c'è negli stati del cubo, indipendentemente dalla
regola di apprendimento dell'uscita. Per ogni prova si prende l'ingresso che vede la lettura di
riferimento, mediato sugli ultimi 10 cicli del terzo stimolo:
  cubo                Norma(y), 4.096 valori;
  cubo + espansione   [Norma(y), Norma(h)], 5.096 valori (espansione 1.000 della lettura, seme 5000 + 10·cubo).
Normalizzazione ed espansione girano su tutti i cicli, come durante l'apprendimento.

Classificatore: regressione ridge su ±1 (forma duale, perché le prove sono meno dei valori).
λ scelto sulle prove 800–999 dopo aver allenato sulle 0–799; poi si allena sulle 0–999 e si
misura l'accuratezza sulle 1.000–1.499, mai viste. È un limite superiore per un lettore lineare
con quelle feature, non per il cubo in assoluto.

Uso: python decodifica.py CARTELLA_STATI CARTELLA_OUT
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from difficolta import COMPITI, FIN, Norma, Espansione

LAMBDA = (1e-2, 1e-1, 1, 10, 100, 1e3, 1e4)


def feature(ST, cubo):
    X = np.load(os.path.join(ST, f"stati_s{cubo}.npy"), mmap_mode="r")
    P, L, n = X.shape; a0, a1 = FIN
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + 10 * cubo)
    ny, nh = Norma(), Norma(); F = np.zeros((P, n + 1000), np.float32)
    for i in range(P):
        Y = np.asarray(X[i], dtype=np.float64)
        for t in range(L):
            z = np.concatenate([ny(Y[t]), nh(E.step(Y[t]))])
            if a0 <= t < a1: F[i] += z / (a1 - a0)
    return F


def ridge(Xa, ya, Xb, lam):
    m, s = Xa.mean(0), Xa.std(0) + 1e-6
    A, B = (Xa - m) / s, (Xb - m) / s
    K = A @ A.T; lam = lam * np.trace(K) / len(K)
    alpha = np.linalg.solve(K + lam * np.eye(len(K)), ya - ya.mean())
    return B @ (A.T @ alpha) + ya.mean()


def valuta(F, y):
    acc = lambda p, t: float(np.mean(np.sign(p) == t))
    best = max(LAMBDA, key=lambda l: acc(ridge(F[:800], y[:800], F[800:1000], l), y[800:1000]))
    return acc(ridge(F[:1000], y[:1000], F[1000:], best), y[1000:]), best


def lavora(args):
    ST, cubo = args; t0 = time.time()
    F = feature(ST, cubo).astype(np.float64); n = F.shape[1] - 1000
    qs = np.load(os.path.join(ST, f"seq_s{cubo}.npy"))
    res = []
    for cp, f in COMPITI.items():
        y = np.array([1.0 if f(str(q)) == "X" else -1.0 for q in qs])
        a1, l1 = valuta(F[:, :n], y); a2, l2 = valuta(F, y)
        res.append(dict(compito=cp, cubo=cubo, dec_cubo=a1, dec_esp=a2, lambda_cubo=l1, lambda_esp=l2))
    for r in res: r["secs"] = round(time.time() - t0, 1)
    return res


if __name__ == "__main__":
    from multiprocessing import Pool
    ST, OUT = map(os.path.abspath, sys.argv[1:3]); os.makedirs(OUT, exist_ok=True)
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    with Pool(len(cubi)) as p, open(os.path.join(OUT, "decodifica.jsonl"), "w") as fh:
        for rr in p.imap_unordered(lavora, [(ST, c) for c in cubi]):
            for r in rr:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"cubo {r['cubo']} | {r['compito']}: cubo {r['dec_cubo']:.2f}, cubo + espansione {r['dec_esp']:.2f}", flush=True)
