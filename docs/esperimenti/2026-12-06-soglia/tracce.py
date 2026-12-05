"""Esperimento 22: tracce per capire dove sta la memoria. Uso: python tracce.py [processi]

Rifà il compito "memoria" (seme 0) per alcune condizioni e salva in ``tracce/`` l'attività e
log θ dei 500 neuroni letti, l'etichetta e il tempo dal simbolo.
"""
import os, sys
import numpy as np
from multiprocessing import Pool
import soglia as S

COND = [("prestazioni", "orig"), ("prestazioni", "λ1/20"), ("GA8 migliore", "orig"), ("GA8 migliore", "λ1/20")]


def run(nc):
    nome, cond = nc; eta, lam = S.CONDS[cond]
    ind = dict(S.to_ind(S.NETS[nome], S.mappa.base()), th_rate=eta, th_leak=lam)
    sim = S.Simulation(S.config(ind, 0)); g = ind["gain"]; T = S.LEN["memoria"]; seed = 0
    rng = np.random.default_rng(seed + 1000 + S.lunghi.TASKS.index("memoria"))
    white = rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    Uc, label, since = S.LT.cues(T, rng); U = np.concatenate([white, Uc], 1)
    masks = S.LT.channel_masks(sim.topo.shape, (0.2, .05, .05, .05, .05), 0, signed=(True,) + (False,) * 4)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:S.N_READ]
    M = np.stack([m.reshape(-1) for m in masks]); a = np.asarray((S.C_IN * g,) + (S.EV * g,) * 4, np.float32)
    Y = np.empty((T, S.N_READ), np.float32); TH = np.empty((T, S.N_READ), np.float32)
    for t in range(T):
        sim.ext = ((U[t] * a) @ M).reshape(sim.topo.shape); sim.step()
        Y[t] = sim.state.last_activity.reshape(-1)[pick]; TH[t] = sim.state.theta.reshape(-1)[pick]
    k = f"{nome}_{cond}".replace(" ", "_").replace("/", "-")
    os.makedirs(os.path.join(S.HERE, "tracce"), exist_ok=True)
    np.savez_compressed(os.path.join(S.HERE, "tracce", k + ".npz"), Y=Y, TH=TH, label=label, since=since,
                        wm=S.LT.score_working_memory(Y, label, since, S.T0)["wm_acc_bins"]["400-700"])
    return k


if __name__ == "__main__":
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as p:
        for k in p.imap_unordered(run, COND): print("fatto", k, flush=True)
