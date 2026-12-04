"""Mappa sistematica "EEG + memoria": guadagno × α × inibizione, senza fitness da ottimizzare.

Uso: python mappa.py CARTELLA_OUT [processi]   (riprende da sola: salta i punti già in mappa.jsonl)

Domanda: le reti con uno spettro da EEG e quelle con molta memoria sono davvero zone
separate dello spazio dei parametri? Dove passa il confine, e quanto EEG si può avere a
parità di memoria (la "frontiera")?

Rete A della baseline (pendenza 3,27, refrattario 2,61, pesi 0,5 ± 0,5, oblio 0,42,
Hebb 0,01, soglia moltiplicativa, modalità ampiezza), 16³, con griglia su:
- guadagno: 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 22, 27, 33
- α (membrana): 1, 0,7, 0,5, 0,35, 0,25, 0,15, 0,1
- inibizione: 0,35, 0,5, 0,65, 0,8
2 semi per punto (init.seed 0 e 1), 728 run in ordine casuale (così un run interrotto
copre comunque tutta la mappa in modo uniforme).

Per ogni run la stessa misura del giro 6 (ga6.py), ma **senza fermarsi se la rete si
congela**: 8.000 cicli spontanei (3.000 scartati) → EEG v4, λ, deriva; poi 5.000 cicli
con l'ingresso (c = 0,3) → MC, capacità quadratica e incrociata, NARMA-10. Così si
misura la memoria anche delle reti ferme senza ingresso.
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ga6
from ga6 import REPO, key, fix, versione, hardware, gate_wide, lyapunov, _overrides5, _load_config, \
    Simulation, score, drive, task_scores

GAINS = (2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 22, 27, 33)
ALPHAS = (1.0, 0.7, 0.5, 0.35, 0.25, 0.15, 0.1)
INHS = (0.35, 0.5, 0.65, 0.8)
SEEDS = (0, 1)
STEPS, SKIP, MC_STEPS, MC_WASH, C_IN = ga6.STEPS, ga6.SKIP, ga6.MC_STEPS, ga6.MC_WASH, ga6.C_IN


def base():
    A = json.load(open(os.path.join(HERE, "../2026-12-03-evolutivo-eeg-giro3/migliori.json")))[0]["ind"]
    return fix(dict(A, alpha=1.0))


def evaluate(job):
    ind, seed, out = job
    t0 = time.time(); k = key(ind)
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), _overrides5(ind, seed))
    sim = Simulation(cfg)
    n = sim.state.alive.size; act = np.empty(STEPS, np.float32)
    for i in range(STEPS):
        sim.step(); act[i] = float(sim.state.buf[(sim.state.t - 1) % sim.state.buf.shape[0]].sum()) / n
    np.save(os.path.join(out, "tracce", f"{k}_s{seed}.npy"), act)
    x = act[SKIP:].astype(float)
    w = act[-500:]
    frozen = bool(w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-4 or sim.state.alive.mean() < 0.01)
    eeg, ft = (0.0, {"motivo": "congelata"}) if frozen else score(x)
    lam = lyapunov(cfg, sim)
    th = len(x) // 3
    tt = np.arange(len(x)); det = x - np.polyval(np.polyfit(tt, x, 1), tt)
    drift = float(abs(x[-th:].mean() - x[:th].mean()) / max(det.std(), 1e-12))
    u = np.random.default_rng(seed + 1000).uniform(-1, 1, MC_STEPS)
    states, sim = drive(cfg, u, amplitude=C_IN * ind["gain"], sim=sim)
    ts = task_scores(states, u, MC_WASH, max_delay=50, nl_delay=10)
    r = dict(key=k, seed=seed, gain=ind["gain"], alpha=ind["alpha"], inh=ind["inh"], congelata=frozen,
             eeg=round(eeg, 4), lyap=lam, gate=round(gate_wide(lam), 3), mc=round(ts["mc"], 3),
             qc=round(ts["qc"], 3), xc=round(ts["xc"], 3), narma=round(ts["narma_nrmse"], 4),
             r2=[round(v, 4) for v in ts["r2"]], act=float(x.mean()), act_in=float(states[MC_WASH:].mean()),
             deriva=round(drift, 3), morti=float(1 - sim.state.alive.mean()), secs=round(time.time() - t0, 1))
    for a in ("beta", "beta_low", "peak", "fpeak", "entropy", "burst", "hf", "cv", "fondo_basso", "penalita", "motivo"):
        if a in ft: r[a] = ft[a]
    return r


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, cicli=STEPS,
                scarto=SKIP, mc_cicli=MC_STEPS, c_in=C_IN, fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "mappa.jsonl")
    done = set()
    if os.path.exists(path):
        done = {(r["key"], r["seed"]) for r in map(json.loads, open(path))}
    b = base()
    jobs = [(dict(b, gain=float(g), alpha=float(a), inh=float(h)), s, OUT)
            for g in GAINS for a in ALPHAS for h in INHS for s in SEEDS]
    random.Random(7).shuffle(jobs)
    jobs = [j for j in jobs if (key(j[0]), j[1]) not in done]
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] g={r['gain']:<4} α={r['alpha']:<4} "
                  f"inh={r['inh']:<4} s{r['seed']}: EEG={r['eeg']:.2f} λ={r['lyap']:+.3f} MC={r['mc']:5.2f} "
                  f"QC={r['qc']:5.2f} NARMA={r['narma']:.2f}{' (congelata)' if r['congelata'] else ''}", flush=True)
    print("FINE", flush=True)
