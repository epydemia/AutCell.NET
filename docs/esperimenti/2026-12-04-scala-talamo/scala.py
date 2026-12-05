"""Esperimento 19, "scala": le reti migliori del GA sulle prestazioni (esp. 18) a 32³ e 48³.

Uso: python scala.py CARTELLA_OUT [processi]   (riprende da sola)

Domanda: prestazioni ed EEG sotto talamo trovati a 16³ reggono su reti più grandi?
Dall'esperimento 10 sappiamo che a 32³ il caos e il transitorio cambiano (con la membrana
l'attività si stabilizza dopo ~4.000 cicli), quindi qui i run sono più lunghi: 15.000 cicli,
compiti sugli ultimi 7.000, EEG sugli ultimi 5.000 (scarto 8.000). Per il resto le misure
sono quelle delle prove 17–18 (stessa funzione evaluate di talamo2.py): ingresso del
compito sul 20% dei neuroni, 1.000 neuroni letti, EEG v4 sull'attività media dei neuroni
senza ingresso, λ sotto carico.

Reti: la rete di riferimento (g 4 inh 0,65 α 1) e le 4 migliori dell'ultima generazione del GA
(ga7/generazioni.jsonl), saltando le quasi-copie (guadagno ± 0,15, inibizione ± 0,015, α ± 0,05).
- 32³: talamo assente (k 0), sul 50% dei neuroni (k 0,05) e su tutti (k 0,05); τ 20; semi 0–3.
- 48³: la migliore del GA e la rete di riferimento, k 0 e k 0,05 sul 50%; semi 0–3.
Il lato è anche nell'individuo (campo "lato", ignorato dalla configurazione), così chiavi e
nomi delle tracce non si confondono tra 32³ e 48³.
"""
import os, sys, json, time, random
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-talamo-2"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-ga-prestazioni"))
import talamo2
import ga5
from talamo2 import mappa, versione, hardware, C_IN
from ga7 import to_ind, gkey

talamo2.W_STEPS = 15_000      # più lungo: transitorio più lungo a 32³ e 48³
GA = os.path.join(HERE, "../2026-12-04-ga-prestazioni/ga7/generazioni.jsonl")
REF = dict(gain=4.0, inh=0.65, alpha=1.0, ratio=1.0)


def top_genes(n=4):
    last = json.loads(open(GA).read().strip().split("\n")[-1])["pop"]
    amin = lambda g: g["alpha"] * (g["ratio"] if g["ratio"] < 0.9 else 1)
    near = lambda a, b: (abs(a["gain"] - b["gain"]) < 0.15 and abs(a["inh"] - b["inh"]) < 0.015
                         and abs(a["alpha"] - b["alpha"]) < 0.05 and abs(amin(a) - amin(b)) < 0.05)
    out = []
    for x in last:                      # in ordine di fitness, saltando le quasi-copie
        if any(near(x["genes"], g) for g in [REF] + out): continue
        out.append(x["genes"])
        if len(out) == n: break
    return out


def run_job(j):
    ga5.SIDE = j["side"]
    r = talamo2.evaluate(j)
    r.update(side=j["side"], gk=j["gk"], genes=j["genes"], nome=j["nome"]); return r


def jobs_all(out):
    b = mappa.base(); J = []
    nets = [("riferimento", REF)] + [(f"GA {i + 1}", g) for i, g in enumerate(top_genes())]
    def add(side, nome, g, k, mode, seeds):
        J.extend(dict(part=f"{side}", ind=dict(to_ind(g, b), lato=side), k=k, tau=20, mode=mode, fb=0.0, sigma=1.0, seed=s, out=out,
                      side=side, gk=gkey(g), genes=g, nome=nome) for s in seeds)
    for nome, g in nets:
        add(32, nome, g, 0.0, "tutti", range(4))
        add(32, nome, g, 0.05, "frac50", range(4))
        add(32, nome, g, 0.05, "tutti", range(4))
    for nome, g in nets[:2]:
        add(48, nome, g, 0.0, "tutti", range(4))
        add(48, nome, g, 0.05, "frac50", range(4))
    return J


def jk(j): return f"{talamo2.jkey(j)}_L{j['side']}"


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", c_in=C_IN, cicli=talamo2.W_STEPS,
                fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "scala.jsonl")
    done = {(r["key"] + f"_L{r['side']}", r["seed"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = jobs_all(OUT)
    # i run a 48³ per primi (sono i più lunghi), poi gli altri in ordine casuale
    random.Random(7).shuffle(jobs); jobs.sort(key=lambda j: -j["side"])
    jobs = [j for j in jobs if (jk(j), j["seed"]) not in done]
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(run_job, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['side']}³ {r['nome']:<12} g={r['gain']:<5} inh={r['inh']:<5} "
                  f"α {r['alpha_min']:g}–{r['alpha_max']:g} k={r['k']:<4} {r['mode']:<6} s{r['seed']}: MC={r['mc']:5.2f} "
                  f"λc={r['lyap_carico']:+.3f} CV={r['cv']:.4f} EEG={r['bianco']['eeg']:.2f} (β {r['bianco']['beta'] or 0:+.2f}) "
                  f"[{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
