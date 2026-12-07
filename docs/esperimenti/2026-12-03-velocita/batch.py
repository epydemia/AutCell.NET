"""Throughput di BatchSimulation (MLX o JAX): B reti insieme, più cicli per chiamata.

Uso: python batch.py [mlx|jax] lato [B ...]   (default mlx; B = 1 2 4 8 16 32 64)
Stampa, per ogni B e per chunk 1 (sincronizza a ogni ciclo) e 64, i ms per ciclo del
batch e le reti·cicli al secondo, cioè i cicli/s di tutte le reti sommate: è il numero da
confrontare con i cicli/s totali di parallelo.py (8 Numba × 1 thread ecc.).
Condizioni come in un compito vero: 2 canali d'ingresso sul 20% e 5% dei neuroni, 500
neuroni letti, media dei neuroni senza ingresso. Ricetta della membrana, semi diversi.
Con AUTCELL_MLX_DEVICE=cpu (MLX) o JAX_PLATFORMS=cpu (JAX) gira anche sulla CPU.
"""
import os, sys, time
REPO = os.environ.get("REPO", os.path.expanduser("~/dev/AutCell.NET")); sys.path.insert(0, REPO)
import numpy as np
from autcell.cli import _load_config
from autcell.analysis.long_tasks import channel_masks
import importlib

args = sys.argv[1:]
backend = args.pop(0) if args and args[0] in ("mlx", "jax") else "mlx"
BatchSimulation = importlib.import_module(f"autcell.{backend}_batch").BatchSimulation
side = int(args[0])
Bs = [int(b) for b in args[1:]] or [1, 2, 4, 8, 16, 32, 64]
T = int(os.environ.get("BATCH_T", "640"))
over = [f"grid.shape=[{side},{side},{side}]", "run.electrodes=[]", "neuron.gain=18", "neuron.slope=3.27", "neuron.refractory=2.61",
        "init.excitatory_inhibitory=[0.35,0.65]", "neuron.membrane_alpha=0.35"]
shape = (side,) * 3
N = side ** 3
masks = channel_masks(shape, [0.2, 0.05], seed=0, signed=[True, False])
rng = np.random.default_rng(0)
pick = rng.permutation(N)[:500]
quiet = np.flatnonzero((masks[0] == 0) & (masks[1] == 0))
U = np.stack([rng.uniform(-1, 1, T), rng.random(T) < 0.05], axis=1).astype(np.float32)
print(f"{backend}, lato {side}, {T} cicli per misura", flush=True)
print(f"{'B':>4} {'chunk':>6} {'ms/ciclo batch':>15} {'reti·cicli/s':>13}", flush=True)
for B in Bs:
    cfgs = [_load_config(os.path.join(REPO, "configs/default.toml"), over + [f"init.seed={s}"]) for s in range(B)]
    bs = BatchSimulation(cfgs)
    for chunk in (1, 64):
        bs.run(chunk * 2, U[:chunk * 2], masks, [1.0, 0.5], pick=pick, quiet=quiet, chunk=chunk)  # compila e scalda
        t = time.perf_counter()
        bs.run(T, U, masks, [1.0, 0.5], pick=pick, quiet=quiet, chunk=chunk)
        dt = (time.perf_counter() - t) / T
        print(f"{B:>4} {chunk:>6} {dt * 1000:>15.3f} {B / dt:>13.0f}", flush=True)
