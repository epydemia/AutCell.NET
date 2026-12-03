"""Stessa rete (migliore del giro 4) con i due backend: punteggio EEG e statistiche."""
import os, sys, json, time
os.environ["NUMBA_NUM_THREADS"] = "1"; os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
from multiprocessing import Pool
from robust import overrides
from ga4 import Simulation, _load_config, REPO
from eegscore3 import score
def run(job):
    backend, seed = job
    ind = json.load(open(os.path.join(HERE, "ga4/migliori.json")))[0]["ind"]
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), overrides(ind, seed) + [f'run.backend="{backend}"', "run.weight_stats_every=1000"])
    sim = Simulation(cfg); act = []; t0 = time.time()
    for _ in range(5000):
        sim.step(); act.append(float(sim.state.last_activity.mean()))
    x = np.asarray(act); s, ft = score(x[1500:])
    return backend, seed, round(s, 3), round(ft.get("beta", float("nan")), 2), round(float(x[1500:].mean()), 4), round(ft.get("cv", 0), 4), round(time.time() - t0, 1)
if __name__ == "__main__":
    with Pool(4) as p:
        for r in p.imap(run, [(b, s) for s in (0, 2, 3) for b in ("numpy", "numba")]):
            print("%-6s seme %d: EEG %.3f β %+.2f attività %.4f cv %.4f (%.0fs)" % r, flush=True)
