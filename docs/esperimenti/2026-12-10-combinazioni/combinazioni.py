"""Esperimento 42, "combinazioni": le aggiunte che nella prova 39 migliorano qualcosa, insieme.

Uso: GA10_LATO=16 python combinazioni.py CARTELLA_OUT [processi]   (Pi 4, Numba; riprende da sola)
     python combinazioni.py CARTELLA_OUT --tabella

Perché: nella prova 39 nessuna aggiunta batte la baseline 6 da sola, ma tre cambiano qualcosa di
preciso: la normalizzazione porta L a 0,62 (memoria di lavoro 0,99) e abbassa MC300; NMDA porta
MC300 a 69,6 e abbassa la memoria di lavoro; le lontane per neurone con λ 2 aggiungono ~+0,007.
Normalizzazione e NMDA si muovono in direzioni opposte (L contro memoria breve): insieme potrebbero
sommare i vantaggi. NMDA anche più debole (ρ 0,1), perché con ρ 0,2 la memoria di lavoro scende.
Il riferimento è la baseline 6 della prova 39 (0,766, stesso codice e stessi semi).
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-10-varianti"))
import numpy as np
import varianti as V
from varianti import R, ga10, ga9, BACKEND, LATO

NORM = {"plasticity.normalize": dict(enabled=True)}
NMDA = {"synapse": dict(nmda=True, nmda_fraction=0.2, nmda_alpha=0.05)}
NMDA1 = {"synapse": dict(nmda=True, nmda_fraction=0.1, nmda_alpha=0.05)}
LONT = {"grid": dict(long_mode="per_neuron", long_lambda=2.0)}
COMBO = {
    "normalizzazione + NMDA": {**NORM, **NMDA},
    "normalizzazione + NMDA ρ 0,1": {**NORM, **NMDA1},
    "NMDA ρ 0,1": dict(NMDA1),
    "lontane λ 2 + normalizzazione": {**LONT, **NORM},
    "lontane λ 2 + NMDA": {**LONT, **NMDA},
    "lontane λ 2 + normalizzazione + NMDA": {**LONT, **NORM, **NMDA},
}
V.VARIANTS.update(COMBO)
SEEDS = (0, 1)
TASKS = V.TASKS


def tabella(out):
    keep = dict(V.VARIANTS); V.VARIANTS.clear(); V.VARIANTS.update(COMBO)
    V.tabella(out)
    V.VARIANTS.clear(); V.VARIANTS.update(keep)


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=n, seed=k, task=t, out=OUT) for n in COMBO for k in SEEDS for t in TASKS if (n, k, t) not in done]
    jobs.sort(key=lambda j: -R.LEN[j["task"]])
    meta = dict(versione=ga9.versione(), backend=BACKEND, lato=LATO, hardware=ga9.hardware(nproc),
                rete=f"baseline 6 ({R.GK_B6})")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(V.run_job, jobs):
            r.update(meta)
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
