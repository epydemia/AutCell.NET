"""Esperimento 30, conferma del GA con i ritardi (prova 29) su semi nuovi e a 32³.

Uso: python conferma9.py CARTELLA_OUT [processi]   (riprende da sola; legge ga9/generazioni.jsonl)

Perché: la fitness del GA usa 2 semi (0, 1), e la prova 21 ha insegnato che un vantaggio di
0,01–0,03 su 2 semi può essere rumore. Qui tre reti del GA, una per famiglia (vedi PICK),
e due riferimenti (α 0,1–1 J2 = baseline 4, α 0,1–1 M4 J2, fragile nella prova 27) rifanno la batteria completa della prova 29 (S v2 + L) a 16³ sui semi nuovi 2–5; a 32³
(semi 0–1) la prima del GA e la baseline 4. Stessi compiti, lunghezze e punteggio di ga9.py.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
import ga9
from ga9 import TASKS, LEN, REF, fix, gkey, lunghi, ga5, eeg, versione, hardware, autcell

SEEDS16, SEEDS32 = (2, 3, 4, 5), (0, 1)


# Le reti del GA da confermare, una per famiglia (le prime 3 dell'ultima generazione sono la
# stessa famiglia J4 M5 con geni quasi identici): la migliore (memoria lunga), la migliore
# sulla memoria breve (S2 0,91) e la migliore delle equilibrate (J3 M5).
PICK = (("GA 1 lunga", "52d21b97b9"), ("GA breve", "feb3ad04b4"), ("GA equilibrata", "bfd5db0c3e"))


def nets():
    A = {}
    for l in open(os.path.join(HERE, "ga9/generazioni.jsonl")):
        for x in json.loads(l)["pop"]:
            A[x["gk"]] = x
    N = [(n, A[k]["genes"], A[k]["fitness"]) for n, k in PICK]
    N += [("α J2 (baseline 4)", fix(REF[1]), None), ("α M4 J2", fix(REF[3]), None)]
    return N


def run_job(j):
    t0 = time.time(); g, s, task, lato, out = j["genes"], j["seed"], j["task"], j["lato"], j["out"]
    ind = dict(ga9.to_ind(g), lato=lato)
    ga5.SIDE = lato                     # sempre: i processi del pool riusano il modulo
    tag = f"{j['gk']}_{lato}"
    r = dict(nome=j["nome"], gk=j["gk"], genes=g, seed=s, task=task, lato=lato)
    if task == "base":
        r.update(ga9.run_base(ind, s, out, tag))
    else:
        sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{tag}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    N = nets()
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", cicli=LEN,
                punteggio="(S v2 + L)/2 per seme", eeg_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "conferma9.jsonl")
    done = {(r["gk"], r["seed"], r["task"], r["lato"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(nome=n, genes=g, gk=gkey(g), seed=s, task=t, lato=16, out=OUT) for n, g, _ in N for s in SEEDS16 for t in TASKS]
    jobs += [dict(nome=n, genes=g, gk=gkey(g), seed=s, task=t, lato=32, out=OUT) for n, g, _ in (N[0], N[3]) for s in SEEDS32 for t in TASKS]
    jobs = [j for j in jobs if (j["gk"], j["seed"], j["task"], j["lato"]) not in done]
    jobs.sort(key=lambda j: -(j["lato"] ** 3) * LEN[j["task"]] * (26 + j["genes"]["long"]) * (1 + 0.1 * j["genes"]["jitter"]))
    print("META", json.dumps(meta, ensure_ascii=False, default=str), flush=True)
    for n, g, f in N:
        print(f"  {n}: {gkey(g)} fitness GA {f} geni {json.dumps(g)}", flush=True)
    print(f"{len(jobs)} run da fare ({len(done)} già fatti), {nproc} processi", flush=True)
    with Pool(nproc) as pool, open(path, "a") as fc:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            extra = f"S2 {r['S2']:.3f} MC300 {r['mc300']:.1f} C2 {r['c2']:.0f}" if r["task"] == "base" else ""
            print(f"[{time.strftime('%H:%M:%S')}] {r['nome']} {r['lato']}³ s{r['seed']} {r['task']} {extra} EEG {r['eeg']:.2f} {r['secs']:.0f}s",
                  flush=True)
    print("FINE", flush=True)
