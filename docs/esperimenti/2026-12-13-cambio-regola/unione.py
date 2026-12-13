"""Esperimento 56, parte 3: perché la lettura "cubo + espansione" non impara lo XOR, e un rimedio.

Ipotesi: con `normalizza` ognuno dei 5.096 ingressi ([y, h]) ha varianza 1, quindi le 1.000 unità
dell'espansione portano solo il 20% della potenza |x|²; il passo di RewardOutput è η/s con s la
media di |x|², quindi sulle direzioni dell'espansione il passo è ~5 volte più piccolo che con la
sola espansione, e il rumore delle 4.096 componenti del cubo nella traccia copre il segnale.
Rimedio: dopo la normalizzazione per neurone la parte del cubo è moltiplicata per un peso c < 1.

Qui la normalizzazione per neurone è fatta nello script (stessa regola di `normalizza`: media e
varianza mobili, τ 1.000), poi z = [c · y_norm, h_norm] va a RewardOutput(normalizza=False).
Regola fissa per tutto il run (1.500 prove), banco della prova 52, stessi semi delle prove 53 e 56.

Uso: python unione.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python unione.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK, SEQ

CONF = [("XOR", 1.0), ("XOR", 0.5), ("XOR", 0.25), ("primo", 0.5), ("primo", 0.25)]
SEMI_USCITA = (0, 1)


class Norma:
    """Centra e divide per la deviazione standard mobile, come RewardOutput(normalizza=True)."""

    def __init__(self, tau=1000.0):
        self.tau, self.m, self.v = tau, None, None

    def __call__(self, y):
        if self.m is None:
            self.m = y.copy()
        x = y - self.m; self.m += x / self.tau
        self.v = x * x if self.v is None else self.v + (x * x - self.v) / self.tau
        return x / np.sqrt(self.v + 1e-4)


def gioca(j):
    t0 = time.time(); f = REGOLE[j["regola"]]; c = j["peso_cubo"]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + s)
    ny, nh = Norma(), Norma()
    out = RewardOutput(n + 1000, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=False, seed=4000 + s)
    Rbar = {}; ok = []; per = {q: [] for q in SEQ}; quota = []
    for i in range(P):
        q = str(qs[i]); giusta = f(q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2)
        for t in range(L):
            zy = c * ny(Y[t]); zh = nh(E.step(Y[t]))
            dec = a0 <= t < a1
            a = out.step(np.concatenate([zy, zh]), dec)
            if dec:
                acc += a
                if i >= P - 50: quota.append(float(zh @ zh / (zh @ zh + zy @ zy)))
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                rb = Rbar.setdefault(q, 0.0)
                out.reward(R - rb, float(rb <= -0.8)); Rbar[q] = rb + (R - rb) / 20.0
                ok.append(g); per[q].append(g)
    okv = np.array(ok, float); m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                prove_al_90=int(np.argmax(m)) + BLK if m.any() else None, ultime_200=float(okv[-200:].mean()),
                per_sequenza={q: float(np.mean(v[-50:])) for q, v in per.items()},
                quota_espansione=float(np.mean(quota)), secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "unione.jsonl"))]
    print("| regola | peso del cubo | stabili (ultime 200 ≥ 0,9) | toccato il 90% | prove al 90% (mediana) | ultime 200 | quota di |x|² dell'espansione |")
    print("|---|---|---|---|---|---|---|")
    for rg, c in CONF:
        rr = [r for r in R if r["regola"] == rg and r["peso_cubo"] == c]
        if not rr: continue
        p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
        print(f"| {rg} | {c} | {sum(r['ultime_200'] >= 0.9 for r in rr)} / {len(rr)} | {len(p)} / {len(rr)} | "
              f"{int(np.median(p)) if p else '—'} | {np.mean([r['ultime_200'] for r in rr]):.2f} | {np.mean([r['quota_espansione'] for r in rr]):.0%} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "unione.jsonl")
    fatti = {(r["regola"], r["peso_cubo"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(regola=rg, peso_cubo=c, cubo=k, uscita=u, stati=ST) for (rg, c), k, u in
            itertools.product(CONF, cubi, SEMI_USCITA) if (rg, c, k, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['regola']} c {r['peso_cubo']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  f"90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f}, quota {r['quota_espansione']:.0%} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
