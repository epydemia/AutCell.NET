"""Salva (o confronta) traiettorie di riferimento per verificare l'equivalenza bit per bit."""
import sys, os, numpy as np
sys.path.insert(0, os.path.expanduser("~/dev/AutCell.NET"))
from autcell.cli import _load_config
from autcell.simulation import Simulation
CASES = {
 "membrana": ["neuron.gain=18", "neuron.slope=3.27", "neuron.refractory=2.61", "init.excitatory_inhibitory=[0.35,0.65]", "neuron.membrane_alpha=0.35"],
 "default": [],
 "freq_retro_kandel": ['neuron.mode="frequency"', "plasticity.retro.enabled=true", "plasticity.kandel.enabled=true"],
 "additiva_aperta_l2": ['neuron.threshold_rule="additive"', 'grid.boundary="open"', "grid.levels=2", "plasticity.hebb.every=3"],
 "apoptosi": ["neuron.gain=1", "apoptosis.cycles=5", "apoptosis.net_level=50", "apoptosis.theta_level=5"],
 "no_preserve": ["plasticity.preserve_sign=false", "neuron.membrane_alpha=0.5"],
}
mode = sys.argv[1]
ok = True
for name, over in CASES.items():
    cfg = _load_config(os.path.expanduser("~/dev/AutCell.NET/configs/default.toml"), ["grid.shape=[10,11,12]", "run.electrodes=[[1,2,3]]", "run.histogram_every=7"] + over)
    sim = Simulation(cfg)
    for _ in range(80): sim.step()
    arrs = {k: v for k, v in sim.state.arrays().items()}
    arrs.update({"rec_" + k: v for k, v in sim.recorder.to_arrays().items()})
    f = f"ref_{name}.npz"
    if mode == "save":
        np.savez(f, **arrs)
    else:
        ref = np.load(f)
        bad = [k for k in ref.files if not np.array_equal(ref[k], arrs[k], equal_nan=True)]
        print(name, "IDENTICO" if not bad else f"DIVERSO: {bad}"); ok &= not bad
print("OK" if ok else "DIFFERENZE")
