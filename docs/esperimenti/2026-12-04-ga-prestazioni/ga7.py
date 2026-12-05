"""Esperimento 18, "GA sulle prestazioni" (giro 7): si premiano le reti che eseguono meglio
i compiti, in un ambiente con il talamo esterno, e intanto si misura il loro EEG.

Uso: python ga7.py CARTELLA_OUT [processi] [generazioni]   (riprende da sola)

Ambiente (il migliore dell'esperimento 17): ingresso del compito u bianco nel 20% dei
neuroni (ampiezza 0,3 · guadagno) e talamo esterno k 0,05 · guadagno · s(t), con s un
rumore di Ornstein-Uhlenbeck di memoria τ 20, sul 50% dei neuroni (maschera casuale).
Rete 16³, 10.000 cicli, misure come nella prova 17 (stessa funzione evaluate).

Geni: guadagno [2, 12], inibizione [0,4, 0,85], α_max [0,1, 1] (log),
rapporto α_min/α_max [0,01, 1] (log; sopra 0,9 la rete è omogenea).
Fitness = media − deviazione standard della prestazione composta su 3 semi (0, 1, 2).
**L'EEG non entra nella fitness**: si registra soltanto (EEG v4, β, CV, copia del talamo).

Popolazione 24: generazione 0 con le 3 reti di riferimento della prova 17 più 21 casuali;
poi 4 élite, figli per torneo (3) con incrocio e mutazione. I run sono in cache per
(chiave, seme), quindi le élite non si ricalcolano e il GA riprende da dove si è fermato.
"""
import os, sys, json, time, random, hashlib
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-talamo-2"))
import talamo2
from talamo2 import mappa, versione, hardware, C_IN, W_STEPS

GENES = {"gain": ("f", 2.0, 12.0), "inh": ("f", 0.4, 0.85), "alpha": ("log", 0.1, 1.0), "ratio": ("log", 0.01, 1.0)}
SEEDS = (0, 1, 2)
POP, ELITE, TOUR = 24, 4, 3
ENV = dict(k=0.05, tau=20, mode="frac50", fb=0.0, sigma=1.0)
REF = [dict(gain=4.0, inh=0.65, alpha=1.0, ratio=1.0), dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1),
       dict(gain=6.0, inh=0.65, alpha=1.0, ratio=0.03)]


def clip(k, v): return float(min(max(v, GENES[k][1]), GENES[k][2]))


def rnd(k):
    t, lo, hi = GENES[k]
    return float(np.exp(random.uniform(np.log(lo), np.log(hi)))) if t == "log" else random.uniform(lo, hi)


def crossover(a, b):
    c = {}
    for k in GENES:
        if random.random() < 0.5: c[k] = random.choice([a[k], b[k]])
        elif GENES[k][0] == "log": c[k] = float(np.sqrt(a[k] * b[k]))
        else: c[k] = (a[k] + b[k]) / 2
    return c


def mutate(c, p=0.4, sigma=0.12):
    c = dict(c)
    for k, (t, lo, hi) in GENES.items():
        if random.random() >= p: continue
        c[k] = clip(k, float(np.exp(np.log(c[k]) + random.gauss(0, sigma * np.log(hi / lo))))) if t == "log" \
            else clip(k, c[k] + random.gauss(0, sigma * (hi - lo)))
    return c


def gkey(g):
    return hashlib.md5(json.dumps({k: round(v, 4) for k, v in sorted(g.items())}).encode()).hexdigest()[:10]


def to_ind(g, b):
    amax = g["alpha"]; amin = amax * g["ratio"] if g["ratio"] < 0.9 else amax
    return dict(b, gain=round(g["gain"], 4), inh=round(g["inh"], 4), alpha=round(amax, 4), alpha_min=round(amin, 4))


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def job(g, s, out, b):
    return dict(ENV, part="ga", ind=to_ind(g, b), seed=s, out=out, gk=gkey(g), genes=g)


def run_job(j):
    r = talamo2.evaluate(j)
    r.update(gk=j["gk"], genes=j["genes"]); return r


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    NGEN = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    b = mappa.base()
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, c_in=C_IN,
                bianco_cicli=W_STEPS, ambiente=ENV, fitness="media − dev. std della prestazione su 3 semi",
                eeg="eegscore4.py (solo misura)")
    cpath, gpath = os.path.join(OUT, "run.jsonl"), os.path.join(OUT, "generazioni.jsonl")
    cache = {}
    if os.path.exists(cpath):
        for r in map(json.loads, open(cpath)): cache[(r["gk"], r["seed"])] = r
    gens = [json.loads(l) for l in open(gpath)] if os.path.exists(gpath) else []
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| run in cache {len(cache)}, generazioni fatte {len(gens)}", flush=True)

    def fitness(g):
        p = [perf(cache[(gkey(g), s)]) for s in SEEDS]
        return float(np.mean(p) - np.std(p))

    if gens:
        last = gens[-1]; pop = [x["genes"] for x in last["pop"]]
    else:
        pop = REF + [{k: rnd(k) for k in GENES} for _ in range(POP - len(REF))]
    t_start = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fc, open(gpath, "a") as fg:
        for gen in range(len(gens), NGEN):
            random.seed(1234 + gen)
            if gen > 0:
                ranked = sorted(pop, key=fitness, reverse=True)
                tour = lambda: max(random.sample(ranked, TOUR), key=fitness)
                pop = ranked[:ELITE] + [mutate(crossover(tour(), tour())) for _ in range(POP - ELITE)]
            jobs = [job(g, s, OUT, b) for g in pop for s in SEEDS if (gkey(g), s) not in cache]
            jobs = list({(j["gk"], j["seed"]): j for j in jobs}.values())
            t0 = time.time()
            for r in pool.imap_unordered(run_job, jobs):
                r.update(meta); cache[(r["gk"], r["seed"])] = r
                fc.write(json.dumps(r, default=str) + "\n"); fc.flush()
            rows = []
            for g in pop:
                rr = [cache[(gkey(g), s)] for s in SEEDS]
                rows.append(dict(genes=g, gk=gkey(g), fitness=fitness(g), perf=[round(perf(r), 4) for r in rr],
                                 mc=[r["mc"] for r in rr], eeg=[r["bianco"]["eeg"] for r in rr],
                                 beta=[r["bianco"]["beta"] for r in rr], cv=[r["cv"] for r in rr],
                                 lyap=[r["lyap_carico"] for r in rr]))
            rows.sort(key=lambda x: -x["fitness"])
            fg.write(json.dumps(dict(gen=gen, pop=rows), default=str) + "\n"); fg.flush()
            bst = rows[0]; g = bst["genes"]
            eeg_all = [e for x in rows for e in x["eeg"]]
            print(f"gen {gen:2d} [{len(jobs)} run, {(time.time() - t0) / 60:.0f} min, tot {(time.time() - t_start) / 60:.0f} min] "
                  f"migliore: fitness {bst['fitness']:.3f} g {g['gain']:.2f} inh {g['inh']:.2f} α {g['alpha'] * (g['ratio'] if g['ratio'] < 0.9 else 1):.3f}–{g['alpha']:.3f} "
                  f"MC {np.mean(bst['mc']):.1f} EEG {np.mean(bst['eeg']):.2f} | mediana fitness {np.median([x['fitness'] for x in rows]):.3f}, "
                  f"EEG ≥ 0,7 nel {np.mean([e >= 0.7 for e in eeg_all]) * 100:.0f}% dei run", flush=True)
    print("FINE", flush=True)
