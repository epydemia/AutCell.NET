"""Esperimento 17, "talamo 2": robustezza, talamo non uniforme, anello talamo–corteccia.

Uso: python talamo2.py CARTELLA_OUT [processi]   (riprende da sola)

Tutto con il talamo esterno dell'esperimento 16, senza modifiche al modello. Ogni run ha
l'ingresso del compito (u bianco, 20% dei neuroni, ampiezza 0,3 · guadagno) più una
corrente talamica k · guadagno · s_c(t) sui neuroni della maschera M_c di ogni canale c.
Tre parti:

a) robustezza: le combinazioni migliori della prova 16 su 8 semi
   (k 0 / 0,02 / 0,05 con τ 20; per le reti con α eterogeneo anche k 0,05 con τ 1).
b) talamo non uniforme (τ 20, k 0,05 e 0,1, 4 semi): un canale su una frazione casuale del
   25% o del 50% dei neuroni; oppure 2 o 4 canali indipendenti su fette della rete lungo x.
c) anello chiuso (τ 20, k 0,05, 4 semi): il talamo ascolta la corteccia,
      s(t) = a·s(t−1) + √(1−a²)·(σ·ξ(t) + fb·z(t−1)),   a = e^(−1/τ),
   con z l'attività media di tutta la rete standardizzata con media e varianza mobili
   (orizzonte 1.000 cicli; fb spento nei primi 500). fb > 0: anello eccitatorio;
   fb < 0: inibitorio (come il nucleo reticolare). σ 1 o 0,3: quanto rumore proprio ha.

Reti (16³): g 4 inh 0,65 α 1 (la migliore per i compiti), g 8 inh 0,65 α 0,1–1 e
g 6 inh 0,65 α 0,03–1 (le eterogenee migliori della prova 15).
Si salvano l'attività media dei neuroni senza ingresso del compito (ultimi 5.000 cicli),
il talamo s_c(t) di tutto il run e, per (c), anche il rumore ξ, così "copia del talamo"
e "copia del rumore" si calcolano dopo. λ sotto carico: gemelli con lo stesso talamo
(per l'anello chiuso il talamo registrato sul gemello di riferimento, cioè λ condizionato).
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-alfa-eterogeneo"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-talamo"))
import alfa
from alfa import mappa, eeg, C_IN, FRAC, W_STEPS, W_TASK, EEG_N, TWIN, key, versione, hardware, \
    Simulation, task_scores, input_weights
from talamo import forma

NETS = [(4, 0.65, 1.0, 1.0), (8, 0.65, 0.1, 1.0), (6, 0.65, 0.03, 1.0)]
SEEDS_A = tuple(range(8))
SEEDS_BC = (0, 1, 2, 3)
EMA = 1000
FB_ON = 500


def masks(mode, shape, seed):
    n = int(np.prod(shape))
    if mode == "tutti": return [np.ones(shape, np.float32)]
    if mode.startswith("frac"):
        f = int(mode[4:]) / 100; m = np.zeros(n, np.float32)
        m[np.random.default_rng(seed + 5000).permutation(n)[:int(f * n)]] = 1
        return [m.reshape(shape)]
    if mode.startswith("zone"):
        c = int(mode[4:]); x = np.arange(shape[0]) * c // shape[0]
        return [np.broadcast_to((x == i)[:, None, None], shape).astype(np.float32) for i in range(c)]
    raise ValueError(mode)


def jkey(j):
    ind = j["ind"]
    return (key(ind) + f"_m{ind['alpha_min']:g}_k{j['k']:g}_t{j['tau']}_{j['mode']}"
            + (f"_fb{j['fb']:g}_sg{j['sigma']:g}" if j["fb"] else ""))


def evaluate(j):
    ind, k, tau, seed, out = j["ind"], j["k"], j["tau"], j["seed"], j["out"]
    fb, sigma = j["fb"], j["sigma"]
    t0 = time.time(); kk = jkey(j)
    cfg = alfa.config(ind, seed)
    sim = Simulation(cfg)
    shape = sim.topo.shape
    win = input_weights(shape, FRAC, 0); quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet.size)[:1000]
    amp = C_IN * ind["gain"]; rng = np.random.default_rng(seed + 1000)
    uw = rng.uniform(-1, 1, W_STEPS)
    M = masks(j["mode"], shape, seed); C = len(M)
    a = np.exp(-1.0 / tau); b = np.sqrt(1 - a * a)
    N = W_STEPS + TWIN
    xi = np.random.default_rng(seed + 3000).standard_normal((N, C))   # rumore proprio del talamo
    s = np.zeros((N, C)); s[0] = xi[0]
    mu, var = None, None
    act_q = np.empty(W_STEPS, np.float32); states = np.empty((W_TASK, len(pick)), np.float32)
    kg = k * ind["gain"]
    for t in range(W_STEPS):
        if t > 0:
            z = 0.0
            if fb and t > FB_ON and var > 0: z = (m_prev - mu) / np.sqrt(var)
            s[t] = a * s[t - 1] + b * (sigma * xi[t] + fb * z)
        th = sum(np.float32(kg * s[t, c]) * M[c] for c in range(C)) if k else 0.0
        sim.ext = (amp * uw[t]) * win + th
        sim.step()
        act = sim.state.last_activity.reshape(-1); act_q[t] = act[quiet].mean()
        m_prev = float(act.mean())
        if mu is None: mu, var = m_prev, 0.0
        else:
            d = m_prev - mu; mu += d / EMA; var = (1 - 1 / EMA) * (var + d * d / EMA)
        if t >= W_STEPS - W_TASK: states[t - (W_STEPS - W_TASK)] = act[pick]
    ts = task_scores(states, uw[-W_TASK:], 500, max_delay=50, nl_delay=10)
    x = act_q[-EEG_N:]
    loop = dict(a=a, b=b, xi=xi, sigma=sigma, fb=fb, mu=mu, var=var) if fb else None
    lam = lyap_th(cfg, sim, win, amp * rng.uniform(-1, 1, TWIN), s, M, kg, loop)
    base = os.path.join(out, "tracce", f"{kk}_s{seed}")
    np.save(base + ".npy", x); np.save(base + "_th.npy", s[:W_STEPS].astype(np.float32))
    return dict(key=kk, seed=seed, part=j["part"], gain=ind["gain"], inh=ind["inh"], alpha_min=ind["alpha_min"],
                alpha_max=ind["alpha"], k=k, tau=tau, mode=j["mode"], fb=fb, sigma=sigma,
                mc=round(ts["mc"], 3), qc=round(ts["qc"], 3), xc=round(ts["xc"], 3),
                narma=round(ts["narma_nrmse"], 4), r2=[round(v, 4) for v in ts["r2"]], lyap_carico=lam,
                bianco=eeg(x), forma=forma(x), cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()),
                th_std=float(s[:W_STEPS].std()), secs=round(time.time() - t0, 1))


def lyap_th(cfg, a, win, us, s, M, kg, loop):
    """Benettin a gemelli con lo stesso ingresso; con l'anello chiuso il talamo segue il gemello a."""
    from ga6 import EPS
    b = Simulation(cfg, a.state.copy())
    pert = np.random.default_rng(1).standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (EPS / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w", "conc", "v"); ls = 0.0
    if loop: mu, var = loop["mu"], loop["var"]; m_prev = float(a.state.last_activity.mean())
    for i in range(len(us)):
        t = W_STEPS + i
        if loop:
            z = (m_prev - mu) / np.sqrt(var) if var > 0 else 0.0
            s[t] = loop["a"] * s[t - 1] + loop["b"] * (loop["sigma"] * loop["xi"][t] + loop["fb"] * z)
        th = sum(np.float32(kg * s[t, c]) * M[c] for c in range(len(M))) if kg else 0.0
        a.ext = b.ext = us[i] * win + th
        a.step(); b.step()
        if loop:
            m_prev = float(a.state.last_activity.mean()); d = m_prev - mu
            mu += d / EMA; var = (1 - 1 / EMA) * (var + d * d / EMA)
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


def jobs_all(out):
    bs = mappa.base(); J = []
    def add(part, ind, k, tau, mode, seeds, fb=0.0, sigma=1.0):
        J.extend(dict(part=part, ind=ind, k=k, tau=tau, mode=mode, fb=fb, sigma=sigma, seed=s, out=out) for s in seeds)
    for g, h, amin, amax in NETS:
        ind = dict(bs, gain=float(g), inh=float(h), alpha=float(amax), alpha_min=float(amin))
        add("a", ind, 0.0, 20, "tutti", SEEDS_A)
        for k in (0.02, 0.05): add("a", ind, k, 20, "tutti", SEEDS_A)
        if amin < amax: add("a", ind, 0.05, 1, "tutti", SEEDS_A)
        for k in (0.05, 0.1):
            for mode in ("frac25", "frac50", "zone2", "zone4"): add("b", ind, k, 20, mode, SEEDS_BC)
        for fb in (-2.0, -1.0, 1.0, 2.0):
            for sigma in (1.0, 0.3): add("c", ind, 0.05, 20, "tutti", SEEDS_BC, fb, sigma)
    return J


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, c_in=C_IN,
                bianco_cicli=W_STEPS, fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "talamo2.jsonl")
    done = {(r["key"], r["seed"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = jobs_all(OUT)
    random.Random(7).shuffle(jobs)
    jobs = [j for j in jobs if (jkey(j), j["seed"]) not in done]
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['part']} g={r['gain']:<4} "
                  f"α {r['alpha_min']:g}–{r['alpha_max']:g} k={r['k']:<4} τ={r['tau']:<3} {r['mode']} fb={r['fb']:g} σ={r['sigma']:g} "
                  f"s{r['seed']}: MC={r['mc']:5.2f} λc={r['lyap_carico']:+.3f} CV={r['cv']:.4f} EEG={r['bianco']['eeg']:.2f} "
                  f"(β {r['bianco']['beta'] or 0:+.2f}) [{r['secs']:.0f}s]", flush=True)
    print("FINE", flush=True)
