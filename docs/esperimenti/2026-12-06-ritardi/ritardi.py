"""Esperimento 23, "ritardi" (bRain, primo passo): i ritardi di conduzione fanno nascere
ritmi propri della rete?

Uso: python ritardi.py velocita                    (misura la velocità per livello)
     python ritardi.py CARTELLA_OUT [processi]      (riprende da sola)

Il modello ha da sempre i ritardi assonali (``docs/model.md`` §2: un ciclo per livello),
ma tutti gli esperimenti usavano ``grid.levels = 1``, cioè un ritardo di 1 ciclo per tutte
le sinapsi. Qui si allarga l'intorno a 2 e 3 livelli (124 e 342 vicini), con i ritardi veri
("level") e, per controllo, con lo stesso numero di sinapsi ma ritardo 1 per tutte ("unit",
opzione nuova ``grid.delays``). Così l'effetto dei ritardi si separa da quello di un
intorno più grande.

Reti (16³, nessun talamo): le due ricette di riferimento, "prestazioni" (g 3,88, inh 0,62,
α 1) e la migliore della prova 21 (g 8,17, inh 0,59, α 0,074–1). Il guadagno va
ricalibrato perché l'ingresso netto somma su tutti i vicini: g · √(26/K) · c, con
c = 0,5, 1, 2, 4, 8 (anche a 1 livello, come controllo; 4 e 8 aggiunti durante la notte
perché a 2 livelli fino a c 2 le reti erano tutte congelate a riposo). 4 semi; a 3 livelli
2 semi e solo c 2, 4, 8, perché costano 10 volte di più (73 ms/ciclo contro 7).

Per ogni rete:
- "riposo": 8.000 cicli senza ingresso (3.000 scartati): EEG v4 dell'attività media,
  frequenza e altezza del picco, indice di sincronia χ² (varianza della media / media
  delle varianze dei singoli neuroni, su 500 neuroni: 0 = asincrona, 1 = tutti insieme);
- "base": MC, QC, XC, NARMA-10, λ sotto carico, EEG sotto carico (come le prove 17–22),
  e il CV dell'attività media sotto carico.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)                                       # il pacchetto di questo branch
for d in ("2026-12-04-talamo-2", "2026-12-04-ga-prestazioni"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import autcell
import talamo2, alfa
from talamo2 import mappa, versione, hardware, eeg, Simulation
from ga7 import to_ind

_config = alfa.config
K_OF = {1: 26, 2: 124, 3: 342}


def config(ind, seed):
    cfg = _config(ind, seed)
    cfg.grid.levels = int(ind.get("levels", 1)); cfg.grid.delays = ind.get("delays", "level")
    cfg.validate()
    return cfg


alfa.config = config

NETS = {"prestazioni": dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295, ratio=1.0),
        "GA8 migliore": dict(gain=8.167209339163858, inh=0.5946371827003588, alpha=1.0, ratio=0.07400828044922853)}
STRUCT = {"L1": (1, "level"), "L2 ritardi": (2, "level"), "L2 senza": (2, "unit"),
          "L3 ritardi": (3, "level"), "L3 senza": (3, "unit")}
CS = (0.5, 1.0, 2.0, 4.0, 8.0)
CS_L3 = (2.0, 4.0, 8.0)          # a 2 livelli c ≤ 1 è sempre congelata a riposo: a 3 si salta
SEEDS = (0, 1, 2, 3)
REST, SKIP, N_SYNC = 8000, 3000, 500


def make_ind(nome, struct, c):
    L, dl = STRUCT[struct]; g = dict(NETS[nome]); g["gain"] = g["gain"] * np.sqrt(26 / K_OF[L]) * c
    return dict(to_ind(g, mappa.base()), levels=L, delays=dl), g["gain"]


def chi2(X):
    """Indice di sincronia (Golomb): var(media sui neuroni) / media(var dei singoli)."""
    v = X.var(axis=0).mean()
    return float(X.mean(axis=1).var() / v) if v > 1e-12 else 0.0


def riposo(ind, seed):
    sim = Simulation(config(ind, seed)); n = sim.state.alive.size
    pick = np.random.default_rng(1).permutation(n)[:N_SYNC]
    act = np.empty(REST, np.float32); X = np.empty((REST - SKIP, N_SYNC), np.float32)
    for t in range(REST):
        sim.step(); a = sim.state.last_activity.reshape(-1); act[t] = a.mean()
        if t >= SKIP: X[t - SKIP] = a[pick]
    x = act[SKIP:].astype(float); w = act[-500:]
    frozen = bool(w.mean() < 1e-3 or w.std() / max(w.mean(), 1e-9) < 1e-4)
    e = dict(eeg=0.0, motivo="congelata") if frozen else eeg(x)
    # in una rete congelata le varianze sono rumore numerico e χ² non ha senso
    return dict(riposo=e, chi2_riposo=None if frozen else chi2(X), act_riposo=float(x.mean()), congelata=frozen), x


def evaluate(j):
    t0 = time.time(); nome, st, c, seed, out = j["nome"], j["struct"], j["c"], j["seed"], j["out"]
    ind, gain = make_ind(nome, st, c)
    r = dict(nome=nome, struct=st, levels=ind["levels"], delays=ind["delays"], c=c, gain=gain, seed=seed, K=K_OF[ind["levels"]])
    rr, x = riposo(ind, seed); r.update(rr)
    np.save(os.path.join(out, "tracce", f"{j['key']}_riposo.npy"), x.astype(np.float32))
    od = os.path.join(out, "base", j["key"]); os.makedirs(os.path.join(od, "tracce"), exist_ok=True)
    b = talamo2.evaluate(dict(part="base", ind=ind, k=0.0, tau=20, mode="tutti", fb=0.0, sigma=1.0, seed=seed, out=od))
    r.update({k: b[k] for k in ("mc", "qc", "xc", "narma", "lyap_carico", "cv", "act")}, carico=b["bianco"], eeg=b["bianco"]["eeg"])
    r.update(key=j["key"], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def jobs_all(out):
    J = [dict(nome=n, struct=s, c=c, seed=sd, out=out, key=f"{n}_{s}_c{c}_s{sd}".replace(" ", "_"))
         for s in STRUCT for n in NETS for c in (CS_L3 if s.startswith("L3") else CS)
         for sd in (SEEDS if not s.startswith("L3") else SEEDS[:2])]
    order = {s: i for i, s in enumerate(STRUCT)}
    return sorted(J, key=lambda j: (order[j["struct"]], j["seed"]))     # prima 1 e 2 livelli, poi 3


def velocita():
    for L in (1, 2, 3):
        ind, _ = make_ind("prestazioni", "L1" if L == 1 else f"L{L} ritardi", 1.0)
        sim = Simulation(config(ind, 0)); sim.step()                   # compilazione
        t = time.time(); [sim.step() for _ in range(300)]
        print(f"{L} livelli (K {K_OF[L]}): {(time.time() - t) / 300 * 1000:.1f} ms/ciclo", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "velocita":
        velocita(); sys.exit()
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "ritardi.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = [j for j in jobs_all(OUT) if j["key"] not in done]
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            rp = r["riposo"]
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['struct']} c{r['c']} s{r['seed']}: "
                  f"riposo EEG {rp['eeg']:.2f} picco {rp.get('fpeak') or 0:.3f} χ² {r['chi2_riposo'] if r['chi2_riposo'] is None else round(r['chi2_riposo'], 3)} | MC {r['mc']:.1f} "
                  f"λ {r['lyap_carico']:+.3f} EEG carico {r['eeg']:.2f} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
