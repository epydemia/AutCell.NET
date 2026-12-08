"""Esperimento 32, "moduli e scala": seguito della prova 31 (due popolazioni).

Uso: python scala.py CARTELLA_OUT [processi]   (riprende da sola)

Perché: nella prova 31 i moduli 50/50 (due metà del cubo) hanno la media più alta (0,856) e
la mista 25% il seme peggiore più alto (0,825). Qui:
- a 16³, semi 0–5, i moduli con il 25% e il 75% di neuroni veloci (una lastra di 4 o 12
  piani su 16), per avere la curva dei moduli come quella delle miste;
- a 32³, semi 0–1, i moduli 50 e la mista 25, da confrontare con la rete lunga pura (0,818)
  e la baseline 4 (0,789) della prova 30, che hanno gli stessi semi e la stessa batteria.
Costruzione delle reti identica alla prova 31 (``popolazioni.Mista``).
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-08-due-popolazioni"))
import popolazioni as P           # applica anche Mista a ga9 e lunghi
from popolazioni import ga9, TASKS, LEN, lunghi, ga5, eeg, versione, hardware, autcell

VARIANTS = {"moduli 25": ("moduli", 0.25), "moduli 75": ("moduli", 0.75), "moduli 50": ("moduli", 0.5), "mista 25": ("mista", 0.25)}
PLAN = [("moduli 25", 16, s) for s in range(6)] + [("moduli 75", 16, s) for s in range(6)] \
    + [(n, 32, s) for n in ("moduli 50", "mista 25") for s in (0, 1)]


def run_job(j):
    t0 = time.time(); s, task, lato, out = j["seed"], j["task"], j["lato"], j["out"]
    P.SPEC = VARIANTS[j["nome"]]; ga5.SIDE = lato
    ind = dict(ga9.to_ind(P.SLOW), lato=lato)
    tag = f"{j['nome'].replace(' ', '')}_{lato}"
    r = dict(nome=j["nome"], spec=P.SPEC, seed=s, task=task, lato=lato)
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
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", cicli=LEN,
                veloce=dict(gk=P.GK_FAST, geni=P.FAST), lenta=dict(gk=P.GK_SLOW, geni=P.SLOW),
                punteggio="(S v2 + L)/2 per seme", eeg_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "scala.jsonl")
    done = {(r["nome"], r["lato"], r["seed"], r["task"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(nome=n, lato=l, seed=s, task=t, out=OUT) for n, l, s in PLAN for t in TASKS]
    jobs = [j for j in jobs if (j["nome"], j["lato"], j["seed"], j["task"]) not in done]
    jobs.sort(key=lambda j: -(j["lato"] ** 3) * LEN[j["task"]])
    print("META", json.dumps(meta, ensure_ascii=False, default=str), flush=True)
    print(f"{len(jobs)} run da fare ({len(done)} già fatti), {nproc} processi", flush=True)
    with Pool(nproc) as pool, open(path, "a") as fc:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            extra = f"S2 {r['S2']:.3f} MC300 {r['mc300']:.1f} C2 {r['c2']:.0f}" if r["task"] == "base" else ""
            if r["task"] == "ritmo60": extra = f"R_off {r['rhythm_R_off']:.3f}"
            print(f"[{time.strftime('%H:%M:%S')}] {r['nome']} {r['lato']}³ s{r['seed']} {r['task']} {extra} EEG {r['eeg']:.2f} {r['secs']:.0f}s", flush=True)
    print("FINE", flush=True)
