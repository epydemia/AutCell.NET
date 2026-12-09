"""Esperimento 38, "rumore intrinseco" (passo M1 della proposta 2026-12-09-modello-completo):
convalida di ``neuron.noise_sigma`` sulla baseline 6.

Uso: GA10_LATO=16 python rumore.py CARTELLA_OUT [processi]   (Pi 4, Numba; riprende da sola)
     GA10_BACKEND=jax GA10_LATO=32 python rumore.py CARTELLA_OUT [processi]   (Kaggle)
     python rumore.py CARTELLA_OUT --tabella
     GA9_T=N: prova rapida (compiti accorciati a N cicli).
Su Kaggle: kaggle_rumore.ipynb (un processo per GPU).

Domande: con un rumore di fondo indipendente per neurone (§3.6 di model.md) la rete smette di
congelarsi senza ingresso? In che regime va (m, §7.4)? Compare un segnale da EEG senza talamo?
Che cosa costa ai compiti (batteria v2)? Il ritmo v2 nel silenzio sale (la rete ora si muove)?

Condizioni (CONDS): σ_n ∈ SIGMAS a guadagno invariato, più guadagno ×0,85 e ×1,15 (entrambe le
popolazioni; l'ingresso dei compiti è proporzionale al guadagno, come sempre) a σ 0 e 0,1.
Rete: baseline 6 (vincitore della prova 37, moduli 50/50), 16³ sul Pi, semi 0–1. Compiti: la batteria della prova 37 (base, accumulo, memoria,
ritmo60; rumore acceso anche lì) più "riposo": nessun ingresso, 5.000 cicli scartati (il
transitorio a 32³ dura ~4.000) e 15.000 misurati (attività media → m, τ, EEG, picco spettrale; 1.000 neuroni → congelamento).
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
GA10 = os.path.join(HERE, "../2026-12-09-ga-popolazioni")
sys.path.insert(0, GA10)
import numpy as np
import ga10
from ga10 import ga9, eeg, LEN, LATO, BACKEND
from autcell.analysis.branching import mr_estimate

GK_B6 = "cb5bc76a56"
SIGMAS = (0.0, 0.01, 0.03, 0.1, 0.3, 1.0)
GAINS = (0.85, 1.0, 1.15)
# σ a guadagno 1, più guadagno ×0,85 e ×1,15 a σ 0 e 0,1 (prova rapida: σ 1 distrugge già la MC)
CONDS = [(s, 1.0) for s in SIGMAS] + [(s, gf) for gf in (0.85, 1.15) for s in (0.0, 0.1)]
SEEDS = (0, 1)
TASKS = ga10.TASKS + ("riposo",)
REST_WARM, REST_T = 5000, 15_000
if os.environ.get("GA9_T"):
    REST_WARM, REST_T = 200, int(os.environ["GA9_T"])
LEN = dict(LEN, riposo=REST_WARM + REST_T)
SIGMA = 0.0

_orig_cfg = ga10._cfg


def _cfg_noise(ind, seed):
    c = _orig_cfg(ind, seed)
    c.neuron.noise_sigma = float(SIGMA)
    return c.validate()


ga10._cfg = _cfg_noise          # usato da ga10._config (NumPy/Numba/MLX) e da ga10._jax_net (JAX)


def b6():
    for l in open(os.path.join(GA10, "ga10v2", "generazioni.jsonl")):
        for r in json.loads(l)["pop"]:
            if r["gk"] == GK_B6:
                return r["genes"]


def genes(gf):
    g = dict(b6()); g["f_gain"] *= gf; g["s_gain"] *= gf
    return g


def tag(sigma, gf):
    return f"s{sigma:g}_g{gf:.2f}"


def peak(x):
    y = np.asarray(x, float) - np.mean(x)
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return float(P.max() / max(P.sum(), 1e-30))


def run_rest(g, seed, out, name):
    """Nessun ingresso: la rete parte dallo stato iniziale e corre da sola (con il rumore)."""
    P = ga10.P
    P.FAST, P.SLOW = ga10.split(g); P.SPEC = ("moduli", g["quota"]); ga10.ga5.SIDE = LATO
    ind = dict(ga9.to_ind(P.SLOW), lato=LATO)
    n_all = LATO ** 3
    pick = np.random.default_rng(1).permutation(n_all)[:1000]
    T = REST_WARM + REST_T
    if BACKEND == "jax":
        sim, bs, _ = ga10._jax_net(ind, seed)
        res = bs.run(T, pick=pick, chunk=64)
        m, X = res["mean"][0], res["states"][0]
        alive = float(bs.state(0).alive.mean())
    else:
        sim = ga9.Simulation(ga10._config(ind, seed))
        m, X = np.empty(T, np.float32), np.empty((T, len(pick)), np.float32)
        for t in range(T):
            sim.step(); y = sim.state.last_activity.reshape(-1)
            m[t], X[t] = y.mean(), y[pick]
        alive = float(sim.state.alive.mean())
    m, X = m[REST_WARM:].astype(float), X[REST_WARM:]
    np.save(os.path.join(out, "tracce", f"{name}_s{seed}_riposo.npy"), m.astype(np.float32))
    mr = mr_estimate(m, kmax=min(300, len(m) // 20))
    x = m[-ga9.EEG_N:]
    e = eeg(x)
    d = np.abs(np.diff(X[-1000:], axis=0)).mean()
    h = len(m) // 2
    drift = abs(m[h:].mean() - m[:h].mean()) / max(m.std(), 1e-12)
    return dict(m=mr["m"], tau=mr["tau"], b=mr["b"], act=float(m.mean()), sd=float(m.std()),
                cv=float(m.std() / max(m.mean(), 1e-12)), delta=float(d), deriva=float(drift),
                frozen=float((X[-5000:].std(axis=0) < 1e-6).mean()), alive=alive, picco=peak(x),
                bianco=e, eeg=e["eeg"])


def run_job(j):
    global SIGMA
    SIGMA = j["sigma"]
    g = genes(j["gf"]); name = tag(j["sigma"], j["gf"])
    t0 = time.time()
    if j["task"] == "riposo":
        r = dict(gk=name, seed=j["seed"], task="riposo", **run_rest(g, j["seed"], j["out"], name))
    else:
        r = ga10.run_job(dict(genes=g, gk=name, seed=j["seed"], task=j["task"], out=j["out"]))
    r.update(sigma=j["sigma"], gf=j["gf"], cicli=LEN[j["task"]], secs=round(time.time() - t0, 1))
    return r


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    by = {}
    for r in rows:
        by.setdefault((r["sigma"], r["gf"], r["seed"]), {})[r["task"]] = r
    print("| σ_n | guadagno | semi | (S v2 + L)/2 | S v2 | L | MC300 | acc | wm | ritmo v2 | riposo: m | τ | attività | CV | Δ | congelati | EEG | picco |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s, gf in CONDS:
            rr = [by.get((s, gf, k), {}) for k in SEEDS]
            sc = [ga10.seed_score(x) for x in rr if all(t in x for t in ga10.TASKS)]
            rest = [x["riposo"] for x in rr if "riposo" in x]
            f = lambda v: f"{np.mean(v):.3f}" if v else "—"
            g2 = lambda v, d=2: f"{np.mean(v):.{d}f}" if v else "—"
            print(f"| {s:g} | ×{gf:.2f} | {len(sc)} | {f([x[0] for x in sc])} | {g2([x[1] for x in sc])} | {g2([x[2] for x in sc])} | "
                  f"{g2([x['base']['mc300'] for x in rr if 'base' in x], 1)} | {g2([x[3]['acc400'] for x in sc])} | "
                  f"{g2([x[3]['wm'] for x in sc])} | {g2([x[3]['ritmo'] for x in sc])} | {g2([x['m'] for x in rest], 4)} | "
                  f"{g2([x['tau'] for x in rest], 0)} | {g2([x['act'] for x in rest], 3)} | {g2([x['cv'] for x in rest], 3)} | "
                  f"{np.mean([x['delta'] for x in rest]) if rest else float('nan'):.1e} | {g2([x['frozen'] for x in rest])} | "
                  f"{g2([x['eeg'] for x in rest])} | {g2([x['picco'] for x in rest])} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["sigma"], r["gf"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(sigma=s, gf=gf, seed=k, task=t, out=OUT) for s, gf in CONDS for k in SEEDS for t in TASKS
            if (s, gf, k, t) not in done]
    jobs.sort(key=lambda j: -LEN[j["task"]])
    pool_args = {}
    hw = None
    if BACKEND == "jax":
        import multiprocessing as mp, subprocess, importlib.metadata as im
        try:
            gpus = [x for x in subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                                              capture_output=True, text=True).stdout.split("\n") if x.strip()]
        except FileNotFoundError:
            gpus = []
        q = mp.Manager().Queue()
        for i in range(nproc): q.put(str(i % max(1, len(gpus))))
        pool_args = dict(initializer=ga10._gpu_init, initargs=(q,))
        hw = f"{len(gpus)} × {gpus[0] if gpus else 'cpu'}, JAX {im.version('jax')}, {nproc} processi, BatchSimulation B 1 chunk 64"
    meta = dict(versione=ga9.versione(), backend=BACKEND, lato=LATO, hardware=hw or ga9.hardware(nproc), rete=f"baseline 6 ({GK_B6})")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc, **pool_args) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] σ {r['sigma']:g} ×{r['gf']:.2f} s{r['seed']} {r['task']} ({r['secs']:.0f} s)"
                  + (f" m {r['m']:.4f} act {r['act']:.3f} Δ {r['delta']:.1e}" if r["task"] == "riposo" else ""), flush=True)
    tabella(OUT)
