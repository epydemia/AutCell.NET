"""Esperimento 56, parte 2: quanto può essere piccola l'espansione? XOR con 250 e 500 unità.

Riusa `../2026-12-12-espansione/espansione.py` (prova 53) aggiungendo due configurazioni; stessi
semi e stesso banco, quindi si confronta direttamente con N 1000 f 0.20 K 32 della prova 53.

Uso: python dimensione.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python dimensione.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-12-espansione"))
import espansione as esp

NUOVE = {f"N {n} f 0.20 K 32": dict(n=n, f=0.2, k=32, comune=False) for n in (250, 500)}
esp.CONF.update(NUOVE)

if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        esp.tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "espansione.jsonl")
    fatti = {(r["conf"], r["regola"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(conf=c, regola="XOR", cubo=k, uscita=u, stati=ST) for c, k, u in
            itertools.product(NUOVE, cubi, esp.SEMI_USCITA) if (c, "XOR", k, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(esp.gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['conf']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  f"90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f}, d′ {r['dprime_xor']} ({r['secs']:.0f} s)", flush=True)
    esp.tabella(OUT)
