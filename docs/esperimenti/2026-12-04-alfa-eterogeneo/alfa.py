"""α eterogeneo: un fondo 1/f senza sincronia nelle reti che lavorano bene?

Uso: python alfa.py CARTELLA_OUT [processi]   (riprende da sola)

Idea (esperimento 13, "Teorie e idee" n. 1): una somma di filtri con costanti di tempo
distribuite log-uniformemente su più scale dà uno spettro 1/f anche senza dinamica
collettiva. Qui ogni neurone ha il suo α, log-uniforme in [α_min, α_max]
(`neuron.membrane_alpha_min`), e si guarda se le reti al bordo del caos sotto carico, le
migliori nei compiti (esperimento 14), acquistano un fondo 1/f senza perdere prestazioni.

Rete A, 16³. Griglia:
- serie 1, α_max = 1: guadagno 2, 3, 4, 5, 6, 8 × inibizione 0,5, 0,65 × α_min 1 (controllo
  omogeneo), 0,3, 0,1, 0,03, 0,01, 0,003;
- serie 2, α_max = 0,5: stessi guadagni e inibizioni × α_min 0,5 (controllo), 0,1, 0,03, 0,01;
2 semi, 240 run. Per ogni run:
- **a riposo**: 8.000 cicli senza ingresso (3.000 scartati) → EEG v4, λ, deriva;
- **sotto carico**, da una rete nuova, esattamente come `../2026-12-04-carico/carico.py`:
  ingresso bianco 10.000 cicli → compiti, EEG dei neuroni senza ingresso, λ sotto carico;
  ingresso rosa 6.000 cicli → EEG.
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-carico"))
import carico
from carico import mappa, pink, eeg, lyap_driven, C_IN, FRAC, W_STEPS, W_TASK, P_STEPS, EEG_N, TWIN
from ga6 import REPO, key, versione, hardware, _overrides5, _load_config, Simulation, task_scores, lyapunov
from autcell.analysis.memory import input_weights

GAINS = (2, 3, 4, 5, 6, 8)
INHS = (0.5, 0.65)
SERIES = [(1.0, (1.0, 0.3, 0.1, 0.03, 0.01, 0.003)), (0.5, (0.5, 0.1, 0.03, 0.01))]
SEEDS = (0, 1)
STEPS, SKIP = 8000, 3000


def config(ind, seed):
    ov = _overrides5(ind, seed) + [f"neuron.membrane_alpha_min={ind['alpha_min'] if ind['alpha_min'] < ind['alpha'] else 0.0}"]
    return _load_config(os.path.join(REPO, "configs/default.toml"), ov)


def evaluate(job):
    ind, seed, out = job
    t0 = time.time(); k = key(ind) + f"_m{ind['alpha_min']:g}"
    cfg = config(ind, seed)
    # --- a riposo ---
    sim = Simulation(cfg); n = sim.state.alive.size
    act = np.empty(STEPS, np.float32)
    for i in range(STEPS):
        sim.step(); act[i] = float(sim.state.last_activity.sum()) / n
    x = act[SKIP:].astype(float); w = act[-500:]
    frozen = bool(w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-4)
    e_r = dict(eeg=0.0, motivo="congelata") if frozen else eeg(x)
    lam_r = lyapunov(cfg, sim)
    th = len(x) // 3; tt = np.arange(len(x)); det = x - np.polyval(np.polyfit(tt, x, 1), tt)
    drift = float(abs(x[-th:].mean() - x[:th].mean()) / max(det.std(), 1e-12))
    # --- sotto carico (come carico.py) ---
    sim = Simulation(cfg)
    win = input_weights(sim.topo.shape, FRAC, 0); quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet.size)[:1000]
    amp = C_IN * ind["gain"]; rng = np.random.default_rng(seed + 1000)
    uw = rng.uniform(-1, 1, W_STEPS)
    act_q = np.empty(W_STEPS, np.float32); states = np.empty((W_TASK, len(pick)), np.float32)
    for t in range(W_STEPS):
        sim.ext = (amp * uw[t]) * win; sim.step()
        a = sim.state.last_activity.reshape(-1); act_q[t] = a[quiet].mean()
        if t >= W_STEPS - W_TASK: states[t - (W_STEPS - W_TASK)] = a[pick]
    ts = task_scores(states, uw[-W_TASK:], 500, max_delay=50, nl_delay=10)
    e_w = eeg(act_q[-EEG_N:])
    lam_c = lyap_driven(cfg, sim, win, amp * rng.uniform(-1, 1, TWIN))
    up = pink(P_STEPS, np.random.default_rng(seed + 2000), uw.std())
    act_p = np.empty(P_STEPS, np.float32)
    for t in range(P_STEPS):
        sim.ext = (amp * up[t]) * win; sim.step(); act_p[t] = sim.state.last_activity.reshape(-1)[quiet].mean()
    sim.ext = None
    e_p = eeg(act_p[-EEG_N:])
    np.save(os.path.join(out, "tracce", f"{k}_s{seed}_riposo.npy"), act)
    np.save(os.path.join(out, "tracce", f"{k}_s{seed}_bianco.npy"), act_q[-EEG_N:])
    np.save(os.path.join(out, "tracce", f"{k}_s{seed}_rosa.npy"), act_p[-EEG_N:])
    return dict(key=k, seed=seed, gain=ind["gain"], inh=ind["inh"], alpha_max=ind["alpha"], alpha_min=ind["alpha_min"],
                riposo=dict(e_r, congelata=frozen, lyap=lam_r, deriva=round(drift, 3), act=float(x.mean())),
                mc=round(ts["mc"], 3), qc=round(ts["qc"], 3), xc=round(ts["xc"], 3), narma=round(ts["narma_nrmse"], 4),
                r2=[round(v, 4) for v in ts["r2"]], lyap_carico=lam_c, bianco=e_w, rosa=e_p,
                cv=float(act_q[-EEG_N:].std() / max(act_q[-EEG_N:].mean(), 1e-12)), secs=round(time.time() - t0, 1))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, c_in=C_IN,
                riposo_cicli=STEPS, bianco_cicli=W_STEPS, rosa_cicli=P_STEPS, fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "alfa.jsonl")
    done = {(r["key"], r["seed"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    b = mappa.base()
    jobs = [(dict(b, gain=float(g), inh=float(h), alpha=float(amax), alpha_min=float(amin)), s, OUT)
            for amax, mins in SERIES for amin in mins for g in GAINS for h in INHS for s in SEEDS]
    random.Random(7).shuffle(jobs)
    jobs = [j for j in jobs if (key(j[0]) + f"_m{j[0]['alpha_min']:g}", j[1]) not in done]
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] g={r['gain']:<4} inh={r['inh']:<4} "
                  f"α {r['alpha_min']:g}–{r['alpha_max']:g} s{r['seed']}: MC={r['mc']:5.2f} NARMA={r['narma']:.2f} "
                  f"λc={r['lyap_carico']:+.3f} | EEG carico={r['bianco']['eeg']:.2f} (β {r['bianco']['beta'] or 0:+.2f}) "
                  f"riposo={r['riposo']['eeg']:.2f} (β {r['riposo'].get('beta') or 0:+.2f}) λ={r['riposo']['lyap']:+.3f} "
                  f"[{r['secs']:.0f}s]", flush=True)
    print("FINE", flush=True)
