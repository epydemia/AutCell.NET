"""Esperimento 24 (bRain, secondo passo): i ritardi di conduzione aiutano o danneggiano i
compiti? Batteria breve + lunga sulle reti con 2 livelli di vicini, con e senza ritardi.

Uso: python compiti.py CARTELLA_OUT [processi]   (riprende da sola)

Dopo la prova 23 (ritmi propri sì, EEG no) Daniele ha fissato l'ordine: le capacità sono
l'obiettivo, l'EEG un obiettivo secondario, misurato. Qui si misura la batteria della prova
21 (run accorciati: base 10.800, accumulo 20.000, memoria 40.000, ritmo P 60 13.200 cicli)
con lo stesso punteggio (S + L)/2.

Reti (16³, nessun talamo), le due di riferimento della baseline 3: "prestazioni" (g 3,88,
inh 0,62, α 1) e "α 0,1–1" (g 8, inh 0,65). Strutture: 1 livello (riferimento, c 1) e
2 livelli (K 124) con i ritardi veri ("level") e senza ("unit"); guadagno
g · √(26/K) · c con c = 1; 1,5; 2; 3 (la zona in cui nella prova 23 la rete si accende,
dove c'era il fondo a raffiche). 2 semi.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)
for d in ("2026-12-05-compiti-lunghi", "2026-12-04-talamo-2", "2026-12-04-ga-prestazioni"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import autcell
import lunghi, alfa, talamo2
from talamo2 import mappa, versione, hardware, eeg
from ga7 import to_ind, perf

_config = alfa.config


def config(ind, seed):
    cfg = _config(ind, seed)
    cfg.grid.levels = int(ind.get("levels", 1)); cfg.grid.delays = ind.get("delays", "level")
    cfg.validate()
    return cfg


alfa.config = config
TASKS = ("base", "accumulo", "memoria", "ritmo60")
LEN = {"base": 10_800, "accumulo": 20_000, "memoria": 40_000, "ritmo60": 13_200}
lunghi.length = lambda task: LEN[task]
K_OF = {1: 26, 2: 124}
NETS = {"prestazioni": dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295, ratio=1.0),
        "α 0,1–1": dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1)}
STRUCT = {"L1": (1, "level"), "L2 ritardi": (2, "level"), "L2 senza": (2, "unit")}
CS = {"L1": (1.0,), "L2 ritardi": (1.0, 1.5, 2.0, 3.0), "L2 senza": (1.0, 1.5, 2.0, 3.0)}
SEEDS = (0, 1)


def make_ind(nome, st, c):
    L, dl = STRUCT[st]; g = dict(NETS[nome]); g["gain"] = g["gain"] * np.sqrt(26 / K_OF[L]) * c
    return dict(to_ind(g, mappa.base()), levels=L, delays=dl)


def run_job(j):
    t0 = time.time(); nome, st, c, s, task, out = j["nome"], j["struct"], j["c"], j["seed"], j["task"], j["out"]
    ind = make_ind(nome, st, c)
    r = dict(nome=nome, struct=st, c=c, seed=s, task=task, gain=ind["gain"], levels=ind["levels"], delays=ind["delays"])
    if task == "base":
        od = os.path.join(out, "base", j["key"]); os.makedirs(os.path.join(od, "tracce"), exist_ok=True)
        b = talamo2.evaluate(dict(part="base", ind=ind, k=0.0, tau=20, mode="tutti", fb=0.0, sigma=1.0, seed=s, out=od))
        r.update({k: b[k] for k in ("mc", "qc", "xc", "narma", "lyap_carico", "bianco", "cv", "act")}, eeg=b["bianco"]["eeg"])
    else:
        sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{j['key']}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(key=j["key"], cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def jobs_all(out):
    J = [dict(nome=n, struct=st, c=c, seed=s, task=t, out=out, key=f"{n}_{st}_c{c}_s{s}_{t}".replace(" ", "_").replace(",", ""))
         for st in STRUCT for n in NETS for c in CS[st] for s in SEEDS for t in TASKS]
    return sorted(J, key=lambda j: -LEN[j["task"]] * K_OF[STRUCT[j["struct"]][0]])


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="(S+L)/2; eegscore4.py solo misura")
    path = os.path.join(OUT, "compiti.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = [j for j in jobs_all(OUT) if j["key"] not in done]
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(run_job, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            m = (f"MC {r['mc']:.1f} λ {r['lyap_carico']:+.3f}" if r["task"] == "base" else
                 f"wm 400–700 {r['wm_acc_bins']['400-700']:.2f}" if r["task"] == "memoria" else
                 f"acc W400 {r['acc_r2'][400]:.2f}" if r["task"] == "accumulo" else f"R_off {r['rhythm_R_off']:.2f}")
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['struct']} c{r['c']} s{r['seed']} {r['task']}: {m} "
                  f"EEG {r['eeg']:.2f} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
