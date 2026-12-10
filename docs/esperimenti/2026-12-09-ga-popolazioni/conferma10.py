"""Esperimento 37, conferma: le migliori reti del GA (ga10v2) su semi nuovi, 32³, ritmo v2.

Uso: GA10_BACKEND=jax GA10_LATO=32 python conferma10.py [processi]   (riprende da sola)
     python conferma10.py --tabella                                  → tabella per rete
Su Kaggle: cella 7 di kaggle_ga10.ipynb (un processo per GPU).

Reti (per gk, da ga10v2/generazioni.jsonl): le prime quattro del GA, tutte con tracce
pulite sui semi 0–1, più la baseline 5 come controllo (sui semi 2–3 deve ridare 0,736 e
0,728 della prova 36). Semi 2–5, gli stessi compiti e la stessa batteria del GA.
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import ga10

NETS = {"vincitore": "cb5bc76a56", "secondo": "d8db3a211e", "terzo": "7de12ab35d", "quarto": "6b68a5a7d4",
        "baseline 5": "947c8b0a05"}
SEEDS = (2, 3, 4, 5)
OUT = os.environ.get("CONFERMA_OUT", os.path.join(HERE, "conferma10"))


def genes():
    g = {}
    for l in open(os.path.join(HERE, "ga10v2", "generazioni.jsonl")):
        for r in json.loads(l)["pop"]:
            g[r["gk"]] = r["genes"]
    return {n: g[k] for n, k in NETS.items()}


def hw(nproc):
    import subprocess, platform
    try:
        g = [x for x in subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                                        capture_output=True, text=True).stdout.split("\n") if x.strip()]
    except FileNotFoundError:
        g = []
    dev = f"{len(g)} × {g[0]}" if g else platform.machine()
    return f"{dev}, backend {ga10.BACKEND}, {nproc} processi"


def tabella():
    rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
    by = {}
    for r in rows:
        by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
    print("| rete | semi | (S v2 + L)/2 | seme peggiore | S v2 | L | MC300 | C2 | accumulo | mem. lavoro | ritmo v2 | ritmo v1 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in NETS:
        sc = [ga10.seed_score(by[(n, s)]) + (by[(n, s)]["base"],) for s in SEEDS if len(by.get((n, s), {})) == len(ga10.TASKS)]
        if not sc:
            continue
        m = lambda f: np.mean([f(x) for x in sc])
        print(f"| {n} | {len(sc)} | {m(lambda x: x[0]):.3f} | {min(x[0] for x in sc):.3f} | {m(lambda x: x[1]):.2f} | "
              f"{m(lambda x: x[2]):.2f} | {m(lambda x: x[4]['mc300']):.1f} | {m(lambda x: x[4]['c2']):.0f} | "
              f"{m(lambda x: x[3]['acc400']):.2f} | {m(lambda x: x[3]['wm']):.2f} | {m(lambda x: x[3]['ritmo']):.2f} | "
              f"{m(lambda x: x[3]['ritmo_v1']):.2f} |")
        print("   per seme:", " ".join(f"s{s} {x[0]:.3f}" for s, x in zip(SEEDS, sc)))


if __name__ == "__main__":
    if "--tabella" in sys.argv:
        tabella(); sys.exit()
    from multiprocessing import Pool
    os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    G = genes()
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(genes=G[n], gk=ga10.gkey(G[n]), seed=s, task=t, out=OUT, nome=n)
            for n in NETS for s in SEEDS for t in ga10.TASKS if (n, s, t) not in done]
    pool_args = {}
    if ga10.BACKEND == "jax":
        import multiprocessing as mp
        q = mp.Manager().Queue()
        for i in range(nproc): q.put(str(i))
        pool_args = dict(initializer=ga10._gpu_init, initargs=(q,))
    meta = dict(versione=ga10.versione(), backend=ga10.BACKEND, lato=ga10.LATO,
                hardware=hw(nproc))
    print(f"{len(jobs)} run da fare", flush=True)
    t0 = time.time()
    with Pool(nproc, **pool_args) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(ga10.run_job, jobs):
            pass_name = next(j["nome"] for j in jobs if j["gk"] == r["gk"])
            r.update(meta, nome=pass_name)
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {pass_name} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    tabella()
