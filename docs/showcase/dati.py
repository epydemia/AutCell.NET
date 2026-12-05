"""Showcase: genera i dati delle scene (un processo solo).

Uso: python dati.py CARTELLA_OUT

Scene (rete 16³, nessun talamo, stesse funzioni e reti della prova 20):
- "metronomo": rete α 0,1–1, ritmo di periodo 60 con continuazione; un lettore lineare
  allenato sul primo 70% stima la fase; si salvano l'attività di tutti i neuroni e la fase
  stimata in un blocco del 30% di prova (mai visto dal lettore);
- "memoria": rete α 0,1–1, 4 simboli con rumore distrattore; il lettore dice qual è
  l'ultimo simbolo; si salvano due simboli del tratto di prova;
- "regimi": tre reti con lo stesso ingresso bianco sul 20% dei neuroni: una che si spegne,
  una caotica, quella al bordo del caos (α 0,1–1); 400 cicli ciascuna.
Il controllo del caso (stati spostati) è quello della prova 20.
"""
import os, sys, json
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(HERE, "../esperimenti")
for d in ("2026-12-05-compiti-lunghi", "2026-12-04-talamo-2", "2026-12-04-ga-prestazioni"):
    sys.path.insert(0, os.path.join(E, d))
from talamo2 import mappa, C_IN, Simulation
import alfa
from ga7 import to_ind
from autcell.analysis import long_tasks as LT

EDGE = dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1)        # α 0,1–1, la migliore della prova 21
NETS = {"spenta": dict(gain=1.5, inh=0.85, alpha=1.0, ratio=1.0),
        "caotica": dict(gain=18.5, inh=0.5, alpha=0.2, ratio=1.0),
        "bordo": EDGE}
EV, T0 = 0.5, 2000


def sim_of(g, seed=0):
    return Simulation(alfa.config(to_ind(g, mappa.base()), seed))


def fit(X, Y, tr, ridge=1e-4):
    mu, sd = X[tr].mean(0), X[tr].std(0); k = sd > 1e-9
    Z = (X[:, k] - mu[k]) / sd[k]; ym = Y[tr].mean(0)
    A = Z[tr].T @ Z[tr] + ridge * len(tr) * np.eye(k.sum())
    b = np.linalg.solve(A, Z[tr].T @ (Y[tr] - ym))
    return Z @ b + ym


def run(sim, U, masks, amps, pick, win):
    """Come LT.drive_channels, ma salva anche l'attività di tutti i neuroni nel tratto ``win``."""
    shape = sim.topo.shape; M = np.stack([m.reshape(-1) for m in masks]); a = np.asarray(amps, np.float32)
    S = np.empty((len(U), len(pick)), np.float32); F = np.empty((win[1] - win[0], M.shape[1]), np.float16)
    for t in range(len(U)):
        sim.ext = ((U[t] * a) @ M).reshape(shape); sim.step()
        act = sim.state.last_activity.reshape(-1); S[t] = act[pick]
        if win[0] <= t < win[1]: F[t - win[0]] = act
    sim.ext = None
    return S, F


def readers(masks, shape):
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    return np.random.default_rng(1).permutation(quiet)[:500]


def metronomo(out):
    sim = sim_of(EDGE); g = EDGE["gain"]; T, P = 13200, 60
    rng = np.random.default_rng(0 + 1000 + 3)
    U, phase, part = LT.rhythm(T, P, rng)
    masks = LT.channel_masks(sim.topo.shape, (0.1,), 0, signed=(False,))
    n_tr = T0 + int((T - T0) * 0.7)
    starts = [t for t in range(n_tr + 1, T - 600) if part[t] == 1 and part[t - 1] != 1]
    s0 = starts[0]; win = (s0 - 90, s0 + 8 * P + 90)
    S, F = run(sim, U, masks, (EV * g,), readers(masks, sim.topo.shape), win)
    keep = np.flatnonzero(part > 0); tr = keep[(keep >= T0) & (keep < n_tr)]
    Y = np.stack([np.sin(phase), np.cos(phase)], 1)
    pred = fit(S.astype(np.float64), Y, tr)
    ph_hat = np.mod(np.arctan2(pred[:, 0], pred[:, 1]), 2 * np.pi)
    sl = slice(*win)
    np.savez_compressed(os.path.join(out, "metronomo.npz"), frames=F, u=U[sl, 0], phase=phase[sl], part=part[sl],
                        ph_hat=ph_hat[sl], mask=masks[0].reshape(-1), P=P, t0=win[0])
    te = keep[keep >= n_tr]; dz = np.exp(1j * (ph_hat[te] - phase[te]))
    return dict(R_on=float(abs(dz[part[te] == 1].mean())), R_off=float(abs(dz[part[te] == 2].mean())), finestra=win)


def memoria(out):
    sim = sim_of(EDGE); g = EDGE["gain"]; T = 40000
    rng = np.random.default_rng(0 + 1000 + 2)
    white = rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    Uc, label, since = LT.cues(T, rng); U = np.concatenate([white, Uc], 1)
    masks = LT.channel_masks(sim.topo.shape, (0.2, .05, .05, .05, .05), 0, signed=(True,) + (False,) * 4)
    n_tr = T0 + int((T - T0) * 0.7)
    cue_t = [t for t in range(n_tr, T - 1400) if since[t] == 0]
    # due simboli diversi consecutivi, il primo seguito da una pausa lunga
    i = next(k for k in range(len(cue_t) - 2) if label[cue_t[k]] != label[cue_t[k + 1]] and cue_t[k + 1] - cue_t[k] >= 550)
    win = (cue_t[i] - 60, cue_t[i + 2] if cue_t[i + 2] - cue_t[i] < 1500 else cue_t[i + 1] + 600)
    S, F = run(sim, U, masks, (C_IN * g,) + (EV * g,) * 4, readers(masks, sim.topo.shape), win)
    tr = np.arange(max(T0, int(np.argmax(label >= 0))), n_tr)
    pred = fit(S.astype(np.float64), np.eye(4)[np.maximum(label, 0)], tr)
    sl = slice(*win)
    np.savez_compressed(os.path.join(out, "memoria.npz"), frames=F, u=U[sl], label=label[sl], since=since[sl], pred=pred[sl],
                        masks=np.stack([m.reshape(-1) for m in masks]), t0=win[0])
    te = np.arange(n_tr, T); ok = (since[te] >= 5)
    acc = LT.balanced_acc(pred[te].argmax(1)[ok], label[te][ok])
    return dict(acc=float(acc), finestra=win)


def regimi(out):
    res = {}
    for nome, gg in NETS.items():
        sim = sim_of(gg); g = gg["gain"]; T = 2400
        rng = np.random.default_rng(7)
        U = rng.uniform(-1, 1, (T, 1)).astype(np.float32)
        masks = LT.channel_masks(sim.topo.shape, (0.2,), 0, signed=(True,))
        S, F = run(sim, U, masks, (C_IN * g,), readers(masks, sim.topo.shape), (T - 400, T))
        np.savez_compressed(os.path.join(out, f"regime_{nome}.npz"), frames=F, mask=masks[0].reshape(-1))
        q = S[-400:]
        res[nome] = dict(att=float(q.mean()), var_t=float(q.std(0).mean()))
    return res


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    r = dict(regimi=regimi(out)); print(r, flush=True)
    r["metronomo"] = metronomo(out); print(r["metronomo"], flush=True)
    r["memoria"] = memoria(out); print(r["memoria"], flush=True)
    json.dump(r, open(os.path.join(out, "riassunto.json"), "w"), indent=1, default=str)
