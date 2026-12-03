"""Giro 5, seconda fase: stesso GA di ga5.py ma con fitness = media − deviazione standard sui 4 semi.

Perché: con fitness = minimo, per 4 generazioni tutti i minimi sono rimasti sotto 0,01 e la
classifica dipendeva da differenze di millesimi (rumore). Media − deviazione standard premia
ancora la robustezza ma dà al GA una pendenza da seguire.

Riparte da tutti gli individui già valutati da ga5.py (cache per seme, nessun run rifatto):
la generazione 0 è fatta dei POP migliori secondo la nuova fitness.
Uso: python ga5b.py CARTELLA_GA5 CARTELLA_OUT [generazioni] [popolazione] [--riprendi]
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool
import ga5
from ga5 import SEMI, key, ikey, fix, crossover, mutate, random_ind, evaluate, aggregate, fmt


def rank(r):
    return (-r["media_meno_std"], -r["fitness"])


if __name__ == "__main__":
    RIPRENDI = "--riprendi" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--riprendi"]
    SRC, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    GENS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    POP = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    meta = json.load(open(os.path.join(SRC, "meta.json")))
    meta.update(fitness_individuo="media − deviazione standard sui 4 semi", fase="ga5b")
    seed_cache, ind_cache = {}, {}
    files = [(SRC, "semi.jsonl"), (SRC, "individui.jsonl")] + ([(OUT, "semi.jsonl"), (OUT, "individui.jsonl")] if RIPRENDI else [])
    for d, f in files:
        p = os.path.join(d, f)
        if not os.path.exists(p): continue
        for r in map(json.loads, open(p)):
            if f == "semi.jsonl": seed_cache[(r["key"], r["seed"])] = r
            else: ind_cache[r["ikey"]] = r
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
    print(f"CACHE: {len(seed_cache)} run, {len(ind_cache)} individui", flush=True)
    random.seed(2031)
    src_inds = [json.loads(l) for l in open(os.path.join(SRC, "individui.jsonl"))]
    pop = [r["ind"] for r in sorted(src_inds, key=rank)[:POP]]
    t_start = time.time()
    with Pool(8) as pool, open(os.path.join(OUT, "individui.jsonl"), "a") as fo, \
            open(os.path.join(OUT, "semi.jsonl"), "a") as fs:
        for gen in range(GENS):
            jobs = [(p, s, OUT, ga5.STEPS, ga5.SKIP) for p in pop for s in SEMI if (key(p), s) not in seed_cache]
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
            res = sorted({r["ikey"]: r for r in res}.values(), key=rank)
            print(f"GEN {gen}: {len(jobs)} run in {time.time() - t0:.0f} s (totale {(time.time() - t_start) / 60:.1f} min); "
                  f"migliore media−std {res[0]['media_meno_std']:.3f} (min {res[0]['fitness']:.3f}), "
                  f"individui con ≥3 semi buoni {sum(r['buoni'] >= 3 for r in res)}/{len(res)}", flush=True)
            for r in res[:3]: print(f"   m−s={r['media_meno_std']:.3f} " + fmt(r), flush=True)
            parents = [r["ind"] for r in res[:4]]
            nxt = [dict(r["ind"]) for r in res[:2]]
            while len(nxt) < POP - 2:
                a, b = random.sample(parents, 2)
                c = fix(mutate(crossover(a, b)))
                if key(c) not in {key(x) for x in nxt}: nxt.append(c)
            nxt += [fix(random_ind()) for _ in range(2)]
            pop = nxt
    best = sorted(ind_cache.values(), key=rank)[:8]
    json.dump(best, open(os.path.join(OUT, "migliori.json"), "w"), indent=1)
    print("FINE. Migliori (media − deviazione standard):", flush=True)
    for r in best: print(f"   m−s={r['media_meno_std']:.3f} " + fmt(r), flush=True)
