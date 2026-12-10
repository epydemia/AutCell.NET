"""Esperimento 43b: conferma del record di memoria breve (facilitazione k 0,69) sui semi 2–5.

Uso: GA10_LATO=16 python conferma.py CARTELLA_OUT [processi]   (Pi 4, Numba; riprende da sola)
     python conferma.py CARTELLA_OUT --tabella

Perché: nella prova 43 la STP che facilita con k 0,69 dà MC300 81,7 contro 61,1 della baseline 6,
ma su due soli semi. Lezione 4 del diario: verificare su più semi. Qui baseline 6 e k 0,69 sui semi
2–5, con la batteria v2 (senza il riposo, già misurato).
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-10-stp-compensata"))
import stp as S

S.VARS.clear()
S.VARS.update({"baseline 6": ("baseline 6", 1.0), "facilita ×0,69": ("STP facilita", 0.69)})
S.SEEDS = (2, 3, 4, 5)
TASKS = [t for t in S.TASKS if t != "riposo"]

if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        S.tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=n, seed=k, task=t, out=OUT) for n in S.VARS for k in S.SEEDS for t in TASKS if (n, k, t) not in done]
    jobs.sort(key=lambda j: -S.R.LEN[j["task"]])
    meta = dict(versione=S.ga9.versione(), backend=S.BACKEND, lato=S.LATO, hardware=S.ga9.hardware(nproc),
                rete=f"baseline 6 ({S.R.GK_B6})")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(S.run_job, jobs):
            r.update(meta)
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    S.tabella(OUT)
