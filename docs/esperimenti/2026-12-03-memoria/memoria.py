"""Memory capacity di reti con dinamiche diverse (congelate, periodiche, debolmente e
fortemente caotiche, con e senza membrana). Domanda: le reti "da EEG" ricordano meglio?

Uso: python memoria.py [OUT]   (dal venv del repo; Numba, 4 processi × 1 thread)
"""
import os, sys, json, time, subprocess, platform
os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)
from autcell import Config
from autcell.analysis import lyapunov_twin, memory_capacity

SIDE, WARMUP, STEPS, WASHOUT = 16, 1500, 6000, 500
SEEDS = (0, 1, 2)
GAINS_C = (0.3, 1.0)   # ampiezza dell'ingresso = c · guadagno (net è proporzionale al guadagno)

A = dict(slope=3.27, refractory=2.61, inh=0.65)
B = dict(slope=2.67, refractory=4.92, inh=0.42)
NETS = {
    # nome: (famiglia, guadagno, α)
    "A_g3":  (A, 3.0, 1.0), "A_g4": (A, 4.0, 1.0), "A_g6 (baseline)": (A, 6.0, 1.0),
    "A_g8": (A, 8.0, 1.0), "A_g12": (A, 12.0, 1.0),
    "A_g6_a0.2 (congelata)": (A, 6.0, 0.2),
    "A_g12_a0.5": (A, 12.0, 0.5), "A_g18_a0.35 (ricetta EEG)": (A, 18.0, 0.35),
    "A_g24_a0.5": (A, 24.0, 0.5), "A_g30_a0.3": (A, 30.0, 0.3),
    "B_g3.6 (baseline)": (B, 3.57, 1.0), "B_g14_a0.5 (caotica)": (B, 14.3, 0.5),
}


def config(fam, gain, alpha, seed):
    return Config.from_dict({
        "grid": {"shape": [SIDE] * 3}, "init": {"seed": seed, "excitatory_inhibitory": [1 - fam["inh"], fam["inh"]]},
        "neuron": {"gain": gain, "slope": fam["slope"], "refractory": fam["refractory"], "membrane_alpha": alpha},
        "plasticity": {"hebb": {"forget": 0.42}},
        "run": {"backend": "numba", "weight_stats_every": 1000, "electrodes": []}})


def job(args):
    name, seed, c = args
    fam, gain, alpha = NETS[name]
    cfg = config(fam, gain, alpha, seed)
    t0 = time.time()
    if c is None:  # λ senza ingresso
        return dict(rete=name, seed=seed, lyap=lyapunov_twin(cfg, 400, transient=WARMUP), secs=round(time.time() - t0, 1))
    r = memory_capacity(cfg, steps=STEPS, washout=WASHOUT, amplitude=c * gain, warmup=WARMUP, max_delay=50)
    return dict(rete=name, seed=seed, c=c, gain=gain, alpha=alpha, **r, secs=round(time.time() - t0, 1))


def info():
    commit = subprocess.run(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "autcell"], capture_output=True, text=True).stdout.strip()
    import numpy, numba
    return {"versione": commit + ("+modifiche" if dirty else ""), "backend": "numba",
            "hardware": f"{platform.node()} {platform.machine()} {os.cpu_count()} core, 4 processi × 1 thread",
            "python": platform.python_version(), "numpy": numpy.__version__, "numba": numba.__version__}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else HERE
    meta = info(); print(json.dumps(meta), flush=True)
    jobs = [(n, s, c) for n in NETS for s in SEEDS for c in (None,) + GAINS_C]
    with Pool(4) as p, open(os.path.join(out, "risultati.jsonl"), "a") as f:
        for r in p.imap_unordered(job, jobs):
            r.update(meta); f.write(json.dumps(r) + "\n"); f.flush()
            if "mc" in r:
                print(f"MC  {r['rete']:<28} seme {r['seed']} c={r['c']}: MC={r['mc']:.2f} r²(1)={r['r2'][1]:.2f} "
                      f"att={r['mean_activity']:.3f} ({r['secs']:.0f}s)", flush=True)
            else:
                print(f"LYA {r['rete']:<28} seme {r['seed']}: λ={r['lyap']:+.3f}", flush=True)
    print("FINE", flush=True)
