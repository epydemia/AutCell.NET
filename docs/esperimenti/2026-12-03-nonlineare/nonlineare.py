"""Compiti non lineari (capacità quadratica e incrociata, NARMA-10, XOR ritardato) sulle
stesse 12 reti dell'esperimento sulla memoria. Domanda: con un compito non lineare il
massimo si sposta verso il caos?

Uso: python nonlineare.py [OUT]   (dal venv del repo; Numba, 4 processi × 1 thread)
λ: si riusano i valori dell'esperimento sulla memoria (stesse reti, stessi semi, stesso
modello: tra 920830f e questa versione cambia solo l'analisi).
"""
import os, sys, json, time
os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(HERE, "../2026-12-03-memoria"))
from autcell.analysis import nonlinear_tasks
from memoria import NETS, SEEDS, GAINS_C, WARMUP, STEPS, WASHOUT, config, info


def job(args):
    name, seed, c = args
    fam, gain, alpha = NETS[name]
    t0 = time.time()
    r = nonlinear_tasks(config(fam, gain, alpha, seed), steps=STEPS, washout=WASHOUT, amplitude=c * gain,
                        warmup=WARMUP, max_delay=50, nl_delay=20, xor_delay=10)
    return dict(rete=name, seed=seed, c=c, gain=gain, alpha=alpha, **r, secs=round(time.time() - t0, 1))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else HERE
    meta = info(); print(json.dumps(meta), flush=True)
    jobs = [(n, s, c) for c in GAINS_C for n in NETS for s in SEEDS]
    with Pool(4) as p, open(os.path.join(out, "risultati.jsonl"), "a") as f:
        for r in p.imap_unordered(job, jobs):
            r.update(meta); f.write(json.dumps(r) + "\n"); f.flush()
            print(f"{r['rete']:<28} seme {r['seed']} c={r['c']}: MC={r['mc']:5.2f} QC={r['qc']:5.2f} "
                  f"XC={r['xc']:5.2f} NARMA={r['narma_nrmse']:.3f} XOR={r['xor_cap']:5.2f} "
                  f"acc(1)={r['xor_acc'][1]:.2f} ({r['secs']:.0f}s)", flush=True)
    print("FINE", flush=True)
