"""Esperimento 16, "talamo": una corrente comune lenta sopra la dinamica asincrona.

Uso: python talamo.py CARTELLA_OUT [processi]   (riprende da sola)

L'esperimento 15 ha trovato che l'α eterogeneo dà un fondo quasi 1/f e reti al bordo del
caos, ma con fluttuazioni della media minuscole (nessuna sincronia). In un cervello vero
la corteccia riceve dal talamo un ingresso condiviso da grandi popolazioni. Qui, oltre
all'ingresso del compito (u bianco, 20% dei neuroni, ampiezza 0,3 · guadagno), ogni
neurone riceve una corrente comune k · guadagno · s(t), con s un rumore di
Ornstein-Uhlenbeck (deviazione standard 1, memoria τ cicli): spettro piatto sotto
1/(2πτ) e 1/f² sopra. Attenzione: con τ = 20 e 100 l'ingresso da solo prende già ~0,85
di EEG (la parte 1/f² cade nella banda misurata), quindi lì conta quanto l'uscita
differisce dall'ingresso. Con τ = 1 (quasi bianco) un fondo 1/f nell'uscita viene
invece dalla rete: è il controllo.

Reti (16³, rete A): le migliori dell'esperimento 15 e i loro controlli omogenei:
g 8 inh 0,65 α 0,1–1 | g 8 inh 0,65 α 1 | g 6 inh 0,65 α 0,03–1 | g 6 inh 0,65 α 1 |
g 4 inh 0,65 α 1 (la migliore della prova 14) | g 4 inh 0,5 α 0,03–0,5.
k: 0, 0,02, 0,05, 0,1, 0,2, 0,5; τ: 1, 20, 100; semi 0, 1 → 6 × 16 × 2 = 192 run (k = 0
una volta sola). Misure come nella prova 14, solo con l'ingresso bianco: compiti, EEG v4 ed EEG
"forma" dei neuroni senza ingresso del compito, CV, λ sotto carico.
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-alfa-eterogeneo"))
import alfa
from alfa import mappa, eeg, lyap_driven, C_IN, FRAC, W_STEPS, W_TASK, EEG_N, TWIN, key, versione, hardware, \
    Simulation, task_scores, input_weights

NETS = [(8, 0.65, 0.1, 1.0), (8, 0.65, 1.0, 1.0), (6, 0.65, 0.03, 1.0), (6, 0.65, 1.0, 1.0),
        (4, 0.65, 1.0, 1.0), (4, 0.5, 0.03, 0.5)]
KS = (0.02, 0.05, 0.1, 0.2, 0.5)
TAUS = (1, 20, 100)
SEEDS = (0, 1)


def ou(n, tau, rng):
    a = np.exp(-1.0 / tau); x = np.empty(n); x[0] = rng.standard_normal()
    e = rng.standard_normal(n) * np.sqrt(1 - a * a)
    for t in range(1, n): x[t] = a * x[t - 1] + e[t]
    return x


def forma(x):
    x = np.asarray(x, float)
    if x.std() < 1e-6: return dict(eeg=None)
    return eeg(x - x.mean() + x.std() / 0.05)


def evaluate(job):
    ind, k, tau, seed, out = job
    t0 = time.time(); kk = key(ind) + f"_m{ind['alpha_min']:g}_k{k:g}_t{tau}"
    cfg = alfa.config(ind, seed)
    sim = Simulation(cfg)
    win = input_weights(sim.topo.shape, FRAC, 0); quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet.size)[:1000]
    amp = C_IN * ind["gain"]; rng = np.random.default_rng(seed + 1000)
    uw = rng.uniform(-1, 1, W_STEPS)
    s = ou(W_STEPS + TWIN, tau, np.random.default_rng(seed + 3000)) * (k * ind["gain"])
    act_q = np.empty(W_STEPS, np.float32); states = np.empty((W_TASK, len(pick)), np.float32)
    for t in range(W_STEPS):
        sim.ext = (amp * uw[t]) * win + np.float32(s[t])
        sim.step()
        a = sim.state.last_activity.reshape(-1); act_q[t] = a[quiet].mean()
        if t >= W_STEPS - W_TASK: states[t - (W_STEPS - W_TASK)] = a[pick]
    ts = task_scores(states, uw[-W_TASK:], 500, max_delay=50, nl_delay=10)
    x = act_q[-EEG_N:]
    # λ sotto carico: lyap_driven usa us · win; qui serve anche il talamo, quindi gemelli a mano
    lam = lyap_th(cfg, sim, win, amp * rng.uniform(-1, 1, TWIN), s[W_STEPS:])
    np.save(os.path.join(out, "tracce", f"{kk}_s{seed}.npy"), x)
    return dict(key=kk, seed=seed, gain=ind["gain"], inh=ind["inh"], alpha_min=ind["alpha_min"], alpha_max=ind["alpha"],
                k=k, tau=tau, mc=round(ts["mc"], 3), qc=round(ts["qc"], 3), xc=round(ts["xc"], 3),
                narma=round(ts["narma_nrmse"], 4), r2=[round(v, 4) for v in ts["r2"]], lyap_carico=lam,
                bianco=eeg(x), forma=forma(x), cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()),
                secs=round(time.time() - t0, 1))


def lyap_th(cfg, a, win, us, th):
    from ga6 import EPS
    b = Simulation(cfg, a.state.copy())
    pert = np.random.default_rng(1).standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (EPS / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w", "conc", "v"); ls = 0.0
    for t in range(len(us)):
        a.ext = b.ext = us[t] * win + np.float32(th[t])
        a.step(); b.step()
        diffs = [getattr(b.state, q).astype(np.float64) - getattr(a.state, q) for q in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        if d == 0.0: return float("-inf")
        ls += np.log(d / EPS)
        for q, x in zip(keys, diffs):
            setattr(b.state, q, (getattr(a.state, q) + x * (EPS / d)).astype(np.float32))
        b.state.active_count = a.state.active_count.copy(); b.state.quiet_count = a.state.quiet_count.copy()
        b.state.alive = a.state.alive.copy()
    a.ext = None
    return float(ls / len(us))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    ref = {tau: forma(ou(EEG_N, tau, np.random.default_rng(3000)) + 10) for tau in TAUS}
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, c_in=C_IN,
                bianco_cicli=W_STEPS, fitness_fn="eegscore4.py (solo misura)",
                forma_ingresso_talamo={str(t): ref[t] for t in TAUS})
    path = os.path.join(OUT, "talamo.jsonl")
    done = {(r["key"], r["seed"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    b = mappa.base()
    jobs = []
    for g, h, amin, amax in NETS:
        ind = dict(b, gain=float(g), inh=float(h), alpha=float(amax), alpha_min=float(amin))
        for s in SEEDS:
            jobs.append((ind, 0.0, TAUS[0], s, OUT))
            jobs += [(ind, k, tau, s, OUT) for k in KS for tau in TAUS]
    random.Random(7).shuffle(jobs)
    kf = lambda j: key(j[0]) + f"_m{j[0]['alpha_min']:g}_k{j[1]:g}_t{j[2]}"
    jobs = [j for j in jobs if (kf(j), j[3]) not in done]
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str) + "\n"); f.flush()
            fo = r["forma"]["eeg"]
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] g={r['gain']:<4} inh={r['inh']:<4} "
                  f"α {r['alpha_min']:g}–{r['alpha_max']:g} k={r['k']:<4} τ={r['tau']:<3} s{r['seed']}: MC={r['mc']:5.2f} "
                  f"λc={r['lyap_carico']:+.3f} CV={r['cv']:.4f} EEG={r['bianco']['eeg']:.2f} forma={fo if fo is None else round(fo, 2)} "
                  f"(β {r['bianco']['beta'] or 0:+.2f}) [{r['secs']:.0f}s]", flush=True)
    print("FINE", flush=True)
