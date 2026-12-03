"""Robustezza delle reti migliori del giro 4: stessi parametri, semi casuali diversi (16³)."""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], "ga4"] + sys.argv[1:]  # ga4 legge OUT da argv
import ga4
from ga4 import Simulation, _load_config, REPO, score, chaos_gate, lyapunov, key, STEPS, SKIP

def overrides(ind, seed):
    inh = ind["inh"]
    return [f"grid.shape=[16,16,16]", "run.electrodes=[]", f"init.seed={seed}",
            f"neuron.gain={ind['gain']}", f"neuron.slope={ind['slope']}", f"neuron.refractory={ind['refr']}",
            f"init.excitatory_inhibitory=[{1 - inh},{inh}]", f"init.weight_mean={ind['w_mean']}",
            f"init.weight_spread={ind['w_spread']}", f"plasticity.hebb.forget={ind['forget']}",
            f"plasticity.hebb.rate={ind['hebb_rate']}",
            f"plasticity.kandel.enabled={str(ind['kandel']).lower()}",
            f"plasticity.retro.enabled={str(ind['retro']).lower()}", f"plasticity.retro.decay={ind['retro_decay']}",
            f"neuron.mode={'\"frequency\"' if ind['freq_mode'] else '\"amplitude\"'}",
            f"neuron.threshold_rule={'\"additive\"' if ind.get('additive') else '\"multiplicative\"'}",
            f"neuron.threshold_step={ind.get('th_step', 0.1)}", f"neuron.membrane_alpha={ind.get('alpha', 1.0)}"]

def run(job):
    k, ind, seed, out = job; t0 = time.time()
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), overrides(ind, seed))
    sim = Simulation(cfg); act = []
    for _ in range(STEPS):
        sim.step(); act.append(float(sim.state.last_activity.mean()))
    x = np.asarray(act); np.save(os.path.join(out, f"act_{k}_s{seed}.npy"), x.astype(np.float32))
    s, ft = score(x[SKIP:])
    lam = lyapunov(cfg, sim) if s > 0 else float("nan")
    g = chaos_gate(lam)
    return dict(key=k, seed=seed, ind=ind, fitness=round(s * g, 4), eeg=round(s, 4), lyap=lam,
                **{a: round(float(ft[a]), 3) for a in ("beta", "peak", "fpeak", "entropy", "burst", "hf", "cv") if a in ft},
                secs=round(time.time() - t0, 1))

if __name__ == "__main__":
    out = os.path.join(HERE, "robust"); os.makedirs(out, exist_ok=True)
    rs = [json.loads(l) for l in open(os.path.join(HERE, "ga4/individui.jsonl"))]
    best = sorted(rs, key=lambda r: -r["fitness"])[:6]
    jobs = [(r["key"], r["ind"], s, out) for r in best for s in (1, 2, 3, 4)]
    with Pool(4) as p, open(os.path.join(out, "risultati.jsonl"), "a") as f:
        for r in p.imap_unordered(run, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            i = r["ind"]
            print(f"RIS {r['key']} g={i['gain']:.1f} α={i['alpha']:.2f} seme {r['seed']}: fit={r['fitness']:.3f} eeg={r['eeg']:.3f} "
                  f"λ={r['lyap']:+.3f} β={r.get('beta', float('nan')):+.2f}", flush=True)
    print("FINE", flush=True)
