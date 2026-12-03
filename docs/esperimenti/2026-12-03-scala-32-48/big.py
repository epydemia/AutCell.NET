"""Giro "rete grande": le 5 migliori del giro 3 a lato 32 e 48.
Misura il segnale globale e due "elettrodi" (sfere di raggio 3 e 6 al centro).
Uso: python big.py OUT"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ga3
from ga3 import Simulation, _load_config, REPO, lyapunov
from eegscore3 import score, chaos_gate
STEPS, SKIP = 4000, 500

def overrides(ind, side):
    inh = ind["inh"]
    return [f"grid.shape=[{side},{side},{side}]", "run.electrodes=[]",
            f"neuron.gain={ind['gain']}", f"neuron.slope={ind['slope']}", f"neuron.refractory={ind['refr']}",
            f"init.excitatory_inhibitory=[{1 - inh},{inh}]", f"init.weight_mean={ind['w_mean']}",
            f"init.weight_spread={ind['w_spread']}", f"plasticity.hebb.forget={ind['forget']}",
            f"plasticity.hebb.rate={ind['hebb_rate']}",
            f"plasticity.kandel.enabled={str(ind['kandel']).lower()}",
            f"plasticity.retro.enabled={str(ind['retro']).lower()}", f"plasticity.retro.decay={ind['retro_decay']}",
            f"neuron.mode={'\"frequency\"' if ind['freq_mode'] else '\"amplitude\"'}",
            f"neuron.threshold_rule={'\"additive\"' if ind.get('additive') else '\"multiplicative\"'}",
            f"neuron.threshold_step={ind.get('th_step', 0.1)}"]

def run(job):
    rank, ind, side, out = job
    t0 = time.time()
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), overrides(ind, side))
    sim = Simulation(cfg)
    c = (side - 1) / 2; g = np.indices((side,) * 3)
    r2 = sum((x - c) ** 2 for x in g)
    masks = {"globale": None, "elettrodo_r6": r2 <= 36, "elettrodo_r3": r2 <= 9}
    sig = {k: [] for k in masks}
    for i in range(STEPS):
        sim.step(); y = sim.state.buf[(sim.state.t - 1) % sim.state.buf.shape[0]]
        for k, m in masks.items():
            sig[k].append(float(y.mean() if m is None else y[m].mean()))
    arr = {k: np.asarray(v) for k, v in sig.items()}
    np.savez(os.path.join(out, f"act_{rank}_{side}.npz"), **arr)
    lam = lyapunov(cfg, sim); gate = chaos_gate(lam)
    res = dict(rank=rank, side=side, neuroni=side ** 3, lyap=lam, gate=gate, ind=ind, segnali={})
    for k, x in arr.items():
        s, ft = score(x[SKIP:])
        res["segnali"][k] = dict(eeg=round(s, 4), fitness=round(s * gate, 4),
                                 **{a: round(float(ft[a]), 3) for a in ("beta", "peak", "entropy", "burst", "hf", "cv") if a in ft})
    res["secs"] = round(time.time() - t0, 1)
    return res

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    best = json.load(open(os.path.join(HERE, "ga3/migliori.json")))[:5]
    jobs = [(r, b["ind"], s, out) for s in (48, 32) for r, b in enumerate(best)]
    with Pool(4) as p, open(os.path.join(out, "risultati.jsonl"), "a") as f:
        for res in p.imap_unordered(run, jobs):
            f.write(json.dumps(res) + "\n"); f.flush()
            sg = res["segnali"]
            print(f"RETE #{res['rank']+1} lato {res['side']}: λ={res['lyap']:+.3f} ({res['secs']/60:.1f} min) | " +
                  " | ".join(f"{k}: fit={v['fitness']:.3f} β={v.get('beta', float('nan')):+.2f} H={v.get('entropy', float('nan')):.2f}"
                             for k, v in sg.items()), flush=True)
    print("FINE", flush=True)
