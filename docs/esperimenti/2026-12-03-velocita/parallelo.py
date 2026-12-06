"""ms/ciclo di un processo su run lunghi, per misurare il throughput con più processi in parallelo.

Uso: python parallelo.py backend lato cicli   (stampa i ms/ciclo)
Esempio (3 processi MLX + 5 Numba a 32³, throughput = somma di 1000/ms):
  for i in 1 2 3; do python parallelo.py mlx 32 3000 & done
  for i in 1 2 3 4 5; do NUMBA_NUM_THREADS=1 python parallelo.py numba 32 3000 & done; wait
"""
import os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
REPO = os.environ.get("REPO", os.path.expanduser("~/dev/AutCell.NET")); sys.path.insert(0, REPO)
from autcell.cli import _load_config
from autcell.simulation import Simulation
backend, side, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
over = [f"grid.shape=[{side},{side},{side}]", "run.electrodes=[]", "neuron.gain=18", "neuron.slope=3.27",
        "neuron.refractory=2.61", "init.excitatory_inhibitory=[0.35,0.65]", "neuron.membrane_alpha=0.35",
        "run.weight_stats_every=100"]
if backend != "numpy": over.append(f'run.backend="{backend}"')
sim = Simulation(_load_config(os.path.join(REPO, "configs/default.toml"), over))
for _ in range(10): sim.step()
t = time.perf_counter()
for _ in range(n): sim.step()
print(f"{(time.perf_counter() - t) / n * 1000:.2f}", flush=True)
