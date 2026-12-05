"""Esperimento 20, "compiti lunghi": la baseline di tutti i compiti, vecchi e nuovi.

Uso: python lunghi.py CARTELLA_OUT [processi]   (riprende da sola)

Domanda (di Daniele, 5 dicembre): l'EEG va tenuto come conseguenza, non come obiettivo.
Le reti brave nei compiti hanno un EEG "da cervello reale"? Finora no, ma i compiti
guardavano indietro al massimo ~50 cicli. Qui si aggiungono quattro compiti di tempi lunghi
(``autcell/analysis/long_tasks.py``) e si misurano, insieme ai vecchi, su reti di tipo
diverso: quella delle prestazioni e quelle con dinamiche lente. L'EEG si misura durante
ogni compito, come conseguenza.

Compiti (un run separato per ciascuno, stessa rete e stesso seme; 16³; nessun talamo):
- "base": i compiti di sempre (MC, QC, XC, NARMA-10) con λ sotto carico ed EEG v4, come
  nelle prove 17–19 (``talamo2.evaluate`` con k 0, 10.000 cicli);
- "accumulo": clic a sinistra e a destra (10% + 10% dei neuroni, p 0,04 per ciclo),
  30.000 cicli; finestre 25–800 cicli;
- "memoria": 4 simboli (5% dei neuroni ciascuno, 5 cicli) ogni 300–700 cicli, con il
  rumore bianco del compito base sul 20% come distrattore; 50.000 cicli;
- "ritmo P" (P 20, 60, 200): battito di 2 cicli sul 10% dei neuroni, 5 battiti e 3 periodi
  di silenzio per blocco; max(10.000, 220·P) cicli;
- "contesto": clic sul 10% con frequenza 0,01 o 0,03 che cambia ogni 200–800 cicli, più il
  rumore bianco sul 20%; 40.000 cicli.
Ampiezze: rumore bianco 0,3 · guadagno (come sempre), eventi 0,5 · guadagno. Lettore: 500
neuroni senza ingresso (ridge, primo 70% per allenare, ultimo 30% per provare), primi
2.000 cicli scartati. Controllo del caso: lo stesso lettore sugli stati spostati di mezzo
run rispetto ai bersagli (campo "controllo"). EEG v4 sugli ultimi 5.000 cicli dell'attività media dei neuroni
senza ingresso.

Reti (16³, geni come nella prova 18):
- "prestazioni": g 3,88 inh 0,62 α 1, la ricetta della baseline 2;
- "ritmo": g 6 inh 0,5 α 0,5, il punto "ritmo + memoria" della mappa (prova 13);
- "EEG sotto carico": g 22 inh 0,65 α 0,35, il massimo di EEG sotto carico (prova 14);
- "α 0,1–1" (g 8) e "α 0,03–1" (g 6), inh 0,65: le eterogenee migliori (prove 15–17).
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-talamo-2"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-04-ga-prestazioni"))
import talamo2
import alfa
from talamo2 import mappa, versione, hardware, eeg, C_IN, Simulation
from ga7 import to_ind
from autcell.analysis import long_tasks as LT

NETS = {
    "prestazioni": dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9993013647296295, ratio=1.0),
    "ritmo": dict(gain=6.0, inh=0.5, alpha=0.5, ratio=1.0),
    "EEG sotto carico": dict(gain=22.0, inh=0.65, alpha=0.35, ratio=1.0),
    "α 0,1–1": dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1),
    "α 0,03–1": dict(gain=6.0, inh=0.65, alpha=1.0, ratio=0.03),
}
SEEDS = (0, 1, 2, 3)
TASKS = ("base", "accumulo", "memoria", "ritmo20", "ritmo60", "ritmo200", "contesto")
T0, N_READ, EEG_N, EV = 2000, 500, 5000, 0.5


def length(task):
    if task == "accumulo": return 30_000
    if task == "memoria": return 50_000
    if task == "contesto": return 40_000
    if task.startswith("ritmo"): return max(10_000, 220 * int(task[5:]))
    return 10_800


def run_task(task, ind, seed, warmup=0, freeze_hebb=False):
    """``warmup`` cicli senza ingresso prima del compito; con ``freeze_hebb`` i pesi restano
    poi fermi (Hebb spento dopo il riscaldamento: controllo dell'esperimento 20)."""
    sim = Simulation(alfa.config(ind, seed)); shape = sim.topo.shape; g = ind["gain"]
    for _ in range(warmup): sim.step()
    if freeze_hebb: sim.config.plasticity.hebb.enabled = False
    T = length(task); rng = np.random.default_rng(seed + 1000 + TASKS.index(task))
    white = lambda: rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    if task == "accumulo":
        fr, sg, amps = (0.1, 0.1), (False, False), (EV * g, EV * g)
        U = LT.clicks(T, rng)
    elif task == "memoria":
        fr, sg, amps = (0.2, .05, .05, .05, .05), (True,) + (False,) * 4, (C_IN * g,) + (EV * g,) * 4
        Uc, label, since = LT.cues(T, rng); U = np.concatenate([white(), Uc], axis=1)
    elif task.startswith("ritmo"):
        fr, sg, amps = (0.1,), (False,), (EV * g,)
        U, phase, part = LT.rhythm(T, int(task[5:]), rng)
    elif task == "contesto":
        fr, sg, amps = (0.2, 0.1), (True, False), (C_IN * g, EV * g)
        Uk, regime, since_c = LT.context(T, rng); U = np.concatenate([white(), Uk], axis=1)
    masks = LT.channel_masks(shape, fr, 0, signed=sg)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:N_READ]
    states, mq = LT.drive_channels(sim, U, masks, amps, pick, quiet)

    def score(S):
        if task == "accumulo": return LT.score_accumulation(S, U, T0)
        if task == "memoria": return LT.score_working_memory(S, label, since, T0)
        if task.startswith("ritmo"): return LT.score_rhythm(S, phase, part, T0)
        return LT.score_context(S, regime, since_c, T0)
    sc = score(states)
    # controllo: stessi stati spostati di mezzo run rispetto ai bersagli (livello del caso per
    # bersagli lenti e autocorrelati, con lo stesso numero di prove indipendenti)
    sc["controllo"] = score(np.roll(states, T // 2, axis=0))
    x = mq[-EEG_N:].astype(float)
    return sc, x, dict(alive=float(sim.state.alive.mean()), frozen=float((states[T0:].std(axis=0) < 1e-6).mean()))


def evaluate(j):
    t0 = time.time(); nome, task, seed, out = j["nome"], j["task"], j["seed"], j["out"]
    ind = to_ind(NETS[nome], mappa.base())
    r = dict(nome=nome, task=task, seed=seed, genes=NETS[nome])
    if task == "base":
        b = talamo2.evaluate(dict(part="base", ind=ind, k=0.0, tau=20, mode="tutti", fb=0.0, sigma=1.0, seed=seed, out=out))
        r.update({k: b[k] for k in ("mc", "qc", "xc", "narma", "r2", "lyap_carico", "bianco", "cv", "act")})
        r["eeg"] = b["bianco"]["eeg"]
    else:
        sc, x, extra = run_task(task, ind, seed)
        np.save(os.path.join(out, "tracce", f"{j['key']}.npy"), x.astype(np.float32))
        r.update(sc, **extra, bianco=eeg(x), eeg=eeg(x)["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(key=j["key"], cicli=length(task), secs=round(time.time() - t0, 1))
    return r


def jobs_all(out):
    J = []
    for nome in NETS:
        for task in TASKS:
            for s in SEEDS:
                J.append(dict(nome=nome, task=task, seed=s, out=out, key=f"{nome}_{task}_s{s}".replace(" ", "_").replace(",", "")))
    return J


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "lunghi.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = sorted([j for j in jobs_all(OUT) if j["key"] not in done], key=lambda j: -length(j["task"]))
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            main = {k: r[k] for k in ("mc", "acc_r2", "wm_acc", "rhythm_R_off", "ctx_acc") if k in r}
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']:<16} {r['task']:<9} s{r['seed']}: "
                  f"{json.dumps(main, default=lambda v: round(v, 3))[:150]} EEG={r['eeg']:.2f} [{r['secs'] / 60:.1f} min]", flush=True)
    print("FINE", flush=True)
