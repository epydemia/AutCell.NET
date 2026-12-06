"""Baseline 3: lo stato dopo gli esperimenti 20–22, prima dei ritardi di bRain.

Uso: python baseline3.py CARTELLA_OUT [processi]   (riprende da sola)

Misura con la batteria completa della prova 20 (stessa funzione ``lunghi.evaluate``: compiti
brevi, accumulo, memoria di lavoro, ritmo a P 20/60/200, contesto; run lunghi):
- 16³, 4 semi: le due ricette nuove della prova 22, "prestazioni η 0,5" (soglia più lenta)
  e "GA8 λ 1-20" (soglia che dimentica in 20 cicli, memoria nei pesi di Hebb). Le altre reti
  di riferimento sono già misurate così nelle prove 20 e 21;
- 32³, 2 semi: la rete di riferimento α 0,1–1 (la migliore in media nelle prove 20–21).
I parametri della soglia η e λ e il lato passano attraverso l'individuo.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(HERE, "../2026-12-05-compiti-lunghi"))
import autcell
import lunghi, alfa, ga5
from lunghi import versione, hardware, TASKS, length

_config, _to_ind = alfa.config, lunghi.to_ind


def config(ind, seed):
    cfg = _config(ind, seed)
    cfg.neuron.threshold_rate = float(ind.get("th_rate", 1.0))
    cfg.neuron.threshold_leak = float(ind.get("th_leak", 0.0))
    cfg.validate()
    return cfg


def to_ind(g, b):
    return dict(_to_ind(g, b), th_rate=g.get("th_rate", 1.0), th_leak=g.get("th_leak", 0.0), lato=g.get("lato", 16))


alfa.config = config
lunghi.to_ind = to_ind

PRE = dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295, ratio=1.0)
GA8 = dict(gain=8.167209339163858, inh=0.5946371827003588, alpha=1.0, ratio=0.07400828044922853)
NUOVE = {
    "prestazioni η 0,5": dict(PRE, th_rate=0.5),
    "GA8 λ 1-20": dict(GA8, th_leak=1 / 20),
    "α 0,1–1 32³": dict(lunghi.NETS["α 0,1–1"], lato=32),
}
SEMI = {"α 0,1–1 32³": (0, 1)}
lunghi.NETS.clear(); lunghi.NETS.update(NUOVE)


def evaluate(j):
    ga5.SIDE = NUOVE[j["nome"]].get("lato", 16)
    r = lunghi.evaluate(j)
    r.update(lato=ga5.SIDE, pacchetto=os.path.dirname(autcell.__file__))
    return r


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "lunghi.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = [j for j in lunghi.jobs_all(OUT) if j["seed"] in SEMI.get(j["nome"], (0, 1, 2, 3)) and j["key"] not in done]
    jobs.sort(key=lambda j: -length(j["task"]) * (8 if "32³" in j["nome"] else 1))     # prima i più lunghi
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['task']} s{r['seed']} "
                  f"EEG={r['eeg']:.2f} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
