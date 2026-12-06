"""Confronto equo dei backend sulla CPU, nelle condizioni di un compito vero.

Uso: python confronto_cpu.py backend lato cicli [B]
  backend: numba | jax | mlx (numba con Simulation + drive_channels, come gli esperimenti;
           jax e mlx con BatchSimulation.run, B reti, 64 cicli per chiamata)
Stampa ms per ciclo di rete (tempo / (cicli · B)). Ingresso a 2 canali (20% e 5% dei
neuroni), 500 neuroni letti, media dei neuroni senza ingresso: come lunghi.py.
Per misurare un core solo: ``taskset -c 0 python confronto_cpu.py ...``; per il
throughput, più processi ciascuno sul suo core, poi somma di 1000/ms.
"""
import os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("JAX_PLATFORMS", "cpu")
os.environ.setdefault("AUTCELL_MLX_DEVICE", "cpu")
REPO = os.environ.get("REPO", os.path.expanduser("~/dev/AutCell.NET")); sys.path.insert(0, REPO)
import importlib
import numpy as np
from autcell.cli import _load_config
from autcell.simulation import Simulation
from autcell.analysis.long_tasks import channel_masks, drive_channels

backend, side, T = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
B = int(sys.argv[4]) if len(sys.argv) > 4 else 1
over = [f"grid.shape=[{side},{side},{side}]", "run.electrodes=[]", "neuron.gain=18", "neuron.slope=3.27",
        "neuron.refractory=2.61", "init.excitatory_inhibitory=[0.35,0.65]", "neuron.membrane_alpha=0.35",
        "run.weight_stats_every=100"]
shape, N = (side,) * 3, side ** 3
masks = channel_masks(shape, [0.2, 0.05], seed=0, signed=[True, False])
rng = np.random.default_rng(0)
pick = rng.permutation(N)[:500]
quiet = np.flatnonzero((masks[0] == 0) & (masks[1] == 0))
U = np.stack([rng.uniform(-1, 1, T + 128), rng.random(T + 128) < 0.05], axis=1).astype(np.float32)
amps = [1.0, 0.5]
cfgs = [_load_config(os.path.join(REPO, "configs/default.toml"), over + [f"init.seed={s}"]) for s in range(B)]
if backend == "numba":
    if B != 1:
        raise SystemExit("numba: una rete per processo")
    for c in cfgs:
        c.run.backend = "numba"
    sim = Simulation(cfgs[0])
    drive_channels(sim, U[:128], masks, amps, pick, quiet)          # compila e scalda
    t = time.perf_counter()
    drive_channels(sim, U[128:], masks, amps, pick, quiet)
else:
    bs = importlib.import_module(f"autcell.{backend}_batch").BatchSimulation(cfgs)
    bs.run(128, U[:128], masks, amps, pick=pick, quiet=quiet, chunk=64)
    t = time.perf_counter()
    bs.run(T, U[128:], masks, amps, pick=pick, quiet=quiet, chunk=64)
print(f"{(time.perf_counter() - t) / (T * B) * 1000:.3f}", flush=True)
