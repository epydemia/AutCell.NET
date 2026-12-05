"""Secondo controllo dell'esperimento 20: la memoria lunga sta nella soglia adattiva?

Uso: python controllo_soglia.py CARTELLA_OUT

Rete "prestazioni" e "α 0,1–1", seme 0, compito "memoria" (30.000 cicli, stesse regole di
lunghi.py). Si registrano per gli stessi 500 neuroni senza ingresso sia l'attività y sia
la soglia θ e si decodifica il simbolo (1) dall'attività, (2) dalla sola soglia. Poi (3)
lo stesso compito con la soglia bloccata, dopo il riscaldamento, al suo valore medio per
neurone: se la memoria lunga sparisce, la porta la soglia.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lunghi as L
LT = L.LT
T = 30_000


def job(arg):
    nome, cond = arg; t0 = time.time()
    ind = L.to_ind(L.NETS[nome], L.mappa.base())
    sim = L.Simulation(L.alfa.config(ind, 0)); shape = sim.topo.shape; g = ind["gain"]
    for _ in range(5000): sim.step()
    th_fix = sim.state.theta.copy()
    if cond == "soglia bloccata":                   # valore medio di θ su 1.000 cicli, per neurone
        acc = np.zeros_like(sim.state.theta, dtype=np.float64)
        for _ in range(1000): sim.step(); acc += sim.state.theta
        th_fix = (acc / 1000).astype(sim.state.theta.dtype)
    rng = np.random.default_rng(1000 + L.TASKS.index("memoria"))
    Uc, label, since = LT.cues(T, rng)
    U = np.concatenate([rng.uniform(-1, 1, (T, 1)).astype(np.float32), Uc], axis=1)
    masks = LT.channel_masks(shape, (0.2, .05, .05, .05, .05), 0, signed=(True,) + (False,) * 4)
    amps = (L.C_IN * g,) + (L.EV * g,) * 4
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:L.N_READ]
    M = np.stack([m.reshape(-1) for m in masks]); a = np.asarray(amps, np.float32)
    Y = np.empty((T, len(pick)), np.float32); TH = np.empty((T, len(pick)), np.float32)
    for t in range(T):
        sim.ext = ((U[t] * a) @ M).reshape(shape)
        if cond == "soglia bloccata": sim.state.theta[...] = th_fix
        sim.step()
        Y[t] = sim.state.last_activity.reshape(-1)[pick]; TH[t] = sim.state.theta.reshape(-1)[pick]
    out = dict(nome=nome, cond=cond, secs=round(time.time() - t0, 1),
               attivita=LT.score_working_memory(Y, label, since, L.T0))
    if cond != "soglia bloccata":
        out["soglia"] = LT.score_working_memory(TH, label, since, L.T0)
    return out


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    J = [(n, c) for n in ("prestazioni", "α 0,1–1") for c in ("normale", "soglia bloccata")]
    with Pool(3) as pool, open(os.path.join(sys.argv[1], "controllo_soglia.jsonl"), "w") as f:
        for r in pool.imap_unordered(job, J):
            r.update(versione=L.versione(), hardware=L.hardware(3)); f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            print(json.dumps(r, ensure_ascii=False)[:400], flush=True)
    print("FINE", flush=True)
