import os, sys, time, resource
os.environ["OMP_NUM_THREADS"]="1"
sys.path.insert(0, os.path.expanduser("~/dev/AutCell.NET"))
from autcell.cli import _load_config
from autcell.simulation import Simulation
side=int(sys.argv[1]); freq=sys.argv[2]=="f"
over=[f"grid.shape=[{side},{side},{side}]","run.electrodes=[]","neuron.gain=6.0","neuron.slope=3.27",
 "neuron.refractory=2.61","init.excitatory_inhibitory=[0.35,0.65]"]
if freq: over+=['neuron.mode="frequency"',"plasticity.retro.enabled=true","plasticity.kandel.enabled=true"]
cfg=_load_config(os.path.expanduser("~/dev/AutCell.NET/configs/default.toml"),over)
t=time.time(); sim=Simulation(cfg); ti=time.time()-t
for _ in range(10): sim.step()
t=time.time(); N=40
for _ in range(N): sim.step()
dt=(time.time()-t)/N
print(f"lato {side} {'freq' if freq else 'ampl'}: {side**3} neuroni, init {ti:.1f}s, {dt*1000:.0f} ms/ciclo, 4000 cicli = {dt*4000/60:.1f} min, RAM {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MB")
