"""Esperimento 40, "imparare da un premio" (convalida di M6, Hebb a tre fattori, sulla baseline 6).

Uso: python premio.py CARTELLA_OUT [processi]       (Pi 4, Numba, 16³; riprende da sola)
     python premio.py CARTELLA_OUT --tabella
     PREMIO_PROVE=N: prova rapida (N prove).

Il compito, le scelte e il loro perché sono descritti nel README. In breve: due stimoli A e B
(ciascuno su un 10% casuale dei neuroni), due gruppi d'uscita fissi X e Y di 100 neuroni. Una prova
è 20 cicli di stimolo e 20 di silenzio; la rete "risponde X" se d = ⟨y_X⟩ − ⟨y_Y⟩ negli ultimi 10
cicli dello stimolo supera la sua media mobile. Premio R = ±1 (A→X, B→Y); nel ciclo dopo lo stimolo
il neuromodulatore vale M = R − R̄_s (R̄_s media mobile del premio per quello stimolo). Ogni 50 prove
una "sonda" (2 prove per stimolo senza esplorazione né premio) misura d_A − d_B: se la rete impara,
cresce. Nessun lettore addestrato: l'unica cosa che può cambiare sono i pesi della rete.
"""
import os, sys, json, time, tomllib, subprocess, platform
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
from autcell import Config, Simulation

LATO = int(os.environ.get("PREMIO_LATO", 16))
PROVE = int(os.environ.get("PREMIO_PROVE", 400))
BLK = 50
STIM, GAP, DEC = 20, 20, 10
WARM = 1000
C_IN, FRAC, N_OUT = 0.3, 0.1, 100
SEEDS = (0, 1)
# uscite: "vicini" = neuroni (non d'ingresso) con almeno 2 presinaptici in A e 2 in B; "caso" = a caso.
# esplorazione: "xy" = perturbazione per ciclo comune a ciascun gruppo d'uscita (ampiezza in unità
# di C_IN·g); "rumore" = rumore intrinseco di tutta la rete (neuron.noise_sigma, M1).
BASE = dict(rate=3.0, trace="linear", tau_y=3.0, hebb=False, uscite="vicini", espl="xy", pert=0.2, sigma=0.0, solo_xy=False)
CONDS = {
    "controllo (η₃ 0)": dict(rate=0.0),
    "traccia y−ȳ, esplorazione sulle uscite": dict(),
    "idem, plastiche solo le afferenze di X e Y": dict(solo_xy=True),
    "idem, uscite a caso": dict(uscite="caso"),
    "traccia rumore (perturbazione dei nodi), σ 0,01": dict(trace="noise", espl="rumore", sigma=0.01, pert=0.0, rate=10.0),
    "idem con Hebb acceso": dict(trace="noise", espl="rumore", sigma=0.01, pert=0.0, rate=10.0, hebb=True),
}


def cond(nome):
    return dict(BASE, **CONDS[nome])


def config(seed, c):
    d = tomllib.load(open(os.path.join(ROOT, "configs/baseline6.toml"), "rb"))
    d["grid"]["shape"] = [LATO] * 3
    d["init"]["seed"] = seed
    d["run"]["backend"] = os.environ.get("PREMIO_BACKEND", "numba")
    d["plasticity"]["hebb"]["enabled"] = bool(c["hebb"])
    if c["rate"] > 0:
        d["plasticity"]["three_factor"] = dict(enabled=True, rate=c["rate"], tau_e=20.0, tau_y=c["tau_y"],
                                                trace=c["trace"])
    if c["sigma"] > 0:
        d["neuron"]["noise_sigma"] = c["sigma"]
    return Config.from_dict(d)


def versione():
    r = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.strip()
    return f"{r('rev-parse', '--short', 'HEAD')} (branch {r('rev-parse', '--abbrev-ref', 'HEAD')})"


def hardware(nproc):
    import numba
    return (f"Raspberry Pi 4 ({platform.machine()}, {os.cpu_count()} core), {nproc} processi × 1 thread Numba; "
            f"Python {platform.python_version()}, NumPy {np.__version__}, Numba {numba.__version__}")


class Compito:
    """La rete, gli stimoli, le uscite e una prova."""

    def __init__(self, seed, c):
        self.c = c
        self.sim = sim = Simulation(config(seed, c))
        shape = self.shape = sim.topo.shape; n = self.n = int(np.prod(shape))
        perm = np.random.default_rng(1000 + seed).permutation(n); k = int(FRAC * n)
        self.inA, self.inB = perm[:k], perm[k:2 * k]
        self.K = K = sim.state.w.shape[0]
        ind = lambda idx: np.isin(np.arange(n), idx).astype(np.float32).reshape(shape)
        self.PA = np.stack([sim.topo.presyn(ind(self.inA), a).reshape(-1) for a in range(K)]) > 0
        self.PB = np.stack([sim.topo.presyn(ind(self.inB), a).reshape(-1) for a in range(K)]) > 0
        if c["uscite"] == "vicini":
            cand = np.where((self.PA.sum(0) >= 2) & (self.PB.sum(0) >= 2))[0]
        else:
            cand = np.arange(n)
        cand = np.setdiff1d(cand, perm[:2 * k])
        self.n_cand = len(cand)
        o = np.random.default_rng(2000 + seed).permutation(cand)[:2 * N_OUT]
        self.X, self.Y = o[:N_OUT], o[N_OUT:]
        self.isX, self.isY = np.isin(np.arange(n), self.X), np.isin(np.arange(n), self.Y)
        self.notXY = np.where(~(self.isX | self.isY))[0]
        amp = self.amp = C_IN * sim.config.neuron.gain
        self.pat = {"A": ind(self.inA) * amp, "B": ind(self.inB) * amp}
        self.gX, self.gY = self.isX.astype(np.float32).reshape(shape), self.isY.astype(np.float32).reshape(shape)
        self.rr = np.random.default_rng(3000 + seed)
        self.dbar, self.Rbar = None, {"A": 0.0, "B": 0.0}
        self.trace = []
        for _ in range(WARM):
            sim.step()

    def prova(self, s, impara=True):
        sim, c = self.sim, self.c
        acc, xi_sum = np.zeros(2), np.zeros(2)
        pert = c["pert"] * self.amp if (impara and c["espl"] == "xy") else 0.0
        for t in range(STIM):
            z = self.rr.normal(0, 1, 2) * pert
            sim.ext = (self.pat[s] + z[0] * self.gX + z[1] * self.gY).astype(np.float32)
            sim.step()
            if t >= STIM - DEC:
                y = sim.state.last_activity.reshape(-1); acc += (y[self.X].mean(), y[self.Y].mean()); xi_sum += z
            self.trace.append(float(sim.state.last_activity.mean()))
        sim.ext = None
        d = (acc[0] - acc[1]) / DEC
        out = None
        if impara:
            self.dbar = d if self.dbar is None else self.dbar + (d - self.dbar) / 50
            want = "X" if s == "A" else "Y"
            R = 1.0 if ("X" if d > self.dbar else "Y") == want else -1.0
            M = R - self.Rbar[s]; self.Rbar[s] += (R - self.Rbar[s]) / 20
            sim.modulator = M
            w0 = sim.state.w.copy() if c["solo_xy"] else None
            out = (R, M, (xi_sum[0] - xi_sum[1]) * (1 if s == "A" else -1))
        sim.step(); sim.modulator = 0.0
        if out is not None and c["solo_xy"]:
            wf, w0f = sim.state.w.reshape(self.K, -1), w0.reshape(self.K, -1)
            wf[:, self.notXY] = w0f[:, self.notXY]
        self.trace.append(float(sim.state.last_activity.mean()))
        for _ in range(GAP - 1):
            sim.step(); self.trace.append(float(sim.state.last_activity.mean()))
        return d, out

    def sonda(self):
        a = np.mean([self.prova("A", False)[0] for _ in range(2)])
        b = np.mean([self.prova("B", False)[0] for _ in range(2)])
        return float(a - b)

    def wstat(self):
        w = self.sim.state.w.reshape(self.K, -1)
        f = lambda pm, om: float(w[pm & om[None, :]].mean())
        return f(self.PA, self.isX) - f(self.PB, self.isX), f(self.PA, self.isY) - f(self.PB, self.isY)


def run(j):
    t0 = time.time()
    c = cond(j["nome"]); C = Compito(j["seed"], c)
    W0 = C.wstat()
    sonde, acc, mxi, wx, wy = [C.sonda()], [], [], [], []
    ok, cor = [], []
    for i in range(PROVE):
        s = "A" if C.rr.random() < 0.5 else "B"
        d, (R, M, xi) = C.prova(s)
        ok.append(R > 0); cor.append(M * xi)
        if (i + 1) % BLK == 0:
            sonde.append(C.sonda()); acc.append(float(np.mean(ok[-BLK:]))); mxi.append(float(np.mean(cor[-BLK:])))
            W = C.wstat(); wx.append(W[0] - W0[0]); wy.append(W[1] - W0[1])
    tr = np.array(C.trace, np.float32)
    name = "".join(ch if ch.isalnum() else "_" for ch in j["nome"])[:40]
    np.save(os.path.join(j["out"], "tracce", f"{name}_s{j['seed']}.npy"), tr[-20000:])
    s = np.array(sonde)
    return dict(nome=j["nome"], seed=j["seed"], cond=c, n_candidati=C.n_cand, sonde=sonde, acc=acc, m_xi=mxi,
                dw_X=wx, dw_Y=wy, guadagno_sonda=float(s[-1] - s[0]), w_mean=float(np.abs(C.sim.state.w).mean()),
                alive=float(C.sim.state.alive.mean()), att=float(tr.mean()), prove=PROVE,
                secs=round(time.time() - t0, 1))


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    print("| condizione | semi | sonda d_A−d_B: inizio → fine | accuratezza (ultime 50) | ⟨M·ξ⟩ | Δ[w(X←A)−w(X←B)] | Δ[w(Y←A)−w(Y←B)] | |w| |")
    print("|---|---|---|---|---|---|---|---|")
    for n in CONDS:
        r = [x for x in rows if x["nome"] == n]
        if not r: continue
        m = lambda f, d=4: f"{np.mean([f(x) for x in r]):+.{d}f}"
        print(f"| {n} | {len(r)} | {m(lambda x: x['sonde'][0])} → {m(lambda x: x['sonde'][-1])} | "
              f"{np.mean([x['acc'][-1] for x in r]):.2f} | {m(lambda x: np.mean(x['m_xi']), 3)} | "
              f"{m(lambda x: x['dw_X'][-1])} | {m(lambda x: x['dw_Y'][-1])} | {np.mean([x['w_mean'] for x in r]):.3f} |")
        for x in r:
            print(f"   s{x['seed']} sonde:", " ".join(f"{v:+.4f}" for v in x["sonde"]),
                  "| acc:", " ".join(f"{v:.2f}" for v in x["acc"]))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=nm, seed=s, out=OUT) for nm in CONDS for s in SEEDS if (nm, s) not in done]
    meta = dict(versione=versione(), backend="numba", lato=LATO, hardware=hardware(nproc), rete="baseline 6 (configs/baseline6.toml)")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run, jobs):
            r.update(meta)
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']}: sonda {r['sonde'][0]:+.4f} → {r['sonde'][-1]:+.4f}, "
                  f"acc {r['acc'][-1]:.2f} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
