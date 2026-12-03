"""Giro evolutivo 6, "EEG + memoria": reti che abbiano sia uno spettro da EEG sia memoria.

Uso: python ga6.py CARTELLA_OUT [generazioni] [popolazione] [processi] [--riprendi]
Default: 40 generazioni da 16, 4 processi (Raspberry Pi 4, una notte).

Per ogni individuo e seme (init.seed 0, 1, 2), una sola simulazione 16³:
1. 8.000 cicli spontanei (senza ingresso), i primi 3.000 scartati: punteggio EEG v4
   (eegscore4.py) sull'attività globale; congelamento su finestre di 500 cicli come nel
   giro 4–5;
2. λ con il gemello (400 cicli, rinormalizza buf, theta, w, conc, v) dallo stato finale;
3. dallo stesso stato, 5.000 cicli con la corrente esterna (u uniforme, 20% dei neuroni,
   ampiezza 0,3 · guadagno; 500 scartati): memory capacity MC (ritardi 1–50), capacità
   quadratica e incrociata (ritardi 0–10), NARMA-10, readout da 1.000 neuroni.

Fitness del seme = EEG × cancello_largo(λ) × min(1, MC / 20).
- Il cancello sul caos è più largo di quello del giro 4 (vale 1 per −0,02 ≤ λ ≤ 0,2):
  la memoria è massima appena dal lato ordinato (λ ≈ −0,01, esperimento 11) e il
  cancello stretto (λ ≥ 0,02) avrebbe escluso a priori proprio quelle reti.
- MC = 20 è circa il massimo trovato nell'esperimento 11 (reti A, guadagno 3–4).
Fitness dell'individuo = media − deviazione standard sui 3 semi (dal giro 5: il minimo
non dà direzione finché vale quasi 0).

Geni e operatori di ga4.py, inibizione allargata fino a 0,85 (il giro 5 era al limite di
0,75); Kandel e retrodiffusione spenti (non supportati dal backend Numba). Generazione 0:
rete A senza membrana con guadagno 3, 4, 6, 8 (le reti con più memoria), la ricetta EEG
del giro 4 e sue varianti, i migliori del giro 4, qualche casuale.
Cache per (individuo, seme) su disco; con --riprendi si ripercorre il GA dallo stesso
seme casuale e si calcolano solo i run mancanti. Ogni riga ha versione e hardware.
"""
import os, sys, json, time, random, hashlib, platform, subprocess
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
G4 = os.path.join(HERE, "../2026-12-03-evolutivo-membrana")
V4 = os.path.join(HERE, "../2026-12-03-fitness-v4")
G5 = os.path.join(HERE, "../2026-12-03-ga-robusta")
sys.path.insert(0, REPO); sys.path.insert(0, V4); sys.path.insert(0, G4); sys.path.insert(0, G5)
_argv = sys.argv; sys.argv = sys.argv[:1] + ["/tmp"]   # ga4 legge sys.argv all'import
import ga4
sys.argv = _argv
from ga4 import crossover, mutate, random_ind, key
from ga5 import overrides as _overrides5, fix, versione
import ga5
from eegscore4 import score, _bump
from autcell.cli import _load_config
from autcell.simulation import Simulation
from autcell.analysis.memory import drive
from autcell.analysis.tasks import task_scores

ga4.GENES["inh"] = ("f", 0.30, 0.85)   # allargato (giro 5 al limite di 0,75)
ga5.SIDE = SIDE = 16
SEMI = (0, 1, 2)
STEPS, SKIP, TWIN, EPS = 8000, 3000, 400, 1e-4
MC_STEPS, MC_WASH, C_IN, MC_REF = 5000, 500, 0.3, 20.0


def hardware(nproc):
    import numba
    return (f"Raspberry Pi 4 ({platform.machine()}, {os.cpu_count()} core), {nproc} processi × 1 thread Numba; "
            f"Python {platform.python_version()}, NumPy {np.__version__}, Numba {numba.__version__}")


def gate_wide(lam):
    """1 per −0,02 ≤ λ ≤ 0,2; sotto cala con larghezza 0,03, sopra con 0,1."""
    if lam != lam: return 0.0
    if lam == float("-inf"): return 0.0
    return _bump(lam, -0.02, 0.2, 0.03 if lam < -0.02 else 0.1)


def lyapunov(cfg, a):
    """Benettin con gemello (come ga5): rinormalizza buf, theta, w, conc, v."""
    b = Simulation(cfg, a.state.copy())
    pert = np.random.default_rng(1).standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (EPS / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w", "conc", "v"); ls = 0.0
    for _ in range(TWIN):
        a.step(); b.step()
        diffs = [getattr(b.state, k).astype(np.float64) - getattr(a.state, k) for k in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        if d == 0.0: return float("-inf")
        ls += np.log(d / EPS)
        for k, x in zip(keys, diffs):
            setattr(b.state, k, (getattr(a.state, k) + x * (EPS / d)).astype(np.float32))
        b.state.active_count = a.state.active_count.copy(); b.state.quiet_count = a.state.quiet_count.copy()
        b.state.alive = a.state.alive.copy()
    return float(ls / TWIN)


def evaluate(job):
    ind, seed, out = job
    t0 = time.time(); k = key(ind)
    base = dict(key=k, seed=seed)
    try:
        cfg = _load_config(os.path.join(REPO, "configs/default.toml"), _overrides5(ind, seed))
        sim = Simulation(cfg)
    except Exception as e:
        return dict(base, fit=0.0, eeg=0.0, mc=0.0, motivo=f"config: {e}", secs=0)
    n = sim.state.alive.size; act = np.empty(STEPS, np.float32)
    for i in range(STEPS):
        sim.step(); act[i] = float(sim.state.buf[(sim.state.t - 1) % sim.state.buf.shape[0]].sum()) / n
        if i >= 1000 and i % 50 == 0:
            w = act[i - 499:i + 1]
            if w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-4 or sim.state.alive.mean() < 0.01:
                np.save(os.path.join(out, "tracce", f"{k}_s{seed}.npy"), act[:i + 1])
                return dict(base, fit=0.0, eeg=0.0, mc=0.0, motivo="congelata", ciclo=i, act=float(w.mean()),
                            secs=round(time.time() - t0, 1))
    np.save(os.path.join(out, "tracce", f"{k}_s{seed}.npy"), act)
    x = act[SKIP:].astype(float)
    eeg, ft = score(x)
    lam = lyapunov(cfg, sim)
    # deriva: differenza tra le medie del primo e dell'ultimo terzo, in deviazioni standard
    # del segnale senza trend (solo registrata: va calibrata prima di entrare nella fitness)
    th = len(x) // 3
    tt = np.arange(len(x)); det = x - np.polyval(np.polyfit(tt, x, 1), tt)
    drift = float(abs(x[-th:].mean() - x[:th].mean()) / max(det.std(), 1e-12))
    u = np.random.default_rng(seed + 1000).uniform(-1, 1, MC_STEPS)
    states, sim = drive(cfg, u, amplitude=C_IN * ind["gain"], sim=sim)
    ts = task_scores(states, u, MC_WASH, max_delay=50, nl_delay=10)
    fit = eeg * gate_wide(lam) * min(1.0, ts["mc"] / MC_REF)
    r = dict(base, fit=round(fit, 4), eeg=round(eeg, 4), lyap=lam, gate=round(gate_wide(lam), 3),
             mc=round(ts["mc"], 3), qc=round(ts["qc"], 3), xc=round(ts["xc"], 3),
             narma=round(ts["narma_nrmse"], 4), r2=[round(v, 4) for v in ts["r2"]],
             act=float(x.mean()), act_in=float(states[MC_WASH:].mean()), deriva=round(drift, 3),
             morti=float(1 - sim.state.alive.mean()), secs=round(time.time() - t0, 1))
    for a in ("beta", "beta_low", "peak", "fpeak", "entropy", "burst", "hf", "cv", "fondo_basso", "penalita", "motivo"):
        if a in ft: r[a] = ft[a]
    return r


def ikey(ind):
    return hashlib.md5((key(ind) + str(SEMI)).encode()).hexdigest()[:10]


def aggregate(ind, per_seed, gen, meta):
    f = np.array([per_seed[s]["fit"] for s in SEMI])
    e = np.array([per_seed[s].get("eeg", 0.0) for s in SEMI])
    m = np.array([per_seed[s].get("mc", 0.0) for s in SEMI])
    return dict(ind=ind, key=key(ind), ikey=ikey(ind), semi=list(SEMI), gen=gen,
                fitness=round(float(f.mean() - f.std()), 4), media=round(float(f.mean()), 4),
                minimo=round(float(f.min()), 4), eeg_media=round(float(e.mean()), 4),
                mc_media=round(float(m.mean()), 3), buoni=int((f >= 0.5).sum()),
                per_seme=[per_seed[s] for s in SEMI], **meta)


def seed_population(n):
    A = json.load(open(os.path.join(HERE, "../2026-12-03-evolutivo-eeg-giro3/migliori.json")))[0]["ind"]  # rete A
    pop = [fix(dict(A, gain=float(g), alpha=1.0)) for g in (3.0, 4.0, 6.0, 8.0)]
    pop += [fix(dict(A, gain=float(g), alpha=a)) for g, a in ((18, 0.35), (12, 0.5), (24, 0.5), (8, 0.5), (6, 0.7))]
    g4 = sorted(map(json.loads, open(os.path.join(G4, "individui.jsonl"))), key=lambda r: -r["fitness"])
    seen = {key(p) for p in pop}
    for r in g4:
        ind = fix(r["ind"])
        if key(ind) not in seen and len(pop) < n - 3:
            seen.add(key(ind)); pop.append(ind)
    while len(pop) < n: pop.append(fix(random_ind()))
    return pop[:n]


def fmt(r):
    i = r["ind"]
    ps = " ".join(f"{p['fit']:.2f}/{p.get('eeg', 0):.2f}/{p.get('mc', 0):.0f}" for p in r["per_seme"])
    lam = " ".join(("%+.2f" % p["lyap"]) if "lyap" in p and p["lyap"] == p["lyap"] else "  — " for p in r["per_seme"])
    return (f"fit={r['fitness']:.3f} media={r['media']:.3f} [fit/eeg/MC: {ps}] λ[{lam}]  "
            f"g={i['gain']:.1f} α={i['alpha']:.2f} inh={i['inh']:.2f} s={i['slope']:.2f} pr={i['refr']:.2f} "
            f"w={i['w_mean']:.2f}±{i['w_spread']:.2f} fg={i['forget']:.2f} η={i['hebb_rate']:.3f}"
            f"{' A' if i['additive'] else ''}{' F' if i['freq_mode'] else ''}")


if __name__ == "__main__":
    RIPRENDI = "--riprendi" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--riprendi"]
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    GENS = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    POP = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    nproc = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    meta = dict(versione=versione(), hardware=hardware(nproc), fitness_fn="eegscore4.py × cancello largo × MC/20",
                backend="numba", lato=SIDE, cicli=STEPS, scarto=SKIP, mc_cicli=MC_STEPS, c_in=C_IN)
    seed_cache, ind_cache = {}, {}
    if RIPRENDI:
        meta = json.load(open(os.path.join(OUT, "meta.json")))
        for f, c, k in (("semi.jsonl", seed_cache, lambda r: (r["key"], r["seed"])), ("individui.jsonl", ind_cache, lambda r: r["ikey"])):
            p = os.path.join(OUT, f)
            if os.path.exists(p):
                for r in map(json.loads, open(p)): c[k(r)] = r
        print(f"RIPRESA: {len(seed_cache)} run e {len(ind_cache)} individui già calcolati", flush=True)
    else:
        json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1, ensure_ascii=False)
    print("META", json.dumps(meta, ensure_ascii=False), flush=True)
    random.seed(2031)
    pop = seed_population(POP)
    t_start = time.time()
    with Pool(nproc) as pool, open(os.path.join(OUT, "individui.jsonl"), "a") as fo, \
            open(os.path.join(OUT, "semi.jsonl"), "a") as fs:
        for gen in range(GENS):
            jobs = [(p, s, OUT) for p in pop for s in SEMI if (key(p), s) not in seed_cache]
            jobs = list({(key(j[0]), j[1]): j for j in jobs}.values())
            t0 = time.time()
            for r in pool.imap_unordered(evaluate, jobs):
                r.update(gen=gen, **meta); seed_cache[(r["key"], r["seed"])] = r
                fs.write(json.dumps(r) + "\n"); fs.flush()
            res = []
            for p in pop:
                if ikey(p) not in ind_cache:
                    a = aggregate(p, {s: seed_cache[(key(p), s)] for s in SEMI}, gen, meta)
                    ind_cache[ikey(p)] = a; fo.write(json.dumps(a) + "\n"); fo.flush()
                res.append(ind_cache[ikey(p)])
            res = sorted({r["ikey"]: r for r in res}.values(), key=lambda r: (-r["fitness"], -r["media"]))
            print(f"GEN {gen}: {len(jobs)} run in {time.time() - t0:.0f} s (totale {(time.time() - t_start) / 60:.1f} min); "
                  f"migliore {res[0]['fitness']:.3f}, media {np.mean([r['fitness'] for r in res]):.3f}", flush=True)
            for r in res[:3]: print("   " + fmt(r), flush=True)
            parents = [r["ind"] for r in res[:5]]
            nxt = [dict(r["ind"]) for r in res[:3]]
            while len(nxt) < POP - 2:
                a, b = random.sample(parents, 2)
                c = fix(mutate(crossover(a, b)))
                if key(c) not in {key(x) for x in nxt}: nxt.append(c)
            nxt += [fix(random_ind()) for _ in range(2)]
            pop = nxt
            best = sorted(ind_cache.values(), key=lambda r: (-r["fitness"], -r["media"]))[:10]
            json.dump(best, open(os.path.join(OUT, "migliori.json"), "w"), indent=1)
    best = sorted(ind_cache.values(), key=lambda r: (-r["fitness"], -r["media"]))[:10]
    json.dump(best, open(os.path.join(OUT, "migliori.json"), "w"), indent=1)
    print("FINE. Migliori:", flush=True)
    for r in best: print("   " + fmt(r), flush=True)
