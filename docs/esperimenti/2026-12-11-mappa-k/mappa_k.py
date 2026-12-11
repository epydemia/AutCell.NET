"""Esperimento 51, "mappa di k con la normalizzazione": la baseline 6 con la normalizzazione dei
pesi e il guadagno ricorrente k da 1,00 a 1,15, più due controlli (baseline 6; k 1,03 senza
normalizzazione), sui semi 2–9 (mai visti dal GA 49), 32³, la stessa batteria del GA 49 (base,
accumulo, memoria, ritmo60, riposo).

Perché: nel GA 49 vince normalizzazione + k 1,03 (0,778 contro 0,766 sui semi 2–5, senza il seme
cattivo) ma perde ~9 di MC300; nel GA, con k 1,11–1,13 la MC300 torna a 67–70 a fitness quasi
uguale. Qui si misura la curva su 8 semi per scegliere la baseline 7.

Usa il codice del GA 49 (../2026-12-11-ga-geni-nuovi/ga11.py): stessi compiti, stessa fitness,
stesso modo di applicare k (solo il guadagno ricorrente).
Uso: GA10_BACKEND=jax GA10_LATO=32 python mappa_k.py CARTELLA_OUT [processi]   (Kaggle, 2 × T4)
     GA10_LATO=16 python mappa_k.py CARTELLA_OUT 3                            (Pi, Numba)
     python mappa_k.py CARTELLA_OUT --tabella
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-ga-geni-nuovi"))
import numpy as np
import ga11
from ga11 import SPENTO, TASKS, gkey, run_job, cost, score, BACKEND

SEMI = tuple(int(s) for s in os.environ.get("MAPPA_SEMI", "2,3,4,5,6,7,8,9").split(","))
KS = (1.00, 1.03, 1.06, 1.09, 1.12, 1.15)
RETI = {"baseline 6": dict(SPENTO), "k 1,03 senza norm.": dict(SPENTO, k=1.03)}
RETI.update({"norm., k " + f"{k:.2f}".replace(".", ","): dict(SPENTO, k=k, norm=1.0) for k in KS})


def tabella(OUT):
    rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
    by = {}
    for r in rows:
        by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
    print("| rete | semi | (S v2 + L)/2 | dev. std | seme peggiore | S v2 | L | MC300 | C2 | acc | mem. lavoro | attività |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    per = {}
    for n in RETI:
        ss = [s for s in SEMI if all(t in by.get((n, s), {}) for t in TASKS)]
        if not ss: continue
        sc = {s: score(by[(n, s)]) for s in ss}
        v = np.array([sc[s][0] for s in ss]); per[n] = {s: sc[s][0] for s in ss}
        m = lambda f, d=2: f"{np.mean([f(s) for s in ss]):.{d}f}"
        print(f"| {n} | {len(ss)} | {v.mean():.3f} | {v.std():.3f} | {v.min():.3f} (s{ss[int(v.argmin())]}) | "
              f"{m(lambda s: sc[s][1])} | {m(lambda s: sc[s][2])} | {m(lambda s: by[(n, s)]['base']['mc300'], 1)} | "
              f"{m(lambda s: by[(n, s)]['base'].get('c2', float('nan')), 0)} | {m(lambda s: sc[s][3]['acc400'])} | "
              f"{m(lambda s: sc[s][3]['wm'])} | {m(lambda s: by[(n, s)]['base']['act'], 3)} |")
    print("\nPer seme, (S v2 + L)/2:")
    for n, d in per.items():
        print(f"  {n:20s}", " ".join(f"s{s} {v:.3f}" for s, v in d.items()))


def main():
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); return
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else (max(1, len(ga11._gpus())) if BACKEND == "jax" else 3)
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(genes=g, gk=gkey(g), seed=s, task=t, out=OUT, nome=n) for n, g in RETI.items() for s in SEMI
            for t in TASKS if (n, s, t) not in done]
    jobs.sort(key=lambda j: -cost(j))
    meta = ga11._meta(nproc); t0 = time.time()
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    with ga11._pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta); fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)


if __name__ == "__main__":
    main()
