"""Esperimento 22, controllo: con la soglia che dimentica in 20 cicli (λ 1/20) la memoria a
400–700 cicli resta. Dove sta allora? Si spegne anche Hebb.

Uso: python controllo_hebb.py [processi]   → controllo_hebb.jsonl

Compito "memoria" come in soglia.py, seme 0 e 1, per le due reti, soglia originale e λ 1/20:
- "hebb": come nella prova (Hebb acceso);
- "pesi fermi da 0": Hebb spento dall'inizio, i pesi restano quelli iniziali casuali;
- "pesi fermi dopo 5000": 5.000 cicli di riscaldamento senza ingresso con Hebb acceso, poi
  pesi fermi (come il controllo della prova 20).
Si controlla che i pesi non cambino davvero durante il compito.
"""
import os, sys, json
import numpy as np
from multiprocessing import Pool
import soglia as S

MODES = ("hebb", "fermi0", "fermi5000")


def run(j):
    nome, cond, mode, seed = j; eta, lam = S.CONDS[cond]
    ind = dict(S.to_ind(S.NETS[nome], S.mappa.base()), th_rate=eta, th_leak=lam)
    sim = S.Simulation(S.config(ind, seed)); g = ind["gain"]; T = S.LEN["memoria"]
    if mode == "fermi5000":
        for _ in range(5000): sim.step()
    if mode != "hebb": sim.config.plasticity.hebb.enabled = False
    w0 = np.array(sim.state.w, copy=True)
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
    dw = float(np.abs(np.asarray(sim.state.w) - w0).max())
    att = S.LT.score_working_memory(Y, label, since, S.T0)["wm_acc_bins"]
    th = S.LT.score_working_memory(np.log(np.maximum(TH, 1e-6)), label, since, S.T0)["wm_acc_bins"]
    ctrl = S.LT.score_working_memory(np.roll(Y, T // 2, axis=0), label, since, S.T0)["wm_acc"]
    return dict(nome=nome, cond=cond, modo=mode, seed=seed, att=att, soglia=th, controllo=ctrl, dw_max=dw,
                act=float(Y[S.T0:].mean()), versione=S.versione())


if __name__ == "__main__":
    J = [(n, c, m, s) for s in (0, 1) for n in S.NETS for c in ("orig", "λ1/20") for m in MODES]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as p, open(os.path.join(S.HERE, "controllo_hebb.jsonl"), "w") as f:
        for r in p.imap_unordered(run, J):
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            print(r["nome"], r["cond"], r["modo"], r["seed"], "att", r["att"]["400-700"], "θ", r["soglia"]["400-700"], "dw", r["dw_max"], flush=True)
    print("FINE", flush=True)
