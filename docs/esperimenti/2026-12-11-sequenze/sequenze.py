"""Esperimento 50, "sequenze dal premio": l'uscita plastica (model.md §4.8) impara dal solo premio
una risposta che dipende da DUE stimoli in fila (A o B, pausa, A o B). Tre regole:

  secondo   X se il secondo stimolo è A           (controllo: basta lo stimolo presente)
  primo     X se il primo stimolo è A             (memoria: il primo va tenuto mentre arriva il secondo)
  XOR       X se i due stimoli sono uguali        (memoria + combinazione non lineare)

Il decadimento è la regola consigliata dalla prova 48 (λ 0,1 se R̄ ≤ −0,8), con R̄ per sequenza
(AA, AB, BA, BB). In più un "lettore ideale": a fine prova, 400 sequenze senza apprendimento; un
classificatore lineare (ridge, validazione incrociata) sugli stati del cubo nella finestra di
decisione dice se l'informazione per ciascuna regola c'è.

Codice e compito delle prove 45–48 (../2026-12-11-ripresa/ripresa.py), esteso a due stimoli.
Uso: python sequenze.py CARTELLA_OUT [processi]   |   python sequenze.py CARTELLA_OUT --tabella
"""
import os, sys, json, time, tomllib, subprocess, platform
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, ROOT)
from autcell import Config, Simulation
from autcell.output_layer import RewardOutput

LATO = int(os.environ.get("USCITA_LATO", 16))
PROVE = int(os.environ.get("USCITA_PROVE", 2000))
N_LETT = int(os.environ.get("USCITA_LETTORE", 400))     # sequenze per il lettore ideale
BLK = 50
STIM, DEC = 20, 10
WARM = 1000
C_IN, FRAC = 0.3, 0.1
SEEDS = (0, 1, 2, 3, 4, 5)
SEQ = ("AA", "AB", "BA", "BB")
REGOLE = {"secondo": lambda q: "X" if q[1] == "A" else "Y",
          "primo": lambda q: "X" if q[0] == "A" else "Y",
          "XOR": lambda q: "X" if q[0] == q[1] else "Y"}
BASE = dict(rate=0.05, sigma=0.5, tau_e=10.0, hebb=True, tau_R=20.0, decay=0.1, soglia_err=-0.8,
            pausa=20, regola="XOR", lettore=False, semi=SEEDS)
CONDS = {"secondo": dict(regola="secondo"),
         "primo": dict(regola="primo"),
         "XOR": dict(regola="XOR", lettore=True),
         "XOR, nessun decadimento": dict(regola="XOR", decay=0.0),
         "XOR, pausa 60": dict(regola="XOR", pausa=60, lettore=True)}


def cond(nome):
    return dict(BASE, **CONDS[nome])


def config(seed, c):
    d = tomllib.load(open(os.path.join(ROOT, "configs/baseline6.toml"), "rb"))
    d["grid"]["shape"] = [LATO] * 3
    d["init"]["seed"] = seed
    d["run"]["backend"] = os.environ.get("USCITA_BACKEND", "numba")
    d["plasticity"]["hebb"]["enabled"] = bool(c["hebb"])
    return Config.from_dict(d)


def versione():
    r = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.strip()
    return f"{r('rev-parse', '--short', 'HEAD')} (branch {r('rev-parse', '--abbrev-ref', 'HEAD')})"


def hardware(nproc):
    import numba
    return (f"Raspberry Pi 4 ({platform.machine()}, {os.cpu_count()} core), {nproc} processi × 1 thread Numba; "
            f"Python {platform.python_version()}, NumPy {np.__version__}, Numba {numba.__version__}")


class Compito:
    def __init__(self, seed, c):
        self.c = c
        self.sim = sim = Simulation(config(seed, c))
        shape = sim.topo.shape; n = self.n = int(np.prod(shape))
        perm = np.random.default_rng(1000 + seed).permutation(n); k = int(FRAC * n)
        ind = lambda idx: np.isin(np.arange(n), idx).astype(np.float32).reshape(shape)
        amp = C_IN * sim.config.neuron.gain
        self.pat = {"A": ind(perm[:k]) * amp, "B": ind(perm[k:2 * k]) * amp}   # stessi stimoli della prova 40
        self.out = RewardOutput(n, 2, rate=c["rate"], sigma=c["sigma"], tau_e=c["tau_e"], hold=DEC, decay=c["decay"],
                                seed=4000 + seed)
        self.rr = np.random.default_rng(3000 + seed)
        self.Rbar = {q: 0.0 for q in SEQ}
        self.ngate = 0.0
        self.trace = []
        for _ in range(WARM):
            self._ciclo(None, False)

    def _ciclo(self, ext, explore):
        self.sim.ext = ext
        self.sim.step()
        y = self.sim.state.last_activity
        self.trace.append(float(y.mean()))
        return self.out.step(y, explore), y

    def prova(self, q, giusta, impara=True, stati=False):
        """Una sequenza q (es. "AB"): primo stimolo, pausa, secondo stimolo; decisione negli
        ultimi DEC cicli del secondo; poi la stessa pausa prima della sequenza seguente."""
        c = self.c
        acc = np.zeros(2); ys = np.zeros(self.n, np.float32)
        self.out.reset_trace()
        for t in range(STIM):
            self._ciclo(self.pat[q[0]], False)
        for t in range(c["pausa"]):
            self._ciclo(None, False)
        for t in range(STIM):
            dec = t >= STIM - DEC
            a, y = self._ciclo(self.pat[q[1]], impara and dec)
            if dec:
                acc += a
                if stati: ys += y.reshape(-1)
        scelta = "X" if acc[0] > acc[1] else "Y"
        if impara:
            R = 1.0 if scelta == giusta else -1.0
            rb = self.Rbar[q]
            gate = float(rb <= c["soglia_err"])
            self.ngate += gate
            self.out.reward(R - rb, gate)
            self.Rbar[q] += (R - rb) / c["tau_R"]
        for _ in range(c["pausa"]):
            self._ciclo(None, False)
        return scelta == giusta, ys / DEC if stati else None


def lettore_ideale(X, qs, seed):
    """Ridge lineare (forma duale) con validazione incrociata a 5 blocchi, λ scelto sulla griglia.
    Per ogni regola restituisce, fuori campione:
      acc           accuratezza (λ scelto guardando la stessa validazione: un po' ottimista);
      dprime        d' della proiezione del ridge, distanza fra le classi in unità del rumore
                    da prova a prova;
      dprime_medie  d' lungo la differenza delle medie delle due classi, la direzione più
                    semplice; per XOR misura solo l'interazione fra i due stimoli.
    Con 4 sequenze quasi deterministiche e 4.096 neuroni l'accuratezza tende a 1 per qualunque
    regola (4 punti sono sempre separabili): conta il d'."""
    X = X - X.mean(0); sd = X.std(0); X = X[:, sd > 1e-6] / sd[sd > 1e-6]
    K = X @ X.T
    n = len(qs); idx = np.random.default_rng(seed).permutation(n); folds = np.array_split(idx, 5)
    res = {}
    for nome, f in REGOLE.items():
        y = np.array([1.0 if f(q) == "X" else -1.0 for q in qs])
        best = None
        for lam in (1e0, 1e1, 1e2, 1e3, 1e4):
            ok = 0
            for te in folds:
                tr = np.setdiff1d(idx, te)
                a = np.linalg.solve(K[np.ix_(tr, tr)] + lam * np.eye(len(tr)), y[tr])
                ok += int(np.sum(np.sign(K[np.ix_(te, tr)] @ a) == y[te]))
            if best is None or ok > best[0]:
                best = (ok, lam)
        dp, dm = [], []                           # d' fuori campione: ridge (λ migliore) e differenza delle medie
        for te in folds:
            tr = np.setdiff1d(idx, te)
            a = np.linalg.solve(K[np.ix_(tr, tr)] + best[1] * np.eye(len(tr)), y[tr])
            for lst, p in ((dp, K[np.ix_(te, tr)] @ a),
                           (dm, X[te] @ (X[tr][y[tr] > 0].mean(0) - X[tr][y[tr] < 0].mean(0)))):
                px, py = p[y[te] > 0], p[y[te] < 0]
                lst.append((px.mean() - py.mean()) / np.sqrt(0.5 * (px.var() + py.var()) + 1e-12))
        res[nome] = dict(acc=best[0] / n, lam=best[1], dprime=float(np.mean(dp)), dprime_medie=float(np.mean(dm)))
    return res


def run(j):
    t0 = time.time()
    c = cond(j["nome"]); C = Compito(j["seed"], c)
    f = REGOLE[c["regola"]]
    acc, ok, wnorm, per_seq = [], [], [], {q: [] for q in SEQ}
    for i in range(PROVE):
        q = SEQ[C.rr.integers(4)]
        g, _ = C.prova(q, f(q))
        ok.append(g); per_seq[q].append(g)
        if (i + 1) % BLK == 0:
            acc.append(float(np.mean(ok[-BLK:]))); wnorm.append(float(np.linalg.norm(C.out.W)))
    lett = None
    if c["lettore"]:
        qs = [SEQ[i % 4] for i in range(N_LETT)]
        np.random.default_rng(5000 + j["seed"]).shuffle(qs)
        X = np.stack([C.prova(q, f(q), impara=False, stati=True)[1] for q in qs]).astype(float)
        lett = lettore_ideale(X, qs, j["seed"])
    tr = np.array(C.trace, np.float32)
    name = "".join(ch if ch.isalnum() else "_" for ch in j["nome"])[:80]
    np.save(os.path.join(j["out"], "tracce", f"{name}_s{j['seed']}.npy"), tr[-20000:])
    okv = np.array(ok, float)
    m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    return dict(nome=j["nome"], seed=j["seed"], cond=c, acc=acc, norma_W=wnorm,
                prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                ultime_200=float(okv[-200:].mean()),
                per_sequenza={q: float(np.mean(v[-50:])) for q, v in per_seq.items()},
                lettore=lett, frazione_decadimento=C.ngate / PROVE, ok=okv.astype(int).tolist(),
                att=float(tr.mean()), alive=float(C.sim.state.alive.mean()), prove=PROVE,
                secs=round(time.time() - t0, 1))


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    print("| condizione | semi | prove al 90% (per seme) | ultime 200 | AA / AB / BA / BB (ultime 50 per sequenza) | lettore ideale: secondo / primo / XOR | |W| | prove con cancello |")
    print("|---|---|---|---|---|---|---|---|")
    for n in CONDS:
        r = sorted([x for x in rows if x["nome"] == n], key=lambda x: x["seed"])
        if not r: continue
        p90 = " / ".join("mai" if x["prove_al_90"] is None else str(x["prove_al_90"]) for x in r)
        ps = " / ".join(f"{np.mean([x['per_sequenza'][q] for x in r]):.2f}" for q in SEQ)
        le = [x["lettore"] for x in r if x["lettore"]]
        les = " / ".join(f"{np.mean([l[k]['acc'] for l in le]):.2f} (d' {np.mean([l[k]['dprime'] for l in le]):.1f})" for k in REGOLE) if le else "—"
        print(f"| {n} | {len(r)} | {p90} | {np.mean([x['ultime_200'] for x in r]):.2f} | {ps} | {les} | "
              f"{np.mean([x['norma_W'][-1] for x in r]):.1f} | {np.mean([x['frazione_decadimento'] for x in r]):.1%} |")
        for x in r:
            extra = (" | lettore " + " ".join(f"{k} {v['acc']:.2f} d' {v['dprime']:.1f}" for k, v in x["lettore"].items())) if x["lettore"] else ""
            print(f"   s{x['seed']} acc:", " ".join(f"{v:.2f}" for v in x["acc"][::2]), extra)


def main():
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=nm, seed=s, out=OUT) for nm in CONDS for s in cond(nm)["semi"] if (nm, s) not in done]
    jobs.sort(key=lambda j: -(cond(j["nome"])["pausa"] + 100 * cond(j["nome"])["lettore"]))
    meta = dict(versione=versione(), backend="numba", lato=LATO, hardware=hardware(nproc), rete="baseline 6 (configs/baseline6.toml)")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run, jobs):
            r.update(meta)
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            le = (" lettore " + " ".join(f"{k} {v['acc']:.2f} d' {v['dprime']:.1f}" for k, v in r["lettore"].items())) if r["lettore"] else ""
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']}: acc {r['acc'][0]:.2f} → {r['acc'][-1]:.2f}, "
                  f"ultime 200 {r['ultime_200']:.2f}{le} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)


if __name__ == "__main__":
    main()
