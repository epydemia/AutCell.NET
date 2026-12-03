"""Sweep evolutivo di AutCell: la fitness è la somiglianza dell'attività globale a un EEG.

Uso: python ga.py CARTELLA_OUT [generazioni] [popolazione]
Ogni generazione: 2 élite passano invariate, 8 figli da incrocio + mutazione dei 4 migliori,
2 immigrati casuali. Risultati in OUT/individui.jsonl, attività dei migliori in OUT/act_*.npy.
"""
import os, sys, json, time, random, hashlib
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.expanduser("~/dev/AutCell.NET")
sys.path.insert(0, REPO); sys.path.insert(0, HERE)
from autcell.cli import _load_config
from autcell.simulation import Simulation
from eegscore3 import score, chaos_gate

SIDE, STEPS, SKIP, TWIN, EPS = 16, 5000, 1500, 400, 1e-4

# gene: (tipo, min, max)  — "f" continuo, "log" continuo in scala log, "b" booleano
GENES = {
    "gain": ("f", 1.5, 40.0), "alpha": ("log", 0.05, 1.0), "slope": ("f", 1.5, 8.0), "inh": ("f", 0.30, 0.75),
    "refr": ("f", 1.1, 6.0), "w_mean": ("f", 0.2, 0.9), "w_spread": ("f", 0.1, 0.9),
    "forget": ("f", 0.1, 1.0), "hebb_rate": ("log", 0.001, 0.2),
    "additive": ("b",), "th_step": ("log", 0.02, 2.0),
    "kandel": ("b",), "retro": ("b",), "retro_decay": ("f", 1.1, 5.0), "freq_mode": ("b",),
}


def rnd_gene(k):
    g = GENES[k]
    if g[0] == "b": return random.random() < 0.3
    if g[0] == "log": return float(np.exp(random.uniform(np.log(g[1]), np.log(g[2]))))
    return random.uniform(g[1], g[2])


def random_ind():
    return {k: rnd_gene(k) for k in GENES}


def clip(k, v):
    g = GENES[k]
    return v if g[0] == "b" else float(min(max(v, g[1]), g[2]))


def crossover(a, b):
    c = {}
    for k, g in GENES.items():
        if g[0] == "b" or random.random() < 0.5:
            c[k] = random.choice([a[k], b[k]])           # gene da uno dei due genitori
        else:
            t = random.random(); c[k] = clip(k, t * a[k] + (1 - t) * b[k])  # miscela
    return c


def mutate(c, p=0.3, sigma=0.1):
    for k, g in GENES.items():
        if random.random() >= p: continue
        if g[0] == "b":
            if random.random() < 0.3: c[k] = not c[k]
        elif g[0] == "log":
            c[k] = clip(k, float(np.exp(np.log(c[k]) + random.gauss(0, sigma * np.log(g[2] / g[1])))))
        else:
            c[k] = clip(k, c[k] + random.gauss(0, sigma * (g[2] - g[1])))
    return c


def key(ind):
    s = json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in sorted(ind.items())})
    return hashlib.md5(s.encode()).hexdigest()[:10]


def evaluate(ind):
    t0 = time.time()
    inh = ind["inh"]
    over = [f"grid.shape=[{SIDE},{SIDE},{SIDE}]", "run.electrodes=[]",
            f"neuron.gain={ind['gain']}", f"neuron.slope={ind['slope']}", f"neuron.refractory={ind['refr']}",
            f"init.excitatory_inhibitory=[{1 - inh},{inh}]", f"init.weight_mean={ind['w_mean']}",
            f"init.weight_spread={ind['w_spread']}", f"plasticity.hebb.forget={ind['forget']}",
            f"plasticity.hebb.rate={ind['hebb_rate']}",
            f"plasticity.kandel.enabled={str(ind['kandel']).lower()}",
            f"plasticity.retro.enabled={str(ind['retro']).lower()}", f"plasticity.retro.decay={ind['retro_decay']}",
            f"neuron.mode={'\"frequency\"' if ind['freq_mode'] else '\"amplitude\"'}",
            f"neuron.threshold_rule={'\"additive\"' if ind.get('additive') else '\"multiplicative\"'}",
            f"neuron.threshold_step={ind.get('th_step', 0.1)}",
            f"neuron.membrane_alpha={ind.get('alpha', 1.0)}"]
    try:
        cfg = _load_config(os.path.join(REPO, "configs/default.toml"), over)
        sim = Simulation(cfg)
    except Exception as e:
        return dict(ind=ind, key=key(ind), fitness=0.0, info={"motivo": f"config: {e}"}, secs=0)
    n = sim.state.alive.size; act = []
    for i in range(STEPS):
        sim.step(); act.append(float(sim.state.buf[(sim.state.t - 1) % sim.state.buf.shape[0]].sum()) / n)
        if i >= 1000 and i % 50 == 0:   # finestra lunga: con la membrana ci sono pause quiete
            w = np.asarray(act[-500:])
            if w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-4 or sim.state.alive.mean() < 0.01:
                return dict(ind=ind, key=key(ind), fitness=0.0,
                            info={"motivo": "congelata", "ciclo": i, "act": float(w.mean())},
                            secs=round(time.time() - t0, 1))
    fit, info = score(np.asarray(act[SKIP:]))
    lam = lyapunov(cfg, sim) if fit > 0 else float("nan")
    gate = chaos_gate(lam); info["lyap"] = lam; info["eeg"] = round(fit, 4); info["gate"] = round(gate, 3)
    fit = fit * gate
    info["act"] = float(np.mean(act[SKIP:])); info["morti"] = float(1 - sim.state.alive.mean())
    np.save(os.path.join(OUT, f"act_{key(ind)}.npy"), np.asarray(act, np.float32))
    return dict(ind=ind, key=key(ind), fitness=round(fit, 4), info=info, secs=round(time.time() - t0, 1))


def lyapunov(cfg, a):
    """Esponente di Lyapunov massimo (Benettin) a partire dallo stato finale di ``a``.
    Rinormalizza buf, theta, w e conc e riallinea i contatori interi a ogni ciclo
    (la versione di ``autcell lyapunov`` non è valida in modalità frequenza/retro)."""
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


def seed_population(n):
    """Giro 4 (membrana): la rete A della baseline con le combinazioni guadagno/α del test
    mirato, la B più promettente, la baseline senza membrana come controllo, più casuali."""
    best = [r["ind"] for r in json.load(open(os.path.join(HERE, "ga3", "migliori.json")))[:2]]
    A, B = best
    pop = [dict(A, alpha=1.0)]
    for g, a in ((12, 0.5), (24, 0.5), (24, 0.2), (12, 0.2), (18, 0.35), (18, 0.5), (30, 0.3)):
        pop.append(dict(A, gain=float(g), alpha=a))
    pop.append(dict(B, gain=14.3, alpha=0.2))
    while len(pop) < n: pop.append(random_ind())
    return pop[:n]


def fmt(r):
    i = r["ind"]
    flags = "".join(c for c, k in (("A", "additive"), ("K", "kandel"), ("R", "retro"), ("F", "freq_mode")) if i[k])
    m = r["info"].get("motivo")
    tail = (f"MORTA({m} {r['info'].get('ciclo', '')})" if m else
            "eeg=%.2f λ=%+.3f β=%.2f picco=%.2f H=%.2f burst=%.2f f=%.3f" % (r["info"]["eeg"], r["info"]["lyap"], r["info"]["beta"],
                r["info"]["peak"], r["info"]["entropy"], r["info"]["burst"], r["info"]["fpeak"]))
    return (f"fit={r['fitness']:.3f} g={i['gain']:.2f} s={i['slope']:.2f} inh={i['inh']:.2f} pr={i['refr']:.2f} "
            f"α={i.get('alpha', 1.0):.2f} w={i['w_mean']:.2f}±{i['w_spread']:.2f} fg={i['forget']:.2f} η={i['hebb_rate']:.3f} {flags or '-'}  {tail}")


if __name__ == "__main__":
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    GENS = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    POP = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    random.seed(2029)
    cache = {}
    pop = seed_population(POP)
    with Pool(4) as pool, open(os.path.join(OUT, "individui.jsonl"), "a") as fo:
        for gen in range(GENS):
            todo = [p for p in pop if key(p) not in cache]
            for r in pool.imap_unordered(evaluate, todo):
                r["gen"] = gen; cache[r["key"]] = r
                fo.write(json.dumps(r) + "\n"); fo.flush()
            res = sorted((cache[key(p)] for p in pop), key=lambda r: -r["fitness"])
            vivi = sum(1 for r in res if r["fitness"] > 0)
            print(f"GEN {gen}: migliore {res[0]['fitness']:.3f}, media {np.mean([r['fitness'] for r in res]):.3f}, "
                  f"vive {vivi}/{len(res)}", flush=True)
            for r in res[:3]: print("   " + fmt(r), flush=True)
            # nuova generazione
            parents = [r["ind"] for r in res[:4]]
            nxt = [dict(r["ind"]) for r in res[:2]]                          # élite
            while len(nxt) < POP - 2:
                a, b = random.sample(parents, 2)
                c = mutate(crossover(a, b))
                if key(c) not in {key(x) for x in nxt}: nxt.append(c)
            nxt += [random_ind() for _ in range(2)]                           # immigrati
            pop = nxt
    best = sorted(cache.values(), key=lambda r: -r["fitness"])[:5]
    json.dump(best, open(os.path.join(OUT, "migliori.json"), "w"), indent=1)
    print("FINE. Migliori:", flush=True)
    for r in best: print("   " + fmt(r), flush=True)
else:
    OUT = sys.argv[1] if len(sys.argv) > 1 else "."
