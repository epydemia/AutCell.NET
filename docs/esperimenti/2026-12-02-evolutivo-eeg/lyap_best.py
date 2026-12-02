import sys, os, json
os.environ["OMP_NUM_THREADS"] = "1"
S = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0], S + "/ga1"]; sys.path.insert(0, S)
import ga
from multiprocessing import Pool
from autcell.analysis import lyapunov_twin
from autcell.cli import _load_config

def over(ind):
    inh = ind["inh"]
    return [f"grid.shape=[16,16,16]", "run.electrodes=[]", f"neuron.gain={ind['gain']}", f"neuron.slope={ind['slope']}",
            f"neuron.refractory={ind['refr']}", f"init.excitatory_inhibitory=[{1-inh},{inh}]",
            f"init.weight_mean={ind['w_mean']}", f"init.weight_spread={ind['w_spread']}",
            f"plasticity.hebb.forget={ind['forget']}", f"plasticity.hebb.rate={ind['hebb_rate']}",
            f"plasticity.kandel.enabled={str(ind['kandel']).lower()}", f"plasticity.retro.enabled={str(ind['retro']).lower()}",
            f"plasticity.retro.decay={ind['retro_decay']}", "neuron.mode=" + ('"frequency"' if ind["freq_mode"] else '"amplitude"')]

def lyap(r):
    import numpy as np
    from autcell.simulation import Simulation
    cfg = _load_config(os.path.expanduser("~/dev/AutCell.NET/configs/default.toml"), over(r["ind"]))
    eps = 1e-4; a = Simulation(cfg)
    for _ in range(1500): a.step()
    b = Simulation(cfg, a.state.copy())
    pert = np.random.default_rng(1).standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (eps / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w", "conc"); ls = 0.0; flips = 0
    for _ in range(1000):
        a.step(); b.step()
        flips += int((a.state.active_count != b.state.active_count).sum())
        diffs = [getattr(b.state, k).astype(np.float64) - getattr(a.state, k) for k in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        ls += np.log(d / eps)
        for k, x in zip(keys, diffs):
            setattr(b.state, k, (getattr(a.state, k) + x * (eps / d)).astype(np.float32))
        b.state.active_count = a.state.active_count.copy(); b.state.quiet_count = a.state.quiet_count.copy()
        b.state.alive = a.state.alive.copy()
    return r["key"], ls / 1000, flips / 1000

if __name__ == "__main__":
  best = json.load(open(S + "/ga1/migliori.json"))[:4]
  with Pool(4) as p:
    for k, l, fl in p.imap_unordered(lyap, best): print(k, "%+.4f" % l, "flip contatori/ciclo %.2f" % fl, flush=True)
