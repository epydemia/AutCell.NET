"""Giro evolutivo 5, "GA robusta": ogni individuo valutato su più semi, fitness = minimo.

Uso: python ga5.py CARTELLA_OUT [generazioni] [popolazione] [cicli] [scarto] [processi] [--riprendi]
Default: 8 generazioni da 12, 32³, 10.000 cicli di cui i primi 1.500 scartati, 8 processi.
Con --riprendi ricarica i risultati già salvati in CARTELLA_OUT (semi.jsonl, individui.jsonl,
meta.json) e ripercorre il GA dallo stesso seme casuale: le popolazioni sono le stesse del
run interrotto (ogni scelta dipende solo dai risultati, che sono in cache) e si calcolano
solo i run mancanti. Versione e hardware restano quelli del lancio originale.

Rispetto a ga4.py (giro 4, cartella 2026-12-03-evolutivo-membrana):
- fitness EEG v4 (eegscore4.py) × cancello sul caos (λ 0,02–0,2, gemelli con V);
- ogni individuo valutato con i semi SEMI (init.seed); fitness = minimo sui semi,
  salvati anche media, media − deviazione standard e i valori per seme;
- rete 32³, backend Numba (1 thread per processo), weight_stats_every = 1000;
- Kandel e retrodiffusione fissati a false (il backend Numba non li supporta; il giro 4
  li aveva comunque scartati); gli altri geni e intervalli sono quelli di ga4;
- cache per (individuo, seme): un individuo già visto non si rivaluta;
- generazione 0 più grande: le reti del giro 4 con fitness v4 ≥ 0,99, variazioni della
  ricetta e qualche individuo casuale.
Ogni riga dei risultati contiene la versione del programma e l'hardware.
"""
import os, sys, json, time, random, hashlib, platform, subprocess
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
G4 = os.path.join(HERE, "../2026-12-03-evolutivo-membrana")
V4 = os.path.join(HERE, "../2026-12-03-fitness-v4")
sys.path.insert(0, REPO); sys.path.insert(0, V4); sys.path.insert(0, G4)
from autcell.cli import _load_config
from autcell.simulation import Simulation
from eegscore4 import score, chaos_gate
import ga4  # geni, incrocio, mutazione e chiave dell'individuo
from ga4 import GENES, crossover, mutate, random_ind, key

SIDE, TWIN, EPS = 32, 400, 1e-4
SEMI = (0, 1, 2, 3)
STEPS, SKIP = 10000, 1500


def versione():
    h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "autcell"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    b = subprocess.run(["git", "branch", "--show-current"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    return f"{h} (branch {b})" + (" + modifiche non committate in autcell/" if dirty else "")


def hardware(nproc):
    import numba
    return (f"Mac M1 ({platform.machine()}, {os.cpu_count()} core), {nproc} processi × 1 thread Numba; "
            f"Python {platform.python_version()}, NumPy {np.__version__}, Numba {numba.__version__}")


def fix(ind):
    """Geni non supportati dal backend Numba: sempre spenti."""
    ind = dict(ind); ind["kandel"] = False; ind["retro"] = False
    return ind


def ikey(ind):
    return hashlib.md5((key(ind) + str(SEMI)).encode()).hexdigest()[:10]


def overrides(ind, seed):
    inh = ind["inh"]
    mode = '"frequency"' if ind["freq_mode"] else '"amplitude"'
    rule = '"additive"' if ind.get("additive") else '"multiplicative"'
    return [f"grid.shape=[{SIDE},{SIDE},{SIDE}]", "run.electrodes=[]", f"init.seed={seed}",
            'run.backend="numba"', "run.weight_stats_every=1000",
            f"neuron.gain={ind['gain']}", f"neuron.slope={ind['slope']}", f"neuron.refractory={ind['refr']}",
            f"init.excitatory_inhibitory=[{1 - inh},{inh}]", f"init.weight_mean={ind['w_mean']}",
            f"init.weight_spread={ind['w_spread']}", f"plasticity.hebb.forget={ind['forget']}",
            f"plasticity.hebb.rate={ind['hebb_rate']}", "plasticity.kandel.enabled=false",
            "plasticity.retro.enabled=false", f"neuron.mode={mode}", f"neuron.threshold_rule={rule}",
            f"neuron.threshold_step={ind.get('th_step', 0.1)}", f"neuron.membrane_alpha={ind.get('alpha', 1.0)}"]


def lyapunov(cfg, a):
    """Benettin con gemello: rinormalizza buf, theta, w, conc, v e riallinea i contatori."""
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
    """Un individuo con un seme: punteggio EEG v4, λ, fitness del seme. Salva la traccia."""
    ind, seed, out, steps, skip = job
    t0 = time.time(); k = key(ind)
    base = dict(key=k, seed=seed)
    try:
        cfg = _load_config(os.path.join(REPO, "configs/default.toml"), overrides(ind, seed))
        sim = Simulation(cfg)
    except Exception as e:
        return dict(base, fit=0.0, motivo=f"config: {e}", secs=0)
    n = sim.state.alive.size; act = np.empty(steps, np.float32)
    for i in range(steps):
        sim.step(); act[i] = float(sim.state.buf[(sim.state.t - 1) % sim.state.buf.shape[0]].sum()) / n
        if i >= 1000 and i % 50 == 0:   # finestra lunga: con la membrana ci sono pause quiete
            w = act[i - 499:i + 1]
            if w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-4 or sim.state.alive.mean() < 0.01:
                np.save(os.path.join(out, "tracce", f"{k}_s{seed}.npy"), act[:i + 1])
                return dict(base, fit=0.0, motivo="congelata", ciclo=i, act=float(w.mean()),
                            secs=round(time.time() - t0, 1))
    np.save(os.path.join(out, "tracce", f"{k}_s{seed}.npy"), act)
    eeg, ft = score(act[skip:].astype(float))
    lam = lyapunov(cfg, sim) if eeg > 0 else float("nan")
    gate = chaos_gate(lam)
    r = dict(base, fit=round(eeg * gate, 4), eeg=round(eeg, 4), lyap=lam, gate=round(gate, 3),
             act=float(act[skip:].mean()), morti=float(1 - sim.state.alive.mean()), secs=round(time.time() - t0, 1))
    for a in ("beta", "beta_low", "peak", "fpeak", "entropy", "burst", "hf", "cv", "fondo_basso", "penalita", "motivo"):
        if a in ft: r[a] = ft[a]
    return r


def aggregate(ind, per_seed, gen, meta):
    f = np.array([per_seed[s]["fit"] for s in SEMI])
    return dict(ind=ind, key=key(ind), ikey=ikey(ind), semi=list(SEMI), gen=gen,
                fitness=round(float(f.min()), 4), media=round(float(f.mean()), 4),
                media_meno_std=round(float(f.mean() - f.std()), 4), buoni=int((f >= 0.8).sum()),
                per_seme=[per_seed[s] for s in SEMI], **meta)


def seed_population(n_var=6, n_rand=2):
    """Gen 0: reti del giro 4 con fitness v4 ≥ 0,99 (seme 0), variazioni della ricetta, casuali."""
    g4 = {r["key"]: r["ind"] for r in map(json.loads, open(os.path.join(G4, "individui.jsonl")))}
    rv = [r for r in map(json.loads, open(os.path.join(V4, "rivalutazione.jsonl"))) if r["seed"] == 0 and r["fit4"] >= 0.99]
    pop, seen = [], set()
    for r in sorted(rv, key=lambda r: -r["fit4"]):
        ind = fix(g4[r["key"]])
        # geni senza effetto (retro_decay con retro spenta, th_step con soglia moltiplicativa) non contano
        eff = {k: v for k, v in ind.items() if k != "retro_decay" and (k != "th_step" or ind.get("additive"))}
        sig = json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in sorted(eff.items())})
        if sig not in seen: seen.add(sig); pop.append(ind)
    base = pop[0]
    for _ in range(n_var):
        pop.append(fix(dict(base, gain=random.uniform(18, 33), alpha=random.uniform(0.28, 0.40),
                            inh=random.uniform(0.60, 0.70))))
    for _ in range(n_rand): pop.append(fix(random_ind()))
    return pop


def fmt(r):
    i = r["ind"]
    flags = "".join(c for c, k in (("A", "additive"), ("F", "freq_mode")) if i[k]) or "-"
    ps = " ".join(("%.2f" % p["fit"]) if "motivo" not in p or p.get("eeg") is not None else "×" for p in r["per_seme"])
    lam = " ".join(("%+.2f" % p["lyap"]) if p.get("lyap") == p.get("lyap") and "lyap" in p else "  — " for p in r["per_seme"])
    return (f"min={r['fitness']:.3f} media={r['media']:.3f} buoni={r['buoni']}/4 [{ps}] λ[{lam}]  "
            f"g={i['gain']:.1f} α={i['alpha']:.2f} inh={i['inh']:.2f} s={i['slope']:.2f} pr={i['refr']:.2f} "
            f"w={i['w_mean']:.2f}±{i['w_spread']:.2f} fg={i['forget']:.2f} η={i['hebb_rate']:.3f} {flags}")


if __name__ == "__main__":
    RIPRENDI = "--riprendi" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--riprendi"]
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    GENS = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    POP = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    steps = int(sys.argv[4]) if len(sys.argv) > 4 else STEPS
    skip = int(sys.argv[5]) if len(sys.argv) > 5 else SKIP
    nproc = int(sys.argv[6]) if len(sys.argv) > 6 else 8
    meta = dict(versione=versione(), hardware=hardware(nproc), fitness_fn="eegscore4.py", backend="numba",
                lato=SIDE, cicli=steps, scarto=skip)
    seed_cache, ind_cache = {}, {}
    if RIPRENDI:
        meta = json.load(open(os.path.join(OUT, "meta.json")))
        for f, c, k in (("semi.jsonl", seed_cache, lambda r: (r["key"], r["seed"])), ("individui.jsonl", ind_cache, lambda r: r["ikey"])):
            p = os.path.join(OUT, f)
            if os.path.exists(p):
                for r in map(json.loads, open(p)): c[k(r)] = r
        print(f"RIPRESA: {len(seed_cache)} run e {len(ind_cache)} individui già calcolati", flush=True)
    else:
        json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
    print("META", json.dumps(meta, ensure_ascii=False), flush=True)
    random.seed(2030)
    pop = seed_population()
    t_start = time.time()
    with Pool(nproc) as pool, open(os.path.join(OUT, "individui.jsonl"), "a") as fo, \
            open(os.path.join(OUT, "semi.jsonl"), "a") as fs:
        for gen in range(GENS):
            jobs = [(p, s, OUT, steps, skip) for p in pop for s in SEMI if (key(p), s) not in seed_cache]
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
                  f"migliore min {res[0]['fitness']:.3f}, media dei min {np.mean([r['fitness'] for r in res]):.3f}, "
                  f"individui con ≥3 semi buoni {sum(r['buoni'] >= 3 for r in res)}/{len(res)}", flush=True)
            for r in res[:3]: print("   " + fmt(r), flush=True)
            # nuova generazione: 2 élite, figli dei 4 migliori, 2 immigrati (come ga4)
            parents = [r["ind"] for r in res[:4]]
            nxt = [dict(r["ind"]) for r in res[:2]]
            while len(nxt) < POP - 2:
                a, b = random.sample(parents, 2)
                c = fix(mutate(crossover(a, b)))
                if key(c) not in {key(x) for x in nxt}: nxt.append(c)
            nxt += [fix(random_ind()) for _ in range(2)]
            pop = nxt
    best = sorted(ind_cache.values(), key=lambda r: (-r["fitness"], -r["media"]))[:8]
    json.dump(best, open(os.path.join(OUT, "migliori.json"), "w"), indent=1)
    print("FINE. Migliori:", flush=True)
    for r in best: print("   " + fmt(r), flush=True)
