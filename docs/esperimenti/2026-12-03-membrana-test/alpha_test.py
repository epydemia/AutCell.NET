"""Primo test della membrana: reti della baseline (16³) con diversi membrane_alpha."""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from big import overrides
from ga3 import Simulation, _load_config, REPO
import ga3
TWIN, EPS = 400, 1e-4


def lyapunov(cfg, a):
    """Come ga3.lyapunov, includendo il potenziale di membrana V."""
    b = Simulation(cfg, a.state.copy())
    pert = np.random.default_rng(1).standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (EPS / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w", "conc", "v"); ls = 0.0
    for _ in range(TWIN):
        a.step(); b.step()
        diffs = [getattr(b.state, k).astype(np.float64) - getattr(a.state, k) for k in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        if d == 0.0: return float("-inf")
        ls += np.log(d / EPS)
        for k, x in zip(keys, diffs):
            setattr(b.state, k, (getattr(a.state, k) + x * (EPS / d)).astype(np.float32))
        b.state.active_count = a.state.active_count.copy(); b.state.quiet_count = a.state.quiet_count.copy()
        b.state.alive = a.state.alive.copy()
    return float(ls / TWIN)
from eegscore3 import score, chaos_gate
STEPS, SKIP, SIDE = 4000, 500, 16

def run(job):
    name, ind, alpha, out = job
    t0 = time.time()
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), overrides(ind, SIDE) + [f"neuron.membrane_alpha={alpha}"])
    sim = Simulation(cfg); act = []
    for _ in range(STEPS):
        sim.step(); act.append(float(sim.state.last_activity.mean()))
    x = np.asarray(act); np.save(os.path.join(out, f"act_{name}_a{alpha}.npy"), x)
    lam = lyapunov(cfg, sim) if x[SKIP:].std() > 1e-6 else float("nan")
    s, ft = score(x[SKIP:]); g = chaos_gate(lam)
    return dict(rete=name, alpha=alpha, lyap=lam, eeg=round(s, 4), fitness=round(s * g, 4), act=float(x[SKIP:].mean()),
                **{k: round(float(ft[k]), 3) for k in ("beta", "peak", "fpeak", "entropy", "burst", "hf", "cv") if k in ft},
                secs=round(time.time() - t0, 1))

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    best = json.load(open(os.path.join(HERE, "ga3/migliori.json")))
    A, B = best[0]["ind"], best[1]["ind"]
    Aadd = dict(A, additive=True, th_step=0.3)
    jobs = [(n, ind, a, out) for a in (1.0, 0.5, 0.3, 0.2, 0.1, 0.05) for n, ind in (("A", A), ("B", B))]
    jobs += [("A_additiva", Aadd, a, out) for a in (1.0, 0.3, 0.1)]
    with Pool(4) as p, open(os.path.join(out, "risultati.jsonl"), "a") as f:
        for r in p.imap_unordered(run, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(f"RIS {r['rete']:<11} α={r['alpha']:<5} fit={r['fitness']:.3f} eeg={r['eeg']:.3f} λ={r['lyap']:+.3f} "
                  f"β={r.get('beta', float('nan')):+.2f} picco={r.get('peak', float('nan')):.2f}@{r.get('fpeak', float('nan')):.3f} "
                  f"H={r.get('entropy', float('nan')):.2f} hf={r.get('hf', float('nan')):.2f} act={r['act']:.3f} ({r['secs']:.0f}s)", flush=True)
    print("FINE", flush=True)
