"""Con la membrana serve più guadagno? Reti A e B a α 0,5 e 0,2 con guadagno ×2 e ×4."""
import os, sys, json
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from alpha_test import run
if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    best = json.load(open(os.path.join(HERE, "ga3/migliori.json")))
    A, B = best[0]["ind"], best[1]["ind"]
    jobs = []
    for a in (0.5, 0.2):
        for k in (2, 4):
            jobs.append((f"A_g{A['gain']*k:.1f}", dict(A, gain=A["gain"] * k), a, out))
            jobs.append((f"B_g{B['gain']*k:.1f}", dict(B, gain=B["gain"] * k), a, out))
    with Pool(4) as p, open(os.path.join(out, "risultati.jsonl"), "a") as f:
        for r in p.imap_unordered(run, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            print(f"RIS {r['rete']:<9} α={r['alpha']:<4} fit={r['fitness']:.3f} eeg={r['eeg']:.3f} λ={r['lyap']:+.3f} "
                  f"β={r.get('beta', float('nan')):+.2f} picco={r.get('peak', float('nan')):.2f}@{r.get('fpeak', float('nan')):.3f} "
                  f"H={r.get('entropy', float('nan')):.2f} burst={r.get('burst', float('nan')):.2f} hf={r.get('hf', float('nan')):.2f} cv={r.get('cv', float('nan')):.3f}", flush=True)
    print("FINE", flush=True)
