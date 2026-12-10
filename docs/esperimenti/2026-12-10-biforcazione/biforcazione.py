"""Esperimento 43, "biforcazione": la STP che facilita fra k 0,66 (rete ferma) e k 0,80 (oscillazione
propria), a passi fini.

Uso: GA10_LATO=16 python biforcazione.py CARTELLA_OUT [processi]   (Pi 4, Numba; riprende da sola)
     python biforcazione.py CARTELLA_OUT --tabella

Perché: nella prova 41, con la facilitazione e il guadagno ricorrente × k, la rete a riposo è ferma
con k 0,66 e oscilla da sola (quasi periodica, EEG 0,19) con k 0,80, ma lì ignora l'ingresso. Qui si
cerca dove cade la biforcazione e se, appena sopra, esiste un ritmo proprio debole che lascia
intatta la memoria. Stesso meccanismo di compensazione della prova 41 (stp.py).
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-10-stp-compensata"))
import stp as S

S.VARS.clear()
S.VARS.update({f"facilita ×{k:.2f}".replace(".", ","): ("STP facilita", k) for k in (0.69, 0.72, 0.75, 0.78)})

if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        S.tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=n, seed=k, task=t, out=OUT) for n in S.VARS for k in S.SEEDS for t in S.TASKS if (n, k, t) not in done]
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
