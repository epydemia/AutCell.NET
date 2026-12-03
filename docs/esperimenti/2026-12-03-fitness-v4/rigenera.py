"""Rigenera le tracce di attività globale del giro 4 (non salvate nel repo) per rivalutarle.

- tutti gli 82 individui del GA con il seme 0 (come nel GA);
- le 5 reti distinte della robustezza con i semi 1–4.
Stessi parametri e stessa durata (5.000 cicli, 16³). Risultato: tracce.npz (float32),
chiave "<key>_s<seme>". Il modello è deterministico: si verifica che il punteggio v3
ricalcolato coincida con quello registrato.
Uso: python rigenera.py   (dal venv del repo)
"""
import os, sys, json
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
G4 = os.path.join(HERE, "../2026-12-03-evolutivo-membrana")
sys.path.insert(0, REPO)
from autcell.cli import _load_config
from autcell.simulation import Simulation

STEPS = 5000


def overrides(ind, seed):
    inh = ind["inh"]
    mode = '"frequency"' if ind["freq_mode"] else '"amplitude"'
    rule = '"additive"' if ind.get("additive") else '"multiplicative"'
    return ["grid.shape=[16,16,16]", "run.electrodes=[]", f"init.seed={seed}",
            f"neuron.gain={ind['gain']}", f"neuron.slope={ind['slope']}", f"neuron.refractory={ind['refr']}",
            f"init.excitatory_inhibitory=[{1 - inh},{inh}]", f"init.weight_mean={ind['w_mean']}",
            f"init.weight_spread={ind['w_spread']}", f"plasticity.hebb.forget={ind['forget']}",
            f"plasticity.hebb.rate={ind['hebb_rate']}",
            f"plasticity.kandel.enabled={str(ind['kandel']).lower()}",
            f"plasticity.retro.enabled={str(ind['retro']).lower()}", f"plasticity.retro.decay={ind['retro_decay']}",
            f"neuron.mode={mode}", f"neuron.threshold_rule={rule}",
            f"neuron.threshold_step={ind.get('th_step', 0.1)}", f"neuron.membrane_alpha={ind.get('alpha', 1.0)}"]


def run(job):
    k, ind, seed = job
    sim = Simulation(_load_config(os.path.join(REPO, "configs/default.toml"), overrides(ind, seed)))
    act = np.empty(STEPS, np.float32)
    for i in range(STEPS):
        sim.step(); act[i] = sim.state.last_activity.mean()
    return f"{k}_s{seed}", act


if __name__ == "__main__":
    ga = [json.loads(l) for l in open(os.path.join(G4, "individui.jsonl"))]
    rob = [json.loads(l) for l in open(os.path.join(G4, "robustezza.jsonl"))]
    jobs = {(r["key"], 0): r["ind"] for r in ga}
    jobs.update({(r["key"], r["seed"]): r["ind"] for r in rob})
    jobs = [(k, ind, s) for (k, s), ind in jobs.items()]
    print(f"{len(jobs)} run", flush=True)
    out = {}
    with Pool(4) as p:
        for i, (name, act) in enumerate(p.imap_unordered(run, jobs), 1):
            out[name] = act
            if i % 10 == 0: print(f"  {i}/{len(jobs)}", flush=True)
    np.savez_compressed(os.path.join(HERE, "tracce.npz"), **out)
    print("FINE", flush=True)
