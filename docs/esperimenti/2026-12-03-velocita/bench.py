"""ms/ciclo con la ricetta della membrana, per lato. Uso: python bench.py [backend] [lati...]"""
import os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
REPO = os.environ.get("REPO", os.path.expanduser("~/dev/AutCell.NET")); sys.path.insert(0, REPO)
from autcell.cli import _load_config
from autcell.simulation import Simulation
backend = sys.argv[1] if len(sys.argv) > 1 else "numpy"
sides = [int(x) for x in sys.argv[2:]] or [16, 32, 48]
for side in sides:
    over = [f"grid.shape=[{side},{side},{side}]", "run.electrodes=[]", "neuron.gain=18", "neuron.slope=3.27",
            "neuron.refractory=2.61", "init.excitatory_inhibitory=[0.35,0.65]", "neuron.membrane_alpha=0.35"]
    if backend != "numpy": over.append(f'run.backend="{backend}"')
    if len(sys.argv) > 1 and "stats" in os.environ.get("BENCH", ""): over.append("run.weight_stats_every=100")
    sim = Simulation(_load_config(os.path.join(REPO, "configs/default.toml"), over))
    for _ in range(5): sim.step()
    n = max(20, int(3e6 / side**3)); t = time.perf_counter()
    for _ in range(n): sim.step()
    dt = (time.perf_counter() - t) / n
    print(f"{backend:6} lato {side}: {dt*1000:7.2f} ms/ciclo ({side**3/dt/1e6:.2f} M neuroni·ciclo/s)", flush=True)
