"""Verifica delle migliori reti del giro 5 con semi mai visti dal GA (default 4–7).

Uso: python verifica.py CARTELLA_GA [n_migliori] [semi...]
Stessa valutazione di ga5.py (32³, 10.000 cicli, Numba, fitness v4 × cancello sul caos).
Risultati in CARTELLA_GA/verifica.jsonl (con versione e hardware), tracce in tracce/.
"""
import os, sys, json
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
from multiprocessing import Pool
import ga5

if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    semi = [int(s) for s in sys.argv[3:]] or [4, 5, 6, 7]
    best = json.load(open(os.path.join(out, "migliori.json")))
    seen, inds = set(), []
    for r in best:
        if r["key"] not in seen: seen.add(r["key"]); inds.append(r)
    inds = inds[:n]
    meta = dict(versione=ga5.versione(), hardware=ga5.hardware(8), fitness_fn="eegscore4.py", backend="numba",
                lato=ga5.SIDE, cicli=ga5.STEPS, scarto=ga5.SKIP)
    jobs = [(r["ind"], s, out, ga5.STEPS, ga5.SKIP) for r in inds for s in semi]
    with Pool(8) as p, open(os.path.join(out, "verifica.jsonl"), "a") as f:
        for r in p.imap_unordered(ga5.evaluate, jobs):
            r.update(meta); f.write(json.dumps(r) + "\n"); f.flush()
            print(f"VER {r['key']} seme {r['seed']}: fit={r['fit']:.3f} eeg={r.get('eeg', 0):.3f} "
                  f"λ={r.get('lyap', float('nan')):+.3f} β={r.get('beta', float('nan')):.2f} "
                  f"βb={r.get('beta_low', float('nan')):.2f} {r.get('motivo', '')}", flush=True)
    print("FINE", flush=True)
