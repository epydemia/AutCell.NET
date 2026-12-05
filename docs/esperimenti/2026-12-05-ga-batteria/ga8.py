"""Esperimento 21, "GA sulla batteria completa" (giro 8): si premiano insieme i compiti
brevi e quelli lunghi; l'EEG si misura soltanto, come conseguenza.

Uso: python ga8.py CARTELLA_OUT [processi] [generazioni]   (riprende da sola)

Perché: nella prova 20 la classifica delle reti si ribalta passando dai compiti brevi
(memoria di ~50 cicli) a quelli di centinaia di cicli, e il GA della prova 18, che guardava
solo i brevi, aveva eliminato l'α eterogeneo, il migliore sui lunghi. Qui il GA vede tutto.

Rete 16³, nessun talamo (con il talamo l'EEG misura l'ingresso, prova 19). Per ogni rete
e seme, quattro run separati (stesse funzioni della prova 20):
- "base": MC, QC, XC, NARMA-10, λ sotto carico, EEG (10.800 cicli);
- "accumulo": clic sinistra/destra, 20.000 cicli; punteggio r² della differenza su 400 cicli;
- "memoria": 4 simboli ogni 300–700 cicli con distrattore, 40.000 cicli; punteggio
  accuratezza bilanciata a 200–700 cicli dal simbolo, riscalata (0,25 → 0, 1 → 1);
- "ritmo60": ritmo di periodo 60 con continuazione, 13.200 cicli; punteggio aggancio di
  fase R nel silenzio.
Breve S = prestazione composta di sempre; lunga L = media dei tre punteggi lunghi.
Punteggio del seme = (S + L) / 2; fitness = media − deviazione standard su 2 semi (0, 1).
Il contesto nascosto non c'è: nella prova 20 non distingueva le reti.

Geni: guadagno [2, 24], inibizione [0,4, 0,85], α_max [0,1, 1] (log), rapporto
α_min/α_max [0,01, 1] (log; sopra 0,9 la rete è omogenea). Popolazione 14: generazione 0
con le 5 reti della prova 20 più 9 casuali; poi 4 élite e figli per torneo (3) con incrocio
e mutazione (come la prova 18). I run sono in cache per (rete, seme, compito).
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-05-compiti-lunghi"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-talamo-2"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-ga-prestazioni"))
import lunghi
import ga7
from ga7 import gkey, to_ind, perf, crossover, mutate, rnd
from talamo2 import mappa, versione, hardware, eeg

ga7.GENES.clear()
ga7.GENES.update({"gain": ("f", 2.0, 24.0), "inh": ("f", 0.4, 0.85), "alpha": ("log", 0.1, 1.0), "ratio": ("log", 0.01, 1.0)})
GENES = ga7.GENES
SEEDS = (0, 1)
POP, ELITE, TOUR = 14, 4, 3
TASKS = ("base", "accumulo", "memoria", "ritmo60")
LEN = {"base": 10_800, "accumulo": 20_000, "memoria": 40_000, "ritmo60": 13_200}
lunghi.length = lambda task: LEN[task]          # run più corti della prova 20
REF = [dict(lunghi.NETS[n]) for n in lunghi.NETS]


def long_score(rr):
    a2 = rr["accumulo"]["acc_r2"]; a2 = a2.get(400, a2.get("400"))  # chiavi int in memoria, str dal file
    acc = min(max(a2, 0.0), 1.0)
    b = rr["memoria"]["wm_acc_bins"]
    wm = min(max(((b["200-400"] + b["400-700"]) / 2 - 0.25) / 0.75, 0.0), 1.0)
    ry = min(max(rr["ritmo60"]["rhythm_R_off"], 0.0), 1.0)
    return (acc + wm + ry) / 3, dict(acc400=acc, wm=wm, ritmo=ry)


def seed_score(rr):
    S = perf(rr["base"]); L, parts = long_score(rr)
    return (S + L) / 2, S, L, parts


def run_job(j):
    t0 = time.time(); g, s, task, out = j["genes"], j["seed"], j["task"], j["out"]
    ind = to_ind(g, mappa.base())
    r = dict(gk=j["gk"], genes=g, seed=s, task=task)
    if task == "base":
        import talamo2
        b = talamo2.evaluate(dict(part="base", ind=ind, k=0.0, tau=20, mode="tutti", fb=0.0, sigma=1.0, seed=s, out=out))
        r.update({k: b[k] for k in ("mc", "qc", "xc", "narma", "r2", "lyap_carico", "bianco", "cv", "act")})
        r["eeg"] = b["bianco"]["eeg"]
    else:
        sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{j['gk']}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1))
    return r


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    NGEN = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, talamo="nessuno",
                cicli=LEN, fitness="media − dev. std su 2 semi di (S + L)/2", eeg_fn="eegscore4.py (solo misura)")
    cpath, gpath = os.path.join(OUT, "run.jsonl"), os.path.join(OUT, "generazioni.jsonl")
    cache = {}
    if os.path.exists(cpath):
        for r in map(json.loads, open(cpath)):
            r["eeg"] = r["bianco"]["eeg"]  # i primi run di db21221 avevano "eeg" coperto dai metadati
            cache[(r["gk"], r["seed"], r["task"])] = r
    gens = [json.loads(l) for l in open(gpath)] if os.path.exists(gpath) else []
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| run in cache {len(cache)}, generazioni fatte {len(gens)}", flush=True)

    def rr(g, s): return {t: cache[(gkey(g), s, t)] for t in TASKS}

    def fitness(g):
        p = [seed_score(rr(g, s))[0] for s in SEEDS]
        return float(np.mean(p) - np.std(p))

    pop = [x["genes"] for x in gens[-1]["pop"]] if gens else REF + [{k: rnd(k) for k in GENES} for _ in range(POP - len(REF))]
    t_start = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fc, open(gpath, "a") as fg:
        for gen in range(len(gens), NGEN):
            random.seed(4321 + gen)
            if gen > 0:
                ranked = sorted(pop, key=fitness, reverse=True)
                tour = lambda: max(random.sample(ranked, TOUR), key=fitness)
                pop = ranked[:ELITE] + [mutate(crossover(tour(), tour())) for _ in range(POP - ELITE)]
            jobs = {(gkey(g), s, t): dict(genes=g, gk=gkey(g), seed=s, task=t, out=OUT)
                    for g in pop for s in SEEDS for t in TASKS if (gkey(g), s, t) not in cache}
            jobs = sorted(jobs.values(), key=lambda j: -LEN[j["task"]])
            t0 = time.time()
            for r in pool.imap_unordered(run_job, jobs):
                r.update(meta); cache[(r["gk"], r["seed"], r["task"])] = r
                fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            rows = []
            for g in pop:
                sc = [seed_score(rr(g, s)) for s in SEEDS]
                rows.append(dict(genes=g, gk=gkey(g), fitness=fitness(g), punteggio=[round(x[0], 4) for x in sc],
                                 S=[round(x[1], 4) for x in sc], L=[round(x[2], 4) for x in sc], parti=[x[3] for x in sc],
                                 mc=[rr(g, s)["base"]["mc"] for s in SEEDS], lyap=[rr(g, s)["base"]["lyap_carico"] for s in SEEDS],
                                 eeg={t: [rr(g, s)[t]["eeg"] for s in SEEDS] for t in TASKS}))
            rows.sort(key=lambda x: -x["fitness"])
            fg.write(json.dumps(dict(gen=gen, pop=rows), default=str, ensure_ascii=False) + "\n"); fg.flush()
            bst = rows[0]; g = bst["genes"]
            amin = g["alpha"] * (g["ratio"] if g["ratio"] < 0.9 else 1)
            eeg_all = [e for x in rows for v in x["eeg"].values() for e in v]
            print(f"gen {gen} [{len(jobs)} run, {(time.time() - t0) / 60:.0f} min, tot {(time.time() - t_start) / 60:.0f} min] "
                  f"migliore: fitness {bst['fitness']:.3f} (S {np.mean(bst['S']):.2f}, L {np.mean(bst['L']):.2f}) "
                  f"g {g['gain']:.2f} inh {g['inh']:.2f} α {amin:.3f}–{g['alpha']:.3f} MC {np.mean(bst['mc']):.1f} "
                  f"EEG {np.mean([e for v in bst['eeg'].values() for e in v]):.2f} | mediana fitness "
                  f"{np.median([x['fitness'] for x in rows]):.3f}, EEG ≥ 0,7 nel {np.mean([e >= 0.7 for e in eeg_all]) * 100:.0f}% dei run", flush=True)
    print("FINE", flush=True)
