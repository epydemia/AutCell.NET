"""Prova pilota "EEG sotto carico": lo spettro delle reti mentre lavorano, e le prestazioni.

Uso: python carico.py CARTELLA_OUT [processi]   (riprende da sola: salta i punti già fatti)

Domanda: misurato **durante** l'ingresso (come in un cervello, che non è mai a riposo),
lo spettro dell'attività è più "da EEG" nelle reti che eseguono meglio i compiti?

Stessa griglia della mappa (`../2026-12-03-eeg-memoria/mappa.py`): rete A, guadagno (13) ×
α (7) × inibizione (4), seme 0 → 364 run. Per ogni run, da una rete appena creata:
1. **ingresso bianco** u uniforme in [−1, 1], ampiezza 0,3 · guadagno sul 20% dei neuroni
   (come per la memoria), 10.000 cicli:
   - compiti (MC, capacità quadratica e incrociata, NARMA-10) sugli ultimi 7.000;
   - EEG v4 sugli ultimi 5.000 dell'attività media dei neuroni **senza** ingresso (l'
     "elettrodo" non vede direttamente lo stimolo) e, per confronto, di tutta la rete;
   - λ condizionato all'ingresso (gemelli che ricevono lo stesso ingresso, 400 cicli);
2. **ingresso 1/f** (rumore rosa, stessa deviazione standard), 6.000 cicli, EEG sugli
   ultimi 5.000. Attenzione: qui un fondo 1/f può venire dall'ingresso stesso; si confronta
   con il punteggio dell'ingresso.
Le misure a riposo (EEG, λ, MC dello stesso punto con il seme 0) sono in `mappa.jsonl`.
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-03-eeg-memoria"))
import mappa
from ga6 import REPO, key, versione, hardware, _overrides5, _load_config, Simulation, score, task_scores, EPS
from autcell.analysis.memory import input_weights

GAINS, ALPHAS, INHS = mappa.GAINS, mappa.ALPHAS, mappa.INHS
SEED = 0
C_IN, FRAC = 0.3, 0.2
W_STEPS, W_TASK, P_STEPS, EEG_N, TWIN = 10_000, 7_000, 6_000, 5_000, 400


def pink(n, rng, std):
    """Rumore 1/f (potenza ∝ 1/f) con deviazione standard ``std``."""
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n); f[0] = f[1]
    x = np.fft.irfft(X / np.sqrt(f), n); x -= x.mean()
    return x * (std / x.std())


def eeg(x):
    sc, ft = score(np.asarray(x, float))
    return dict(eeg=round(sc, 4), beta=ft.get("beta"), beta_low=ft.get("beta_low"), peak=ft.get("peak"),
                fpeak=ft.get("fpeak"), hf=ft.get("hf"), cv=ft.get("cv"), motivo=ft.get("motivo"))


def lyap_driven(cfg, a, win, us):
    """Benettin con gemello, entrambi con lo stesso ingresso esterno ``us · win``."""
    b = Simulation(cfg, a.state.copy())
    pert = np.random.default_rng(1).standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (EPS / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w", "conc", "v"); ls = 0.0
    for t in range(len(us)):
        a.ext = b.ext = us[t] * win
        a.step(); b.step()
        diffs = [getattr(b.state, k).astype(np.float64) - getattr(a.state, k) for k in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        if d == 0.0: return float("-inf")
        ls += np.log(d / EPS)
        for k, x in zip(keys, diffs):
            setattr(b.state, k, (getattr(a.state, k) + x * (EPS / d)).astype(np.float32))
        b.state.active_count = a.state.active_count.copy(); b.state.quiet_count = a.state.quiet_count.copy()
        b.state.alive = a.state.alive.copy()
    a.ext = None
    return float(ls / len(us))


def evaluate(job):
    ind, out = job
    t0 = time.time(); k = key(ind)
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), _overrides5(ind, SEED))
    sim = Simulation(cfg)
    shape = sim.topo.shape
    win = input_weights(shape, FRAC, 0)
    quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet.size)[:1000]
    amp = C_IN * ind["gain"]
    rng = np.random.default_rng(SEED + 1000)
    uw = rng.uniform(-1, 1, W_STEPS)
    act_q = np.empty(W_STEPS, np.float32); act_all = np.empty(W_STEPS, np.float32)
    states = np.empty((W_TASK, len(pick)), np.float32)
    for t in range(W_STEPS):
        sim.ext = (amp * uw[t]) * win
        sim.step()
        a = sim.state.last_activity.reshape(-1)
        act_q[t] = a[quiet].mean(); act_all[t] = a.mean()
        if t >= W_STEPS - W_TASK: states[t - (W_STEPS - W_TASK)] = a[pick]
    ts = task_scores(states, uw[-W_TASK:], 500, max_delay=50, nl_delay=10)
    e_w = eeg(act_q[-EEG_N:]); e_all = eeg(act_all[-EEG_N:])
    lam = lyap_driven(cfg, sim, win, amp * rng.uniform(-1, 1, TWIN))
    up = pink(P_STEPS, np.random.default_rng(SEED + 2000), uw.std())
    act_p = np.empty(P_STEPS, np.float32)
    for t in range(P_STEPS):
        sim.ext = (amp * up[t]) * win
        sim.step(); act_p[t] = sim.state.last_activity.reshape(-1)[quiet].mean()
    sim.ext = None
    e_p = eeg(act_p[-EEG_N:])
    np.save(os.path.join(out, "tracce", f"{k}_bianco.npy"), act_q[-EEG_N:])
    np.save(os.path.join(out, "tracce", f"{k}_rosa.npy"), act_p[-EEG_N:])
    w = act_q[-500:]
    return dict(key=k, seed=SEED, gain=ind["gain"], alpha=ind["alpha"], inh=ind["inh"],
                mc=round(ts["mc"], 3), qc=round(ts["qc"], 3), xc=round(ts["xc"], 3), narma=round(ts["narma_nrmse"], 4),
                r2=[round(v, 4) for v in ts["r2"]], lyap_carico=lam,
                bianco=e_w, bianco_tutti=e_all, rosa=e_p,
                act=float(act_q[-EEG_N:].mean()), cv=float(act_q[-EEG_N:].std() / max(act_q[-EEG_N:].mean(), 1e-12)),
                ferma=bool(w.std() / max(w.mean(), 1e-9) < 1e-4), morti=float(1 - sim.state.alive.mean()),
                secs=round(time.time() - t0, 1))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    ref = pink(P_STEPS, np.random.default_rng(SEED + 2000), np.random.default_rng(SEED + 1000).uniform(-1, 1, W_STEPS).std())
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, seme=SEED, c_in=C_IN,
                bianco_cicli=W_STEPS, rosa_cicli=P_STEPS, eeg_finestra=EEG_N, fitness_fn="eegscore4.py (solo misura)",
                eeg_ingresso_rosa=eeg(ref[-EEG_N:]))
    path = os.path.join(OUT, "carico.jsonl")
    done = {r["key"] for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    b = mappa.base()
    jobs = [(dict(b, gain=float(g), alpha=float(a), inh=float(h)), OUT) for g in GAINS for a in ALPHAS for h in INHS]
    random.Random(7).shuffle(jobs)
    jobs = [j for j in jobs if key(j[0]) not in done]
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] g={r['gain']:<4} α={r['alpha']:<4} "
                  f"inh={r['inh']:<4}: MC={r['mc']:5.2f} QC={r['qc']:5.2f} NARMA={r['narma']:.2f} λc={r['lyap_carico']:+.3f} "
                  f"EEG bianco={r['bianco']['eeg']:.2f} (β {r['bianco']['beta'] or 0:+.2f}) rosa={r['rosa']['eeg']:.2f} "
                  f"[{r['secs']:.0f}s]", flush=True)
    print("FINE", flush=True)
