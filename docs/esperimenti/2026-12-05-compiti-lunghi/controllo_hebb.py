"""Controllo dell'esperimento 20: la memoria lunga sta nei pesi (Hebb)?

Uso: python controllo_hebb.py CARTELLA_OUT [processi]

Per due reti (prestazioni, α 0,1–1), seme 0, compiti accumulo, memoria e ritmo 60:
5.000 cicli di riscaldamento senza ingresso, poi il compito con Hebb acceso ("hebb") oppure
con i pesi congelati ("congelati"). Se la memoria su centinaia di cicli sparisce con i pesi
congelati, la porta la plasticità e non l'attività.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lunghi as L


def job(j):
    t0 = time.time()
    ind = L.to_ind(L.NETS[j["nome"]], L.mappa.base())
    sc, x, extra = L.run_task(j["task"], ind, j["seed"], warmup=5000, freeze_hebb=(j["cond"] == "congelati"))
    return dict(j, **sc, **extra, eeg=L.eeg(x)["eeg"], secs=round(time.time() - t0, 1))


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    J = [dict(nome=n, task=t, seed=0, cond=c) for n in ("prestazioni", "α 0,1–1") for t in ("memoria", "accumulo", "ritmo60")
         for c in ("hebb", "congelati")]
    meta = dict(versione=L.versione(), hardware=L.hardware(nproc))
    with Pool(nproc) as pool, open(os.path.join(out, "controllo_hebb.jsonl"), "w") as f:
        for r in pool.imap_unordered(job, J):
            r.update(meta); f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n"); f.flush()
            print(r["nome"], r["task"], r["cond"], {k: r[k] for k in ("wm_acc", "acc_r2", "rhythm_R_off") if k in r}, flush=True)
    print("FINE", flush=True)
