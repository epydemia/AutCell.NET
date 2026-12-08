"""Esperimento 29, "GA con i ritardi" (giro 9): il GA della prova 21 sulla batteria completa,
con il punteggio breve v2 e i geni dei ritardi.

Uso: python ga9.py CARTELLA_OUT [processi] [generazioni]   (riprende da sola)
     GA9_T=N: prova rapida (compiti accorciati a N cicli).

Perché: le prove 26–28 hanno mostrato che i ritardi eterogenei (``grid.delay_jitter``) e
le connessioni lontane (``grid.long_range``) spostano il bordo fra memoria breve e lunga,
cosa che il GA della prova 21 sui soli 4 geni (guadagno, inibizione, α) non riusciva a
fare. La prova 28 ha mostrato che il vecchio punteggio breve S non vedeva più le
differenze (MC tagliata a 25, misurata fino a 50): qui si usa il punteggio v2
(``autcell.analysis.tasks.short_score_v2``: MC300/60, C2/200, 1 − NARMA).

Rete 16³, nessun talamo. Per ogni rete e seme quattro run:
- "base" v2: ingresso u uniforme sul 20% dei neuroni (come sempre), 1.000 cicli di
  riscaldamento e 30.000 registrati, 1.000 neuroni letti; MC300, C2, NARMA-10; EEG;
- "accumulo" (20.000), "memoria" (40.000), "ritmo60" (13.200): come la prova 21.
Punteggio del seme = (S v2 + L)/2; fitness = media − deviazione standard su 2 semi (0, 1).

Geni: guadagno [2, 24], inibizione [0,4, 0,85], α_max [0,1, 1] (log), rapporto α_min/α_max
[0,01, 1] (log; sopra 0,9 rete omogenea), η della soglia [0,3, 1] (log), **delay_jitter**
[0, 6] e **long_range** [0, 8] (interi; connessioni lontane a distanza 4–7 con ritardo =
distanza). Popolazione 14: generazione 0 con 6 reti di riferimento (α 0,1–1 M0, J2, J4,
M4 J2; prestazioni η 0,5 M0, J2) più 8 casuali; poi 4 élite e figli per torneo (3) con
incrocio e mutazione come la prova 21. I run sono in cache per (rete, seme, compito).
"""
import os, sys, json, time, random, fcntl
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-07-ritardi-var"))
import ritardi_var as rv          # config con long_range/jitter (sostituisce alfa.config), percorsi
import lunghi, ga5, ga7
from ga7 import gkey, rnd, crossover, mutate
from talamo2 import mappa, versione, hardware, eeg, C_IN, FRAC, Simulation, input_weights
from autcell.analysis.tasks import capacity_scores, short_score_v2
import autcell

ga7.GENES.clear()
ga7.GENES.update({"gain": ("f", 2.0, 24.0), "inh": ("f", 0.4, 0.85), "alpha": ("log", 0.1, 1.0), "ratio": ("log", 0.01, 1.0),
                  "eta": ("log", 0.3, 1.0), "jitter": ("f", 0.0, 6.0), "long": ("f", 0.0, 8.0)})
GENES = ga7.GENES
INTS = ("jitter", "long")
SEEDS = (0, 1)
POP, ELITE, TOUR = 14, 4, 3
TASKS = ("base", "accumulo", "memoria", "ritmo60")
LEN = {"base": 31_000, "accumulo": 20_000, "memoria": 40_000, "ritmo60": 13_200}
WARM, N_READ, EEG_N = 1000, 1000, 5000
if os.environ.get("GA9_T"):
    for _k in LEN: LEN[_k] = min(LEN[_k], int(os.environ["GA9_T"]))
    WARM = min(WARM, LEN["base"] // 10)
lunghi.length = lambda task: LEN[task]


def fix(g):
    """Geni interi arrotondati (così la chiave della cache è quella della rete vera)."""
    g = dict(g)
    for k in INTS:
        g[k] = float(int(round(min(max(g[k], GENES[k][1]), GENES[k][2]))))
    return g


A = rv.NETS["α 0,1–1"]; P = rv.NETS["prestazioni η 0,5"]
ga_a = dict(gain=A["gain"], inh=A["inh"], alpha=A["alpha"], ratio=A["ratio"], eta=1.0)
ga_p = dict(gain=P["gain"], inh=P["inh"], alpha=P["alpha"], ratio=1.0, eta=P["th_rate"])
REF = [dict(ga_a, jitter=0.0, long=0.0), dict(ga_a, jitter=2.0, long=0.0), dict(ga_a, jitter=4.0, long=0.0),
       dict(ga_a, jitter=2.0, long=4.0), dict(ga_p, jitter=0.0, long=0.0), dict(ga_p, jitter=2.0, long=0.0)]


def to_ind(g):
    return dict(ga7.to_ind(g, mappa.base()), th_rate=round(g["eta"], 4), long_range=int(g["long"]), long_delays="distance",
                jitter=int(g["jitter"]), lato=16)


def safe_input(seed, n):
    """Ingresso u del compito base: rng(seed + 2800) come la prova 28, ma se su quella serie
    NARMA-10 diverge (succede, es. seme 1 al ciclo ~9.000) si passa alla serie successiva
    (+1.000), in modo deterministico. Restituisce (u, scostamento usato)."""
    from autcell.analysis.tasks import narma10
    for k in range(20):
        u = np.random.default_rng(seed + 2800 + 1000 * k).uniform(-1, 1, n)
        with np.errstate(over="ignore", invalid="ignore"):
            y = narma10((u[WARM:] + 1.0) / 4.0)
        if np.all(np.isfinite(y)) and np.abs(y).max() < 10:
            return u, 1000 * k
    raise ValueError("nessuna serie d'ingresso con NARMA-10 stabile")


def run_base(ind, seed, out, gk):
    """Compito base v2 (come l'esperimento 28, 1.000 neuroni letti)."""
    sim = Simulation(rv.config(ind, seed)); shape = sim.topo.shape; n_all = int(np.prod(shape))
    win = input_weights(shape, FRAC, 0); quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(n_all)[:N_READ]
    amp = C_IN * ind["gain"]; T = LEN["base"] - WARM
    u, shift = safe_input(seed, LEN["base"])
    X = np.empty((T, N_READ), np.float32); mq = np.empty(T, np.float32)
    for t in range(LEN["base"]):
        sim.ext = (amp * u[t]) * win
        sim.step()
        if t >= WARM:
            a = sim.state.last_activity.reshape(-1); X[t - WARM] = a[pick]; mq[t - WARM] = a[quiet].mean()
    frozen = float((X.std(axis=0) < 1e-6).mean()); alive = float(sim.state.alive.mean())
    with open(os.path.join(HERE, ".lettori.lock"), "w") as lk:   # un lettore alla volta (~0,5 GB)
        fcntl.flock(lk, fcntl.LOCK_EX)
        c = capacity_scores(X, u[WARM:], 0, max_delay=min(300, T // 10), nl_delay=20)
    del X
    x = mq[-EEG_N:]
    np.save(os.path.join(out, "tracce", f"{gk}_s{seed}_base.npy"), x)
    e = eeg(x.astype(float))
    return dict({k: v for k, v in c.items() if k != "r2"}, r2=[round(v, 4) for v in c["r2"]], S2=short_score_v2(c), u_shift=shift,
                frozen=frozen, alive=alive, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))


def long_score(rr):
    a2 = rr["accumulo"]["acc_r2"]; a2 = a2.get(400, a2.get("400"))
    acc = min(max(a2, 0.0), 1.0)
    b = rr["memoria"]["wm_acc_bins"]
    wm = min(max(((b["200-400"] + b["400-700"]) / 2 - 0.25) / 0.75, 0.0), 1.0)
    ry = min(max(rr["ritmo60"]["rhythm_R_off"], 0.0), 1.0)
    return (acc + wm + ry) / 3, dict(acc400=acc, wm=wm, ritmo=ry)


def seed_score(rr):
    S = rr["base"]["S2"]; L, parts = long_score(rr)
    return (S + L) / 2, S, L, parts


def run_job(j):
    t0 = time.time(); g, s, task, out = j["genes"], j["seed"], j["task"], j["out"]
    ind = to_ind(g); ga5.SIDE = 16
    r = dict(gk=j["gk"], genes=g, seed=s, task=task)
    if task == "base":
        r.update(run_base(ind, s, out, j["gk"]))
    else:
        sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{j['gk']}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def cost(j):
    g = j["genes"]
    return LEN[j["task"]] * (26 + g["long"]) * (1 + 0.1 * g["jitter"])


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    NGEN = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, talamo="nessuno",
                cicli=LEN, fitness="media − dev. std su 2 semi di (S v2 + L)/2", eeg_fn="eegscore4.py (solo misura)")
    cpath, gpath = os.path.join(OUT, "run.jsonl"), os.path.join(OUT, "generazioni.jsonl")
    cache = {}
    if os.path.exists(cpath):
        for r in map(json.loads, open(cpath)):
            cache[(r["gk"], r["seed"], r["task"])] = r
    gens = [json.loads(l) for l in open(gpath)] if os.path.exists(gpath) else []
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| run in cache {len(cache)}, generazioni fatte {len(gens)}", flush=True)

    def rr(g, s): return {t: cache[(gkey(g), s, t)] for t in TASKS}

    def fitness(g):
        p = [seed_score(rr(g, s))[0] for s in SEEDS]
        return float(np.mean(p) - np.std(p))

    random.seed(2912)
    pop = [x["genes"] for x in gens[-1]["pop"]] if gens else [fix(g) for g in REF] + [fix({k: rnd(k) for k in GENES}) for _ in range(POP - len(REF))]
    t_start = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fc, open(gpath, "a") as fg:
        for gen in range(len(gens), NGEN):
            random.seed(4329 + gen)
            if gen > 0:
                ranked = sorted(pop, key=fitness, reverse=True)
                tour = lambda: max(random.sample(ranked, TOUR), key=fitness)
                pop = ranked[:ELITE] + [fix(mutate(crossover(tour(), tour()))) for _ in range(POP - ELITE)]
            jobs = {(gkey(g), s, t): dict(genes=g, gk=gkey(g), seed=s, task=t, out=OUT)
                    for g in pop for s in SEEDS for t in TASKS if (gkey(g), s, t) not in cache}
            jobs = sorted(jobs.values(), key=lambda j: -cost(j))
            t0 = time.time()
            for r in pool.imap_unordered(run_job, jobs):
                r.update(meta); cache[(r["gk"], r["seed"], r["task"])] = r
                fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            rows = []
            for g in pop:
                sc = [seed_score(rr(g, s)) for s in SEEDS]
                rows.append(dict(genes=g, gk=gkey(g), fitness=fitness(g), punteggio=[round(x[0], 4) for x in sc],
                                 S=[round(x[1], 4) for x in sc], L=[round(x[2], 4) for x in sc], parti=[x[3] for x in sc],
                                 mc300=[rr(g, s)["base"]["mc300"] for s in SEEDS], c2=[rr(g, s)["base"]["c2"] for s in SEEDS],
                                 narma=[rr(g, s)["base"]["narma_nrmse"] for s in SEEDS],
                                 eeg={t: [rr(g, s)[t]["eeg"] for s in SEEDS] for t in TASKS}))
            rows.sort(key=lambda x: -x["fitness"])
            fg.write(json.dumps(dict(gen=gen, pop=rows), default=str, ensure_ascii=False) + "\n"); fg.flush()
            bst = rows[0]; g = bst["genes"]
            amin = g["alpha"] * (g["ratio"] if g["ratio"] < 0.9 else 1)
            eeg_all = [e for x in rows for v in x["eeg"].values() for e in v]
            print(f"gen {gen} [{len(jobs)} run, {(time.time() - t0) / 60:.0f} min, tot {(time.time() - t_start) / 60:.0f} min] "
                  f"migliore: fitness {bst['fitness']:.3f} (S2 {np.mean(bst['S']):.2f}, L {np.mean(bst['L']):.2f}) "
                  f"g {g['gain']:.2f} inh {g['inh']:.2f} α {amin:.3f}–{g['alpha']:.3f} η {g['eta']:.2f} J {g['jitter']:.0f} "
                  f"M {g['long']:.0f} MC300 {np.mean(bst['mc300']):.1f} C2 {np.mean(bst['c2']):.0f} | mediana fitness "
                  f"{np.median([x['fitness'] for x in rows]):.3f}, EEG ≥ 0,7 nel {np.mean([e >= 0.7 for e in eeg_all]) * 100:.0f}% dei run",
                  flush=True)
    print("FINE", flush=True)
