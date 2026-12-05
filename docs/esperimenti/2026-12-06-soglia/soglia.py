"""Esperimento 22, "soglia": la soglia adattiva è la **causa** della memoria lunga?

Uso: python soglia.py CARTELLA_OUT [processi]   (riprende da sola)

La prova 20 ha mostrato che la soglia θ **contiene** la memoria lunga (un lettore sulla
sola θ ne sa quanto uno sull'attività). Qui la si manipola. Due parametri nuovi del modello
(``docs/model.md`` §3.3), con default che lasciano tutto identico:
- ``neuron.threshold_leak`` λ: una perdita che riporta log θ verso log θ0, così la soglia
  dimentica in ~1/λ cicli;
- ``neuron.threshold_rate`` η: la velocità dell'integratore (1 = originale).

Previsione, se la memoria lunga sta in θ: con 1/λ sotto la scala dei compiti (centinaia di
cicli) la memoria a 200–700 cicli crolla, mentre la memoria breve (MC) resta.

Reti (16³, nessun talamo): "prestazioni" (g 3,88, inh 0,62, α 1) e la migliore della prova
21 (g 8,17, inh 0,59, α 0,074–1). Condizioni: λ = 0, 1/2000, 1/500, 1/100, 1/20 con η 1, e
η = 0,5, 2 con λ 0. Compiti per condizione e seme (4 semi):
- "base": MC, QC, XC, NARMA-10, λ sotto carico, EEG (come le prove 17–21);
- "memoria": 4 simboli ogni 300–700 cicli con distrattore, 40.000 cicli; due lettori
  uguali, uno sull'attività e uno sulla sola soglia θ degli stessi 500 neuroni; controllo
  del caso con gli stati spostati;
- "accumulo": clic, 20.000 cicli, r² della differenza su W 25–800.
Si registrano anche il regime (λ di Lyapunov sotto carico dal compito base, attività media,
frazione di neuroni congelati) e la soglia media, perché cambiare la soglia può cambiare il
regime della rete (la lezione del test "soglia bloccata" della prova 20).
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)                                       # il pacchetto di questo branch
for d in ("2026-12-05-compiti-lunghi", "2026-12-04-talamo-2", "2026-12-04-ga-prestazioni"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import autcell
import talamo2, alfa, lunghi
from talamo2 import mappa, versione, hardware, eeg, C_IN, Simulation
from ga7 import to_ind
from autcell.analysis import long_tasks as LT

_config = alfa.config


def config(ind, seed):
    """La configurazione di sempre, più η e λ della soglia presi dall'individuo."""
    cfg = _config(ind, seed)
    cfg.neuron.threshold_rate = float(ind.get("th_rate", 1.0))
    cfg.neuron.threshold_leak = float(ind.get("th_leak", 0.0))
    cfg.validate()
    return cfg


alfa.config = config                                           # usata da talamo2 e da lunghi.run_task

NETS = {"prestazioni": dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295, ratio=1.0),
        "GA8 migliore": dict(gain=8.167209339163858, inh=0.5946371827003588, alpha=1.0, ratio=0.07400828044922853)}
CONDS = {"orig": (1.0, 0.0), "λ1/2000": (1.0, 1 / 2000), "λ1/500": (1.0, 1 / 500), "λ1/100": (1.0, 1 / 100),
         "λ1/20": (1.0, 1 / 20), "η0.5": (0.5, 0.0), "η2": (2.0, 0.0)}
SEEDS = (0, 1, 2, 3)
TASKS = ("base", "memoria", "accumulo")
LEN = {"base": 10_800, "memoria": 40_000, "accumulo": 20_000}
T0, N_READ, EV = 2000, 500, 0.5
lunghi.length = lambda task: LEN[task]


def memoria(ind, seed):
    """Memoria di lavoro con due lettori: attività e sola soglia θ degli stessi neuroni."""
    sim = Simulation(config(ind, seed)); g = ind["gain"]; T = LEN["memoria"]
    rng = np.random.default_rng(seed + 1000 + lunghi.TASKS.index("memoria"))
    white = rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    Uc, label, since = LT.cues(T, rng); U = np.concatenate([white, Uc], 1)
    masks = LT.channel_masks(sim.topo.shape, (0.2, .05, .05, .05, .05), 0, signed=(True,) + (False,) * 4)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:N_READ]
    M = np.stack([m.reshape(-1) for m in masks]); a = np.asarray((C_IN * g,) + (EV * g,) * 4, np.float32)
    Y = np.empty((T, N_READ), np.float32); TH = np.empty((T, N_READ), np.float32); mq = np.empty(T, np.float32)
    for t in range(T):
        sim.ext = ((U[t] * a) @ M).reshape(sim.topo.shape); sim.step()
        act = sim.state.last_activity.reshape(-1)
        Y[t] = act[pick]; TH[t] = sim.state.theta.reshape(-1)[pick]; mq[t] = act[quiet].mean()
    sim.ext = None
    att = LT.score_working_memory(Y, label, since, T0)
    soglia = LT.score_working_memory(np.log(np.maximum(TH, 1e-6)), label, since, T0)
    ctrl = LT.score_working_memory(np.roll(Y, T // 2, axis=0), label, since, T0)
    x = mq[-5000:].astype(float)
    return dict(attivita=att, soglia=soglia, controllo=ctrl, eeg=eeg(x)["eeg"], act=float(x.mean()),
                frozen=float((Y[T0:].std(axis=0) < 1e-6).mean()), theta_media=float(TH[T0:].mean()),
                theta_cv=float(TH[T0:].std(axis=0).mean() / max(TH[T0:].mean(), 1e-12)))


def evaluate(j):
    t0 = time.time(); nome, cond, task, seed, out = j["nome"], j["cond"], j["task"], j["seed"], j["out"]
    eta, lam = CONDS[cond]
    ind = dict(to_ind(NETS[nome], mappa.base()), th_rate=eta, th_leak=lam)
    r = dict(nome=nome, cond=cond, eta=eta, leak=lam, task=task, seed=seed, genes=NETS[nome])
    if task == "base":
        od = os.path.join(out, "base", j["key"]); os.makedirs(os.path.join(od, "tracce"), exist_ok=True)
        b = talamo2.evaluate(dict(part="base", ind=ind, k=0.0, tau=20, mode="tutti", fb=0.0, sigma=1.0, seed=seed, out=od))
        r.update({k: b[k] for k in ("mc", "qc", "xc", "narma", "lyap_carico", "cv", "act")}, eeg=b["bianco"]["eeg"])
    elif task == "memoria":
        r.update(memoria(ind, seed))
    else:
        sc, x, extra = lunghi.run_task("accumulo", ind, seed)
        r.update(sc, **extra, eeg=eeg(x)["eeg"], act=float(x.mean()))
    r.update(key=j["key"], cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def jobs_all(out):
    return [dict(nome=n, cond=c, task=t, seed=s, out=out, key=f"{n}_{c}_{t}_s{s}".replace(" ", "_").replace("/", "-"))
            for n in NETS for c in CONDS for t in TASKS for s in SEEDS]


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "soglia.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = sorted([j for j in jobs_all(OUT) if j["key"] not in done], key=lambda j: -LEN[j["task"]])
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            if r["task"] == "memoria":
                m = f"wm att {r['attivita']['wm_acc_bins']['400-700']:.2f} θ {r['soglia']['wm_acc_bins']['400-700']:.2f}"
            elif r["task"] == "base":
                m = f"MC {r['mc']:.1f} λ {r['lyap_carico']:+.3f}"
            else:
                m = f"acc r² W400 {r['acc_r2'][400]:.2f}"
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['cond']} {r['task']} s{r['seed']}: {m} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
