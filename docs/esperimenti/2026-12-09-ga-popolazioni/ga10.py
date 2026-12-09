"""Esperimento 37, "GA sulle due popolazioni" (bRain, fase B, giro 10).

Uso: python ga10.py CARTELLA_OUT [processi] [generazioni]   (riprende da sola)
     GA10_BACKEND=jax|mlx|numba (default numba), GA10_LATO=16|32 (default 16);
     GA9_T=N: prova rapida (compiti accorciati a N cicli).
Su Kaggle (GPU Nvidia): kaggle_ga10.ipynb (GA10_BACKEND=jax, un processo per GPU).
Sul Mac: GA10_BACKEND=mlx caffeinate -is .venv/bin/python ga10.py ga10v2 3 8

Ritmo: la fitness usa ``score_rhythm_v2`` (esperimento 36, il ritmo v1 è un orologio);
ogni run di ritmo60 salva anche la v1 (``rhythm_R_off``). Un primo giro sul Pi con la v1
(cartella ga10, 2 generazioni) è stato fermato e non è riusato.

Perché: la baseline 5 (prove 31–35) mette nello stesso cubo due lastre, una con i geni della
rete "breve" del GA della prova 29 e una con quelli della "lunga". Le prove 34–35 mostrano che
il confine e la forma dei moduli contano poco: contano le due popolazioni, lette insieme. Ma i
due insiemi di geni sono stati evoluti ciascuno per lavorare da solo. Qui il GA li evolve
insieme, con la quota di neuroni veloci, per la rete a due lastre.

Geni (16 + 2 + 1 + 1):
- per ciascuna popolazione (prefisso f_ veloce, s_ lenta): guadagno [2, 24], inibizione
  [0,4, 0,85], α_max [0,1, 1] (log), rapporto α_min/α_max [0,01, 1] (log; sopra 0,9 α
  uguale per tutti), η della soglia [0,3, 1] (log), connessioni lontane entranti M [0, 8];
- delay_jitter J [0, 6], comune (è un parametro della griglia);
- quota di neuroni veloci [0,25, 0,75], arrotondata a piani interi del cubo 16³.
M della lenta è quello della griglia; la veloce ne tiene le prime M_f (M_f ≤ M_s), come nelle
prove 31–35. La costruzione è quella di ``popolazioni.Mista`` con SPEC = ("moduli", quota).

Rete 16³, batteria delle prove 29–35 ((S v2 + L)/2 per seme), fitness = media − deviazione
standard sui semi 0 e 1. Popolazione 14, 4 élite, torneo 3, incrocio e mutazione come la
prova 29. Generazione 0: la baseline 5 (quota 0,5, 0,25 e 0,75), due varianti vicine e 9 reti
casuali. I run sono in cache per (rete, seme, compito).
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-08-due-popolazioni"))
import popolazioni as P           # applica Mista a ga9 e lunghi
from popolazioni import ga9, TASKS, LEN, lunghi, ga5, eeg, versione, hardware, autcell
import ga7
from ga7 import gkey, rnd, crossover, mutate

BASE = {"gain": ("f", 2.0, 24.0), "inh": ("f", 0.4, 0.85), "alpha": ("log", 0.1, 1.0), "ratio": ("log", 0.01, 1.0),
        "eta": ("log", 0.3, 1.0), "long": ("f", 0.0, 8.0)}
ga7.GENES.clear()
ga7.GENES.update({f"{p}_{k}": v for p in ("f", "s") for k, v in BASE.items()})
ga7.GENES.update({"jitter": ("f", 0.0, 6.0), "quota": ("f", 0.25, 0.75)})
GENES = ga7.GENES
SEEDS = (0, 1)
POP, ELITE, TOUR = 14, 4, 3
LATO = int(os.environ.get("GA10_LATO", 16))
BACKEND = os.environ.get("GA10_BACKEND", "numba")


def fix(g):
    """Interi e quota arrotondati, M veloce ≤ M lenta: la chiave della cache è quella della rete vera."""
    g = {k: float(min(max(v, GENES[k][1]), GENES[k][2])) for k, v in g.items()}
    for k in ("f_long", "s_long", "jitter"):
        g[k] = float(int(round(g[k])))
    g["f_long"] = min(g["f_long"], g["s_long"])
    g["quota"] = round(g["quota"] * LATO) / LATO
    return g


def split(g):
    """Geni della veloce e della lenta nel formato delle prove 29–35."""
    f = {k: g[f"f_{k}"] for k in BASE}; s = {k: g[f"s_{k}"] for k in BASE}
    return dict(f, jitter=g["jitter"]), dict(s, jitter=g["jitter"])


def join(fast, slow, quota):
    return fix({**{f"f_{k}": fast[k] for k in BASE}, **{f"s_{k}": slow[k] for k in BASE},
                "jitter": slow["jitter"], "quota": quota})


import autcell.analysis.long_tasks as LT
rv = ga9.rv
_v1, _cfg = LT.score_rhythm, rv.config


def _both(S, phase, part, t0, **kw):
    """Ritmo v1 (come le prove 29–35) più la v2 sugli stessi stati."""
    return dict(_v1(S, phase, part, t0, **kw), **LT.score_rhythm_v2(S, phase, part, t0))


def _config(ind, seed):
    c = _cfg(ind, seed); c.run.backend = BACKEND if BACKEND in ("numba", "mlx") else "numpy"; return c.validate()


LT.score_rhythm = _both
rv.config = lunghi.alfa.config = _config


def seed_score(rr):
    """(S v2 + L)/2 come ga9.seed_score, ma con il ritmo v2 in L."""
    _, S, _, p = ga9.seed_score(rr)
    p = dict(p, ritmo_v1=p["ritmo"], ritmo=min(max(rr["ritmo60"]["rhythm_R_off_v2"], 0.0), 1.0))
    L = (p["acc400"] + p["wm"] + p["ritmo"]) / 3
    return (S + L) / 2, S, L, p


REF = [join(P.FAST, P.SLOW, q) for q in (0.5, 0.25, 0.75)] + [
    join(dict(P.FAST, long=P.SLOW["long"]), P.SLOW, 0.5),          # veloce con tutte le lontane
    join(P.FAST, dict(P.SLOW, eta=P.FAST["eta"]), 0.375)]          # stessa η, quota 3/8

# --- backend JAX (GPU Nvidia, Kaggle): stessi compiti con BatchSimulation B 1 e chunk 64 ---------------
# Con Simulation un ciclo alla volta JAX pagherebbe ~2,7 ms di lancio per ciclo; a blocchi di 64 una
# rete 32³ costa ~0,15 ms/ciclo su una T4. La rete è costruita come sempre (Mista, rv.config) e poi
# copiata nel batch (from_simulations); l'ampiezza per neurone di Mista va nelle maschere.

def _gpu_init(q):
    """Un processo per GPU: ogni worker prende un indice dalla coda prima di importare JAX."""
    os.environ["CUDA_VISIBLE_DEVICES"] = q.get()
    os.environ.setdefault("XLA_PYTHON_CLIENT_MEM_FRACTION", "0.85")


def _jax_net(ind, seed):
    from autcell.jax_batch import BatchSimulation
    sim = ga9.Simulation(_cfg(ind, seed))                # Mista, backend della configurazione (numpy)
    amp = sim._amp.reshape(-1) if getattr(sim, "_amp", None) is not None else 1.0
    return sim, BatchSimulation.from_simulations([sim]), amp


def jax_base(ind, seed, out, gk):
    """Come ga9.run_base, con il ciclo sulla GPU."""
    sim, bs, amp = _jax_net(ind, seed); shape = sim.topo.shape; n_all = int(np.prod(shape))
    win = ga9.input_weights(shape, ga9.FRAC, 0); quiet = np.flatnonzero(win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(n_all)[:ga9.N_READ]
    u, shift = ga9.safe_input(seed, LEN["base"])
    res = bs.run(LEN["base"], u[:, None].astype(np.float32), [win.reshape(-1) * amp], [ga9.C_IN * ind["gain"]],
                 pick=pick, quiet=quiet, chunk=64)
    X = np.ascontiguousarray(res["states"][0, ga9.WARM:]); mq = res["mean_q"][0, ga9.WARM:]; T = len(X)
    frozen = float((X.std(axis=0) < 1e-6).mean()); alive = float(bs.state(0).alive.mean())
    c = ga9.capacity_scores(X, u[ga9.WARM:], 0, max_delay=min(300, T // 10), nl_delay=20)
    del X
    x = mq[-ga9.EEG_N:]
    np.save(os.path.join(out, "tracce", f"{gk}_s{seed}_base.npy"), x)
    e = eeg(x.astype(float))
    return dict({k: v for k, v in c.items() if k != "r2"}, r2=[round(v, 4) for v in c["r2"]], S2=ga9.short_score_v2(c),
                u_shift=shift, frozen=frozen, alive=alive, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)),
                act=float(x.mean()))


def jax_task(task, ind, seed):
    """Come lunghi.run_task (senza riscaldamento), con il ciclo sulla GPU."""
    LTk = lunghi.LT
    sim, bs, amp = _jax_net(ind, seed); shape = sim.topo.shape; g = ind["gain"]
    T = lunghi.length(task); rng = np.random.default_rng(seed + 1000 + lunghi.TASKS.index(task))
    white = lambda: rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    if task == "accumulo":
        fr, sg, amps = (0.1, 0.1), (False, False), (lunghi.EV * g, lunghi.EV * g)
        U = LTk.clicks(T, rng)
    elif task == "memoria":
        fr, sg, amps = (0.2, .05, .05, .05, .05), (True,) + (False,) * 4, (lunghi.C_IN * g,) + (lunghi.EV * g,) * 4
        Uc, label, since = LTk.cues(T, rng); U = np.concatenate([white(), Uc], axis=1)
    elif task.startswith("ritmo"):
        fr, sg, amps = (0.1,), (False,), (lunghi.EV * g,)
        U, phase, part = LTk.rhythm(T, int(task[5:]), rng)
    else:
        raise ValueError(task)
    masks = LTk.channel_masks(shape, fr, 0, signed=sg)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:lunghi.N_READ]
    res = bs.run(T, np.asarray(U, np.float32), [m.reshape(-1) * amp for m in masks], list(amps), pick=pick, quiet=quiet, chunk=64)
    states, mq = res["states"][0], res["mean_q"][0]

    def score(S):
        if task == "accumulo": return LTk.score_accumulation(S, U, lunghi.T0)
        if task == "memoria": return LTk.score_working_memory(S, label, since, lunghi.T0)
        return LTk.score_rhythm(S, phase, part, lunghi.T0)
    sc = score(states)
    sc["controllo"] = score(np.roll(states, T // 2, axis=0))
    x = mq[-lunghi.EEG_N:].astype(float)
    return sc, x, dict(alive=float(bs.state(0).alive.mean()), frozen=float((states[lunghi.T0:].std(axis=0) < 1e-6).mean()))


def run_job(j):
    t0 = time.time(); g, s, task, out = j["genes"], j["seed"], j["task"], j["out"]
    P.FAST, P.SLOW = split(g); P.SPEC = ("moduli", g["quota"]); ga5.SIDE = LATO
    ind = dict(ga9.to_ind(P.SLOW), lato=LATO)
    r = dict(gk=j["gk"], genes=g, seed=s, task=task)
    if task == "base":
        r.update((jax_base if BACKEND == "jax" else ga9.run_base)(ind, s, out, j["gk"]))
    else:
        sc, x, extra = (jax_task if BACKEND == "jax" else lunghi.run_task)(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{j['gk']}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def cost(j):
    g = j["genes"]
    return LEN[j["task"]] * (26 + g["s_long"]) * (1 + 0.1 * g["jitter"])


def descr(g):
    a = lambda p: (g[f"{p}_alpha"] * (g[f"{p}_ratio"] if g[f"{p}_ratio"] < 0.9 else 1), g[f"{p}_alpha"])
    return " | ".join(f"{n} g {g[p + '_gain']:.2f} inh {g[p + '_inh']:.2f} α {a(p)[0]:.3f}–{a(p)[1]:.3f} η {g[p + '_eta']:.2f} M {g[p + '_long']:.0f}"
                      for n, p in (("veloce", "f"), ("lenta", "s"))) + f" | J {g['jitter']:.0f} quota {g['quota']:.3f}"


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    NGEN = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    if BACKEND == "jax":
        import subprocess
        try:
            gpus = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.split("\n")
        except FileNotFoundError:
            gpus = []
        gpus = [x for x in gpus if x.strip()] or ["cpu"]
        nproc = len(gpus) if len(sys.argv) <= 2 else nproc
        import importlib.metadata as im
        hw = f"{len(gpus)} × {gpus[0]}, JAX {im.version('jax')}, {nproc} processi (uno per GPU), BatchSimulation B 1 chunk 64"
    elif BACKEND == "mlx":
        import platform, mlx.core as mx
        hw = f"Mac ({platform.machine()}), MLX {mx.__version__}, {nproc} processi sulla GPU"
    else:
        hw = hardware(nproc)
    meta = dict(versione=versione(), hardware=hw, backend=BACKEND, lato=LATO, moduli="2 lastre lungo x",
                cicli=LEN, fitness="media − dev. std su 2 semi di (S v2 + L)/2, ritmo v2", eeg_fn="eegscore4.py (solo misura)")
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

    random.seed(3610)
    pop = [x["genes"] for x in gens[-1]["pop"]] if gens else REF + [fix({k: rnd(k) for k in GENES}) for _ in range(POP - len(REF))]
    t_start = time.time()
    if BACKEND == "jax":
        import multiprocessing as mp
        q = mp.Manager().Queue()
        for i in range(nproc): q.put(str(i % max(1, len(gpus))))
        pool_args = dict(initializer=_gpu_init, initargs=(q,))
    else:
        pool_args = {}
    with Pool(nproc, **pool_args) as pool, open(cpath, "a") as fc, open(gpath, "a") as fg:
        for gen in range(len(gens), NGEN):
            random.seed(5361 + gen)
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
            b = rows[0]
            print(f"gen {gen} [{len(jobs)} run, {(time.time() - t0) / 60:.0f} min, tot {(time.time() - t_start) / 60:.0f} min] "
                  f"migliore: fitness {b['fitness']:.3f} (S2 {np.mean(b['S']):.2f}, L {np.mean(b['L']):.2f}, MC300 {np.mean(b['mc300']):.1f}, "
                  f"C2 {np.mean(b['c2']):.0f}) {descr(b['genes'])} | mediana fitness {np.median([x['fitness'] for x in rows]):.3f}",
                  flush=True)
    print("FINE", flush=True)
