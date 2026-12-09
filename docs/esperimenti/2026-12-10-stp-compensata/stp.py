"""Esperimento 41, "STP compensata": la plasticità a breve termine (M3) con il guadagno ricorrente
corretto per l'efficacia a regime delle sinapsi.

Uso: GA10_LATO=16 python stp.py CARTELLA_OUT [processi]   (Pi 4, Numba; riprende da sola)
     python stp.py CARTELLA_OUT --tabella

Perché: nella prova 39 la STP con i valori della letteratura cambia il guadagno effettivo, perché
con attività ~0,27 a ogni ciclo le sinapsi vanno subito a regime: efficacia u·x/U ≈ 0,14 con la
depressione e ≈ 1,5 con la facilitazione. Qui il guadagno **solo ricorrente** viene moltiplicato per
k ≈ 1/efficacia (e per due valori attorno), mentre la corrente d'ingresso dei compiti resta quella
della baseline 6 (in Mista l'ingresso è proporzionale al guadagno di ogni neurone: lo si divide per
k). Domanda: a parità di guadagno effettivo, la STP aggiunge qualcosa? E l'attività spontanea senza
rumore della facilitazione sopravvive senza caos?
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-10-varianti"))
import numpy as np
import varianti as V
from varianti import R, ga10, ga9, BACKEND, LATO
import popolazioni as P

VARS = {
    "facilita ×0,55": ("STP facilita", 0.55),
    "facilita ×0,66": ("STP facilita", 0.66),
    "facilita ×0,80": ("STP facilita", 0.80),
    "deprime ×5": ("STP deprime", 5.0),
    "deprime ×7,35": ("STP deprime", 7.35),
    "deprime ×10": ("STP deprime", 10.0),
}
SEEDS = (0, 1)
TASKS = R.TASKS
K = 1.0
_init = P.Mista.__init__


def _init_k(self, cfg, state=None):
    _init(self, cfg, state)
    if K != 1.0 and getattr(self, "gain_map", None) is not None and self._amp is not None:
        self.gain_map = (self.gain_map * np.float32(K)).astype(np.float32)
        self._amp = (self._amp / np.float32(K)).astype(np.float32)


P.Mista.__init__ = _init_k


def run_job(j):
    global K
    V.VARIANT, K = VARS[j["nome"]]
    g = R.genes(1.0); name = j["nome"].replace(" ", "_").replace(",", "").replace("×", "x")
    t0 = time.time()
    if j["task"] == "riposo":
        r = dict(gk=name, seed=j["seed"], task="riposo", **R.run_rest(g, j["seed"], j["out"], name))
    else:
        r = ga10.run_job(dict(genes=g, gk=name, seed=j["seed"], task=j["task"], out=j["out"]))
    r.update(nome=j["nome"], variante=V.VARIANTS[V.VARIANT], k=K, cicli=R.LEN[j["task"]], secs=round(time.time() - t0, 1))
    return r


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    by = {}
    for r in rows:
        by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
    print("| variante | semi | (S v2 + L)/2 | S v2 | L | MC300 | acc | wm | ritmo v2 | riposo: m | Δ | CV | attività | EEG | picco max |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in VARS:
        rr = [by.get((n, k), {}) for k in SEEDS]
        sc = [ga10.seed_score(x) for x in rr if all(t in x for t in ga10.TASKS)]
        rest = [x["riposo"] for x in rr if "riposo" in x]
        f = lambda v, d=2: f"{np.mean(v):.{d}f}" if v else "—"
        tag = n.replace(" ", "_").replace(",", "").replace("×", "x")
        pk = [R.peak(np.load(os.path.join(out, "tracce", fn))) for fn in os.listdir(os.path.join(out, "tracce"))
              if fn.startswith(tag + "_s")]
        print(f"| {n} | {len(sc)} | {f([x[0] for x in sc], 3)} | {f([x[1] for x in sc])} | {f([x[2] for x in sc])} | "
              f"{f([x['base']['mc300'] for x in rr if 'base' in x], 1)} | {f([x[3]['acc400'] for x in sc])} | "
              f"{f([x[3]['wm'] for x in sc])} | {f([x[3]['ritmo'] for x in sc])} | {f([x['m'] for x in rest], 4)} | "
              f"{np.mean([x['delta'] for x in rest]) if rest else float('nan'):.1e} | {f([x['cv'] for x in rest], 3)} | "
              f"{f([x['act'] for x in rest], 3)} | {f([x['eeg'] for x in rest])} | {max(pk) if pk else float('nan'):.2f} |")
        print("   per seme:", " ".join(f"s{k} {x[0]:.3f}" for k, x in zip(SEEDS, sc)))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=n, seed=k, task=t, out=OUT) for n in VARS for k in SEEDS for t in TASKS if (n, k, t) not in done]
    jobs.sort(key=lambda j: -R.LEN[j["task"]])
    meta = dict(versione=ga9.versione(), backend=BACKEND, lato=LATO, hardware=ga9.hardware(nproc),
                rete=f"baseline 6 ({R.GK_B6})")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
