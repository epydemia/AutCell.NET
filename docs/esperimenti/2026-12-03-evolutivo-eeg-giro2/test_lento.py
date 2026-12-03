"""Test mirato: quali meccanismi danno fluttuazioni lente (β > 0)?"""
import os, sys, json, time
os.environ["OMP_NUM_THREADS"] = "1"
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
OUT = os.path.join(S, "test_lento"); os.makedirs(OUT, exist_ok=True)
sys.argv = [sys.argv[0], OUT]
import numpy as np
import ga2
from ga2 import _load_config, Simulation, score, chaos_gate, lyapunov, REPO
ga2.OUT = OUT
BASE = ["grid.shape=[16,16,16]", "run.electrodes=[]", "neuron.gain=6.0", "neuron.slope=3.27",
        "neuron.refractory=2.61", "init.excitatory_inhibitory=[0.35,0.65]", "plasticity.hebb.forget=0.42"]
VARIANTI = {
    "base": [],
    "additiva": ['neuron.threshold_rule="additive"'],
    "additiva_a0.5": ['neuron.threshold_rule="additive"', "neuron.threshold_step=0.5"],
    "additiva_pr10": ['neuron.threshold_rule="additive"', "neuron.refractory=10"],
    "livelli2": ["grid.levels=2"],
    "livelli2_additiva": ["grid.levels=2", 'neuron.threshold_rule="additive"'],
    "pr6_ripida": ["neuron.refractory=6", "neuron.slope=1.5"],
    "pr12_additiva_ripida": ['neuron.threshold_rule="additive"', "neuron.refractory=12", "neuron.slope=1.5"],
}

def run(item):
    name, extra = item; t0 = time.time()
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), BASE + extra)
    sim = Simulation(cfg); n = sim.state.alive.size; act = []
    for i in range(4000):
        sim.step(); act.append(float(sim.state.buf[(sim.state.t - 1) % sim.state.buf.shape[0]].sum()) / n)
        if i >= 300 and i % 50 == 0:
            w = np.asarray(act[-200:])
            if w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-3:
                return dict(nome=name, motivo="congelata", ciclo=i, act=float(w.mean()), secs=round(time.time() - t0))
    np.save(os.path.join(OUT, f"act_{name}.npy"), np.asarray(act, np.float32))
    fit, info = score(np.asarray(act[500:]))
    lam = lyapunov(cfg, sim) if fit > 0 else float("nan")
    info.update(nome=name, eeg=fit, lyap=lam, fitness=fit * chaos_gate(lam), act=float(np.mean(act[500:])),
                morti=float(1 - sim.state.alive.mean()), secs=round(time.time() - t0))
    return info

if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(4) as p, open(os.path.join(OUT, "risultati.jsonl"), "w") as fo:
        for r in p.imap_unordered(run, list(VARIANTI.items())):
            fo.write(json.dumps(r) + "\n"); fo.flush()
            if "motivo" in r: print(f"{r['nome']:22s} CONGELATA al ciclo {r['ciclo']} act={r['act']:.3f}", flush=True)
            else: print(f"{r['nome']:22s} fit={r['fitness']:.3f} eeg={r['eeg']:.3f} λ={r['lyap']:+.3f} β={r['beta']:+.2f} "
                        f"picco={r['peak']:.2f} H={r['entropy']:.2f} burst={r['burst']:.2f} act={r['act']:.2f} morti={r['morti']:.2f} ({r['secs']}s)", flush=True)
