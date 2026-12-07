"""Esperimento 27 (bRain, quinto passo): ritardi eterogenei, da soli e con le connessioni
lontane, più la conferma a 32³.

Uso: R27_MSTAR=M python ritardi_var.py CARTELLA_OUT [processi]   (riprende da sola)
     M = numero di connessioni lontane scelto dall'esperimento 26 (0 = nessuna);
     R27_BIG=1 aggiunge la conferma a 32³ (ordine10, M 0 contro M, 2 semi).
     R27_CONF=1: seconda parte, conferma della ricetta α 0,1–1 con J 2 sulla sola batteria
     (M0, J2, M4 J2 sui semi 3–5 a 16³; M0 e J2 sui semi 0–1 a 32³). Uscita in una cartella a parte.

Ritardi eterogenei (``grid.delay_jitter`` J, docs/model.md §2): ogni sinapsi di ogni
neurone ha ritardo = base + un intero a caso in [0, J]. Condizioni: J 2 e 4, con M 0 e
con M connessioni lontane (le condizioni J 0 sono quelle dell'esperimento 26, stessi semi
e compiti). Tutto il resto come nell'esperimento 26 (testo sotto).

--- dall'esperimento 26 ---

La prova 25 ha mostrato che le reti a 1 livello ricordano l'ordine di 4 simboli solo agli
estremi (curva di posizione seriale: posizioni 2 e 3 a 0,26–0,40). Una catena di ritardi è
una memoria ordinata: qui si aggiungono all'intorno di 1 livello M sinapsi lontane per
neurone (``grid.long_range``, distanza 4–7, stessi offset per tutti), con il ritardo vero
(= distanza, 4–7 cicli) oppure 1 (controllo: stesse sinapsi, senza ritardo).

Reti (16³, nessun talamo): α 0,1–1 e prestazioni η 0,5, le migliori sull'ordine nella prova
25. Condizioni: M 0 (riferimento), M 4, 8, 16 con ritardo vero, M 8 e 16 con ritardo 1.
3 semi. Guadagno e ampiezze d'ingresso invariati: le sinapsi in più aumentano l'ingresso
ricorrente (fino a +60% di sinapsi con M 16), ma il controllo con ritardo 1 ha le stesse
sinapsi, quindi separa l'effetto del ritardo da quello delle sinapsi in più.

Compiti:
- "ordine10" (60.000 cicli): come nella prova 25, più un lettore sulla sola log θ degli
  stessi 500 neuroni (ipotesi: la posizione 1 si ricorda perché arriva su soglie riposate);
- "terzo100" (60.000 cicli): A B C A B D ripetuta, un simbolo ogni 100 ± 33 cicli; dopo B
  il successivo (C o D) dipende dal simbolo di **due** passi prima, 130–270 cicli indietro
  (caso 0,5). Il secondo ordine A B A C della prova 25 era risolto dalla sola memoria di
  lavoro (e in una prova rapida anche questo a passo 30);
- la batteria della prova 24 (base 10.800, accumulo 20.000, memoria 40.000, ritmo P 60
  13.200): per vedere che cosa costano le connessioni lontane. EEG v4 solo misura.
"""
import os, sys, json, time, fcntl
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO)
for d in ("2026-12-05-compiti-lunghi", "2026-12-04-talamo-2", "2026-12-04-ga-prestazioni", "2026-12-03-ga-robusta"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import autcell
import lunghi, talamo2  # talamo2 aggiunge ai percorsi alfa e ga5
import alfa, ga5
from talamo2 import mappa, versione, hardware, eeg, C_IN, Simulation
from ga7 import to_ind as _to_ind
from autcell.analysis import long_tasks as LT

_config = alfa.config


def config(ind, seed):
    cfg = _config(ind, seed)
    cfg.neuron.threshold_rate = float(ind.get("th_rate", 1.0))
    cfg.grid.long_range = int(ind.get("long_range", 0))
    cfg.grid.long_min, cfg.grid.long_max = 4, 7
    cfg.grid.long_delays = ind.get("long_delays", "distance")
    cfg.grid.delay_jitter = int(ind.get("jitter", 0))
    cfg.validate()
    return cfg


alfa.config = config
NETS = {"α 0,1–1": dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1),
        "prestazioni η 0,5": dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295,
                                  ratio=1.0, th_rate=0.5)}
MSTAR = int(os.environ.get("R27_MSTAR", "8"))
CONDS = {f"J{j}": (0, "distance", j) for j in (2, 4)}
if MSTAR:
    CONDS |= {f"M{MSTAR} J{j}": (MSTAR, "distance", j) for j in (2, 4)}
SEEDS = (0, 1, 2)
BIG = {f"32³ M{m}": (m, "distance", 0) for m in sorted({0, MSTAR})} if os.environ.get("R27_BIG") == "1" else {}
TASKS = ("ordine10", "terzo100", "base", "accumulo", "memoria", "ritmo60")
if os.environ.get("R27_CONF") == "1":   # seconda parte: conferma della ricetta α 0,1–1 con J 2 (semi nuovi, 32³), solo batteria
    NETS = {"α 0,1–1": NETS["α 0,1–1"]}
    CONDS = {"M0": (0, "distance", 0), "J2": (0, "distance", 2), "M4 J2": (4, "distance", 2)}
    SEEDS = (3, 4, 5)
    BIG = {"32³ M0": (0, "distance", 0), "32³ J2": (0, "distance", 2)}
BATT = ("base", "accumulo", "memoria", "ritmo60")
LEN = {"ordine10": 60_000, "terzo100": 60_000, "base": 10_800, "accumulo": 20_000, "memoria": 40_000, "ritmo60": 13_200}
lunghi.length = lambda task: LEN[task]
T0, N_READ, EEG_N, EV = 5000, 500, 5000, 0.5
if os.environ.get("LONT_T"):   # prova rapida (a livello di modulo: con Python 3.14 i processi reimportano il modulo)
    for _k in LEN: LEN[_k] = min(LEN[_k], int(os.environ["LONT_T"]))
    T0 = min(T0, LEN["ordine10"] // 3)


def make_ind(nome, cond):
    g = dict(NETS[nome]); M, dl, J = (CONDS | BIG)[cond]
    return dict(_to_ind(g, mappa.base()), th_rate=g.get("th_rate", 1.0), long_range=M, long_delays=dl, jitter=J,
                lato=32 if cond.startswith("32³") else 16)


def run_sequence(task, ind, seed):
    ga5.SIDE = ind["lato"]
    sim = Simulation(config(ind, seed)); shape = sim.topo.shape; gain = ind["gain"]
    T = LEN[task]
    rng = np.random.default_rng(seed + 3000 + TASKS.index(task))
    if task == "ordine10":
        Us, order, part, since = LT.sequence_order(T, rng, step=10); n_sym = 4
    else:
        Us, nxt, cur, since, amb = LT.second_order(T, rng, pattern=(0, 1, 2, 0, 1, 3), step=100, jitter=33); n_sym = 4
    U = np.concatenate([rng.uniform(-1, 1, (T, 1)).astype(np.float32), Us], axis=1)
    masks = LT.channel_masks(shape, (0.2,) + (0.05,) * n_sym, 0, signed=(True,) + (False,) * n_sym)
    amps = np.array((C_IN * gain,) + (EV * gain,) * n_sym, np.float32)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:N_READ]
    M = np.stack([m.reshape(-1) for m in masks])
    states = np.empty((T, len(pick)), np.float32); th = np.empty((T, len(pick)), np.float32); mq = np.empty(T, np.float32)
    for t in range(T):     # come LT.drive_channels, più la soglia dei neuroni letti
        sim.ext = ((U[t] * amps) @ M).reshape(shape)
        sim.step()
        act = sim.state.last_activity.reshape(-1)
        states[t] = act[pick]; mq[t] = act[quiet].mean()
        th[t] = sim.state.theta.reshape(-1)[pick]
    sim.ext = None

    def score(S):
        if task == "ordine10":
            return LT.score_sequence_order(S, order, part, since, T0)
        return LT.score_second_order(S, nxt, since, amb, T0)
    extra = dict(alive=float(sim.state.alive.mean()), frozen=float((states[T0:].std(axis=0) < 1e-6).mean()))
    # i lettori ridge su 60.000 × 500 stati usano ~0,7 GB: uno alla volta tra i processi
    # (il Pi ha 3,7 GB e nessuno swap), con un lucchetto su file; risultati identici
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".lettori.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        sc = score(states)
        sc["controllo"] = score(np.roll(states, T // 2, axis=0))
        del states
        np.log(np.maximum(th, 1e-12, out=th), out=th)
        sc["soglia"] = score(th)
    return sc, mq[-EEG_N:].astype(float), extra


def run_job(j):
    t0 = time.time(); nome, cond, s, task, out = j["nome"], j["cond"], j["seed"], j["task"], j["out"]
    ind = make_ind(nome, cond)
    r = dict(nome=nome, cond=cond, seed=s, task=task, gain=ind["gain"], long_range=ind["long_range"],
             long_delays=ind["long_delays"], jitter=ind["jitter"], lato=ind["lato"])
    ga5.SIDE = ind["lato"]   # sempre: i processi del pool riusano il modulo tra un job e l'altro
    if task == "base":
        od = os.path.join(out, "base", j["key"]); os.makedirs(os.path.join(od, "tracce"), exist_ok=True)
        b = talamo2.evaluate(dict(part="base", ind=ind, k=0.0, tau=20, mode="tutti", fb=0.0, sigma=1.0, seed=s, out=od))
        r.update({k: b[k] for k in ("mc", "qc", "xc", "narma", "lyap_carico", "bianco", "cv", "act")}, eeg=b["bianco"]["eeg"])
    else:
        if task in ("ordine10", "terzo100"):
            sc, x, extra = run_sequence(task, ind, s)
        else:
            ga5.SIDE = ind["lato"]
            sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{j['key']}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(key=j["key"], cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def jobs_all(out):
    key = lambda n, c, s, t: f"{n}_{c}_s{s}_{t}".replace(" ", "_").replace(",", "").replace(".", "").replace("³", "3")
    J = [dict(nome=n, cond=c, seed=s, task=t, out=out, key=key(n, c, s, t))
         for n in NETS for c in CONDS for s in SEEDS for t in TASKS]
    if os.environ.get("R27_CONF") == "1":
        J = [j for j in J if j["task"] in BATT]
        J += [dict(nome="α 0,1–1", cond=c, seed=s, task=t, out=out, key=key("α 0,1–1", c, s, t))
              for c in BIG for s in (0, 1) for t in BATT]
    else:
        J += [dict(nome="α 0,1–1", cond=c, seed=s, task="ordine10", out=out, key=key("α 0,1–1", c, s, "ordine10"))
              for c in BIG for s in (0, 1)]
    cost = lambda j: LEN[j["task"]] * (26 + (CONDS | BIG)[j["cond"]][0]) * (8 if j["cond"] in BIG else 1)
    return sorted(J, key=lambda j: -cost(j))


def line(r):
    if r["task"] == "base":
        return f"MC {r['mc']:.1f} λ {r['lyap_carico']:+.3f}"
    if r["task"] == "memoria":
        return f"wm 400–700 {r['wm_acc_bins']['400-700']:.2f} caso {r['controllo']['wm_acc']:.2f}"
    if r["task"] == "accumulo":
        return f"acc W400 {r['acc_r2'][400] if 400 in r['acc_r2'] else r['acc_r2']['400']:.2f}"
    if r["task"] == "ritmo60":
        return f"R_off {r['rhythm_R_off']:.2f}"
    if r["task"] == "ordine10":
        return (f"ordine {r['ord_acc']:.2f} (pos {' '.join(f'{v:.2f}' for v in r['ord_acc_pos'])}) θ {r['soglia']['ord_acc']:.2f} "
                f"caso {r['controllo']['ord_acc']:.2f}")
    return f"terzo ordine {r['seq2_acc']:.2f} θ {r['soglia']['seq2_acc']:.2f} caso {r['controllo']['seq2_acc']:.2f}"


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="nessuna; eegscore4.py solo misura")
    path = os.path.join(OUT, "ritardi_var.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = [j for j in jobs_all(OUT) if j["key"] not in done]
    if os.environ.get("LONT_ONLY"):
        jobs = [j for j in jobs if j["task"] in os.environ["LONT_ONLY"].split(",")][:int(os.environ.get("LONT_N", 99))]
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(run_job, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['cond']} s{r['seed']} {r['task']}: "
                  f"{line(r)} EEG {r['eeg']:.2f} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
