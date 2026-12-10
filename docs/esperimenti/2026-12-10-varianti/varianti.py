"""Esperimento 39, "prima prova delle aggiunte" (passi M3–M8 della proposta 2026-12-09-modello-completo):
la baseline 6 con una aggiunta alla volta, valori di letteratura, nessuna ottimizzazione.

Uso: GA10_LATO=16 python varianti.py CARTELLA_OUT [processi]   (Pi 4, Numba; riprende da sola)
     GA10_BACKEND=jax GA10_LATO=32 python varianti.py CARTELLA_OUT [processi]   (Kaggle)
     python varianti.py CARTELLA_OUT --tabella

Domanda: che cosa fa ciascuna aggiunta, da sola, alla batteria v2 (memoria breve, accumulo, memoria
di lavoro, ritmo v2), al riposo (m, congelamento, EEG) e alle tracce? È un primo sguardo: i valori
sono quelli tipici, non ottimizzati; il GA sui geni nuovi viene dopo.

Varianti (VARIANTS): baseline 6; STP che deprime (U 0,5, τ_f 20, τ_d 50) e che facilita (U 0,1,
τ_f 150, τ_d 20; Mongillo e colleghi 2008, in cicli); normalizzazione (target automatici, Hebb
invariato); connessioni lontane per neurone, uniformi e con λ 2; NMDA (ρ 0,2, α_s 0,05).
M6 (tre fattori) e M7 (Hebb temporale) richiedono compiti con premio e sequenze: prove a parte.
Rete: baseline 6 (moduli 50/50), semi 0–1, stessa batteria e stesso compito "riposo" della prova 38.
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-09-rumore"))
import numpy as np
import rumore as R
from rumore import ga10, ga9, LATO, BACKEND

VARIANTS = {
    "baseline 6": {},
    "STP deprime": {"synapse": dict(stp=True, U=0.5, tau_f=20.0, tau_d=50.0)},
    "STP facilita": {"synapse": dict(stp=True, U=0.1, tau_f=150.0, tau_d=20.0)},
    "normalizzazione": {"plasticity.normalize": dict(enabled=True)},
    "lontane per neurone": {"grid": dict(long_mode="per_neuron")},
    "lontane per neurone λ 2": {"grid": dict(long_mode="per_neuron", long_lambda=2.0)},
    "NMDA": {"synapse": dict(nmda=True, nmda_fraction=0.2, nmda_alpha=0.05)},
}
SEEDS = (0, 1)
TASKS = R.TASKS
VARIANT = "baseline 6"
_base_cfg = R._orig_cfg


def _cfg_variant(ind, seed):
    c = _base_cfg(ind, seed)
    for sec, vals in VARIANTS[VARIANT].items():
        obj = c
        for part in sec.split("."):
            obj = getattr(obj, part)
        for k, v in vals.items():
            setattr(obj, k, v)
    return c.validate()


ga10._cfg = _cfg_variant


def run_job(j):
    global VARIANT
    VARIANT = j["nome"]
    g = R.genes(1.0); name = j["nome"].replace(" ", "_")
    t0 = time.time()
    if j["task"] == "riposo":
        r = dict(gk=name, seed=j["seed"], task="riposo", **R.run_rest(g, j["seed"], j["out"], name))
    else:
        r = ga10.run_job(dict(genes=g, gk=name, seed=j["seed"], task=j["task"], out=j["out"]))
    r.update(nome=j["nome"], variante=VARIANTS[j["nome"]], cicli=R.LEN[j["task"]], secs=round(time.time() - t0, 1))
    return r


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    by = {}
    for r in rows:
        by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
    print("| variante | semi | (S v2 + L)/2 | S v2 | L | MC300 | acc | wm | ritmo v2 | riposo: m | Δ | congelati | EEG | picco max |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in VARIANTS:
        rr = [by.get((n, k), {}) for k in SEEDS]
        sc = [ga10.seed_score(x) for x in rr if all(t in x for t in ga10.TASKS)]
        rest = [x["riposo"] for x in rr if "riposo" in x]
        f = lambda v, d=2: f"{np.mean(v):.{d}f}" if v else "—"
        pk = [R.peak(np.load(os.path.join(out, "tracce", fn))) for fn in os.listdir(os.path.join(out, "tracce"))
              if fn.startswith(n.replace(" ", "_") + "_s")]
        print(f"| {n} | {len(sc)} | {f([x[0] for x in sc], 3)} | {f([x[1] for x in sc])} | {f([x[2] for x in sc])} | "
              f"{f([x['base']['mc300'] for x in rr if 'base' in x], 1)} | {f([x[3]['acc400'] for x in sc])} | "
              f"{f([x[3]['wm'] for x in sc])} | {f([x[3]['ritmo'] for x in sc])} | {f([x['m'] for x in rest], 4)} | "
              f"{np.mean([x['delta'] for x in rest]) if rest else float('nan'):.1e} | {f([x['frozen'] for x in rest])} | "
              f"{f([x['eeg'] for x in rest])} | {max(pk) if pk else float('nan'):.2f} |")
        print("   per seme:", " ".join(f"s{k} {x[0]:.3f}" for k, x in zip(SEEDS, sc)))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=n, seed=k, task=t, out=OUT) for n in VARIANTS for k in SEEDS for t in TASKS if (n, k, t) not in done]
    jobs.sort(key=lambda j: -R.LEN[j["task"]])
    pool_args = {}
    if BACKEND == "jax":
        import multiprocessing as mp
        q = mp.Manager().Queue()
        for i in range(nproc): q.put(str(i))
        pool_args = dict(initializer=ga10._gpu_init, initargs=(q,))
    meta = dict(versione=ga9.versione(), backend=BACKEND, lato=LATO, hardware=ga9.hardware(nproc) if BACKEND != "jax" else "GPU",
                rete=f"baseline 6 ({R.GK_B6})")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc, **pool_args) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
