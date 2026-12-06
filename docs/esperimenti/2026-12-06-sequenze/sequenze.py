"""Esperimento 25 (bRain, terzo passo): sequenze. La rete ricorda l'ordine, non solo i simboli?

Uso: python sequenze.py CARTELLA_OUT [processi]   (riprende da sola)

Il punto 5 della proposta bRain del 2017 chiedeva ai ritardi di servire a riconoscere e
riprodurre sequenze. Prima di aggiungere connessioni lontane con ritardo (la prova 24 ha
mostrato che un intorno denso più grande peggiora i compiti) serve il riferimento: che cosa
sanno fare sulle sequenze le reti di 1 livello della baseline 3.

Compiti (``autcell/analysis/long_tasks.py``), 60.000 cicli, primi 5.000 scartati:
- "ordine10" e "ordine40": i 4 simboli arrivano ogni volta tutti, in ordine casuale, uno
  ogni 10 o 40 cicli (5 cicli ciascuno), poi 150–300 cicli di pausa; il lettore deve dire
  il simbolo in ogni posizione durante la pausa (0,25 = caso). Conta solo l'ordine;
- "secondo30" e "secondo100": A B A C ripetuta, un simbolo ogni 30 ± 10 o 100 ± 33 cicli;
  il lettore prevede il successivo. Dopo una A serve ricordare il simbolo prima, cioè
  60–130 o 200–430 cicli indietro (0,5 = caso).
Ingressi come la memoria di lavoro della prova 20: rumore bianco (distrattore) sul 20% dei
neuroni con ampiezza 0,3·g, simboli sul 5% ciascuno con ampiezza 0,5·g. Lettore ridge su 500
neuroni senza ingresso, primo 70% per allenare. Controllo del caso: stessi stati spostati di
mezzo run. EEG v4 solo misura.

Reti (1 livello, nessun talamo): le cinque di riferimento della baseline 3 a 16³ (4 semi) e
α 0,1–1 a 32³ (2 semi).
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)
for d in ("2026-12-05-compiti-lunghi", "2026-12-04-talamo-2", "2026-12-04-ga-prestazioni", "2026-12-03-ga-robusta"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import autcell
import talamo2  # aggiunge ai percorsi alfa e ga5
import alfa, ga5
from talamo2 import mappa, versione, hardware, eeg, C_IN, Simulation
from ga7 import to_ind as _to_ind
from autcell.analysis import long_tasks as LT

_config = alfa.config


def config(ind, seed):
    cfg = _config(ind, seed)
    cfg.neuron.threshold_rate = float(ind.get("th_rate", 1.0))
    cfg.neuron.threshold_leak = float(ind.get("th_leak", 0.0))
    cfg.validate()
    return cfg


def to_ind(g):
    return dict(_to_ind(g, mappa.base()), th_rate=g.get("th_rate", 1.0), th_leak=g.get("th_leak", 0.0))


PRE = dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295, ratio=1.0)
GA8 = dict(gain=8.167209339163858, inh=0.5946371827003588, alpha=1.0, ratio=0.07400828044922853)
ALFA = dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1)
NETS = {
    "prestazioni": PRE,
    "prestazioni α 0,91": dict(PRE, alpha=0.9140346096534968),
    "prestazioni η 0,5": dict(PRE, th_rate=0.5),
    "GA8 migliore": GA8,
    "α 0,1–1": ALFA,
    "α 0,1–1 32³": dict(ALFA, lato=32),
}
SEEDS = {n: (0, 1, 2, 3) for n in NETS} | {"α 0,1–1 32³": (0, 1)}
TASKS = ("ordine10", "ordine40", "secondo30", "secondo100")
T = int(os.environ.get("SEQ_T", 60_000))
T0, N_READ, EEG_N, EV = int(os.environ.get("SEQ_T0", 5000)), 500, 5000, 0.5


def run_task(task, g, seed):
    ga5.SIDE = g.get("lato", 16)
    ind = to_ind(g)
    sim = Simulation(config(ind, seed)); shape = sim.topo.shape; gain = ind["gain"]
    rng = np.random.default_rng(seed + 2000 + TASKS.index(task))
    if task.startswith("ordine"):
        Us, order, part, since = LT.sequence_order(T, rng, step=int(task[6:]))
        n_sym = 4
    else:
        step = int(task[7:])
        Us, nxt, cur, since, amb = LT.second_order(T, rng, step=step, jitter=step // 3)
        n_sym = 3
    U = np.concatenate([rng.uniform(-1, 1, (T, 1)).astype(np.float32), Us], axis=1)
    fr, sg = (0.2,) + (0.05,) * n_sym, (True,) + (False,) * n_sym
    amps = (C_IN * gain,) + (EV * gain,) * n_sym
    masks = LT.channel_masks(shape, fr, 0, signed=sg)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:N_READ]
    states, mq = LT.drive_channels(sim, U, masks, amps, pick, quiet)

    def score(S):
        if task.startswith("ordine"):
            return LT.score_sequence_order(S, order, part, since, T0)
        return LT.score_second_order(S, nxt, since, amb, T0)
    sc = score(states)
    sc["controllo"] = score(np.roll(states, T // 2, axis=0))
    x = mq[-EEG_N:].astype(float)
    extra = dict(alive=float(sim.state.alive.mean()), frozen=float((states[T0:].std(axis=0) < 1e-6).mean()))
    return sc, x, extra


def evaluate(j):
    t0 = time.time(); nome, task, seed, out = j["nome"], j["task"], j["seed"], j["out"]
    g = NETS[nome]
    r = dict(nome=nome, task=task, seed=seed, genes=g, lato=g.get("lato", 16))
    sc, x, extra = run_task(task, g, seed)
    np.save(os.path.join(out, "tracce", f"{j['key']}.npy"), x.astype(np.float32))
    e = eeg(x)
    r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(key=j["key"], cicli=T, scarto=T0, secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def jobs_all(out):
    return [dict(nome=n, task=t, seed=s, out=out, key=f"{n}_{t}_s{s}".replace(" ", "_").replace(",", "").replace("³", "3"))
            for n in NETS for t in TASKS for s in SEEDS[n]]


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="nessuna; eegscore4.py solo misura")
    path = os.path.join(OUT, "sequenze.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = [j for j in jobs_all(OUT) if j["key"] not in done]
    jobs.sort(key=lambda j: -(8 if "32³" in j["nome"] else 1))     # prima le reti grandi
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            m = (f"ordine {r['ord_acc']:.2f} (pos {' '.join(f'{v:.2f}' for v in r['ord_acc_pos'])}) caso {r['controllo']['ord_acc']:.2f}"
                 if "ord_acc" in r else f"2° ordine {r['seq2_acc']:.2f} successivo {r['seq_next_acc']:.2f} caso {r['controllo']['seq2_acc']:.2f}")
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['task']} s{r['seed']}: {m} "
                  f"EEG {r['eeg']:.2f} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
