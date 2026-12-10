"""Esperimento 44, "uscita plastica" (M6b): la baseline 6 impara da un premio con uno strato
d'uscita plastico fuori dal cubo (autcell/output_layer.py, model.md §4.8).

Uso: python uscita.py CARTELLA_OUT [processi]       (Pi 4, Numba, 16³; riprende da sola)
     python uscita.py CARTELLA_OUT --tabella
     USCITA_PROVE=N: prova rapida (N prove).

Stesso compito della prova 40 (due stimoli A e B, ciascuno sul 10% dei neuroni, risposta giusta
A→X, B→Y, premio ±1), ma la risposta non è più la differenza fra due gruppi di neuroni del cubo:
è quella di due unità d'uscita (X, Y) che leggono tutto il cubo con pesi plastici a tre fattori
(perturbazione dei nodi). Il cubo è la baseline 6 così com'è (Hebb acceso, tre fattori spento).
Una prova: STIM cicli di stimolo, poi RIT cicli di silenzio, decisione sulle uscite negli ultimi DEC
cicli prima di quel momento (RIT 0: alla fine dello stimolo), premio, poi GAP cicli di silenzio.
Ogni 50 prove una sonda (2 prove per stimolo senza esplorazione né premio): accuratezza e margine.
"""
import os, sys, json, time, tomllib, subprocess, platform
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, ROOT)
from autcell import Config, Simulation
from autcell.output_layer import RewardOutput

LATO = int(os.environ.get("USCITA_LATO", 16))
PROVE = int(os.environ.get("USCITA_PROVE", 1000))
BLK, NS = 50, 4
STIM, GAP, DEC = 20, 20, 10
WARM = 1000
C_IN, FRAC = 0.3, 0.1
SEEDS = (0, 1, 2, 3)
BASE = dict(rate=0.05, sigma=0.5, tau_e=10.0, hebb=True, rit=0, ritardo_premio=0, inverti=None)
CONDS = {
    "controllo (η 0)": dict(rate=0.0),
    "uscita plastica η 0,05": dict(),
    "uscita plastica η 0,2": dict(rate=0.2),
    "cubo senza Hebb": dict(hebb=False),
    "inversione alla prova 500": dict(inverti=500),
    "premio ritardato di 20 cicli": dict(ritardo_premio=20, tau_e=30.0),
    "decisione 30 cicli dopo lo stimolo": dict(rit=30),
    "decisione 100 cicli dopo lo stimolo": dict(rit=100),
}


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
        self.out = RewardOutput(n, 2, rate=c["rate"], sigma=c["sigma"], tau_e=c["tau_e"], hold=DEC, seed=4000 + seed)
        self.rr = np.random.default_rng(3000 + seed)
        self.Rbar = {"A": 0.0, "B": 0.0}
        self.trace = []
        for _ in range(WARM):
            self._ciclo(None, False)

    def _ciclo(self, ext, explore):
        self.sim.ext = ext
        self.sim.step()
        y = self.sim.state.last_activity
        self.trace.append(float(y.mean()))
        return self.out.step(y, explore)

    def prova(self, s, impara=True, giusta=None):
        c = self.c
        tot = STIM + c["rit"]
        acc = np.zeros(2)
        self.out.reset_trace()
        for t in range(tot):
            a = self._ciclo(self.pat[s] if t < STIM else None, impara and tot - DEC <= t)
            if t >= tot - DEC:
                acc += a
        scelta = "X" if acc[0] > acc[1] else "Y"
        margine = (acc[0] - acc[1]) / DEC * (1 if giusta[s] == "X" else -1)
        R = None
        if impara:
            R = 1.0 if scelta == giusta[s] else -1.0
            for _ in range(c["ritardo_premio"]):
                self._ciclo(None, False)
            self.out.reward(R - self.Rbar[s]); self.Rbar[s] += (R - self.Rbar[s]) / 20
        for _ in range(GAP):
            self._ciclo(None, False)
        return scelta == giusta[s], float(margine), R

    def sonda(self, giusta):
        r = [self.prova(s, False, giusta) for s in "AB" for _ in range(NS // 2)]
        return float(np.mean([x[0] for x in r])), float(np.mean([x[1] for x in r]))


def run(j):
    t0 = time.time()
    c = cond(j["nome"]); C = Compito(j["seed"], c)
    giusta = {"A": "X", "B": "Y"}
    s0 = C.sonda(giusta)
    sonde, marg, acc, ok, wnorm = [s0[0]], [s0[1]], [], [], []
    for i in range(PROVE):
        if c["inverti"] is not None and i == c["inverti"]:
            giusta = {"A": "Y", "B": "X"}
        s = "A" if C.rr.random() < 0.5 else "B"
        g, _, R = C.prova(s, True, giusta)
        ok.append(g)
        if (i + 1) % BLK == 0:
            p = C.sonda(giusta); sonde.append(p[0]); marg.append(p[1])
            acc.append(float(np.mean(ok[-BLK:]))); wnorm.append(float(np.linalg.norm(C.out.W)))
    tr = np.array(C.trace, np.float32)
    name = "".join(ch if ch.isalnum() else "_" for ch in j["nome"])[:40]
    np.save(os.path.join(j["out"], "tracce", f"{name}_s{j['seed']}.npy"), tr[-20000:])
    ok = np.array(ok, float)
    prima = int(np.argmax(np.convolve(ok, np.ones(BLK) / BLK, "valid") >= 0.9)) if (np.convolve(ok, np.ones(BLK) / BLK, "valid") >= 0.9).any() else None
    return dict(nome=j["nome"], seed=j["seed"], cond=c, sonde_acc=sonde, sonde_margine=marg, acc=acc, norma_W=wnorm,
                prove_al_90=prima, att=float(tr.mean()), alive=float(C.sim.state.alive.mean()), prove=PROVE,
                secs=round(time.time() - t0, 1))


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    print("| condizione | semi | accuratezza: prove 1–50 → ultime 50 | sonda finale | margine finale | prove al 90% | |W| |")
    print("|---|---|---|---|---|---|---|")
    for n in CONDS:
        r = sorted([x for x in rows if x["nome"] == n], key=lambda x: x["seed"])
        if not r: continue
        p90 = [x["prove_al_90"] for x in r]
        print(f"| {n} | {len(r)} | {np.mean([x['acc'][0] for x in r]):.2f} → {np.mean([x['acc'][-1] for x in r]):.2f} | "
              f"{np.mean([x['sonde_acc'][-1] for x in r]):.2f} | {np.mean([x['sonde_margine'][-1] for x in r]):+.3f} | "
              f"{' / '.join('—' if v is None else str(v + BLK) for v in p90)} | {np.mean([x['norma_W'][-1] for x in r]):.1f} |")
        for x in r:
            print(f"   s{x['seed']} acc:", " ".join(f"{v:.2f}" for v in x["acc"]))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=nm, seed=s, out=OUT) for nm in CONDS for s in SEEDS if (nm, s) not in done]
    jobs.sort(key=lambda j: -(cond(j["nome"])["rit"] + cond(j["nome"])["ritardo_premio"]))
    meta = dict(versione=versione(), backend="numba", lato=LATO, hardware=hardware(nproc), rete="baseline 6 (configs/baseline6.toml)")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run, jobs):
            r.update(meta)
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']}: acc {r['acc'][0]:.2f} → {r['acc'][-1]:.2f}, "
                  f"sonda {r['sonde_acc'][-1]:.2f} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
