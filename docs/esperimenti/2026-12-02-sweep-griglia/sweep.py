"""Sweep AutCell: per ogni configurazione misura Lyapunov (metodo twin) e le
proprietà dell'attività globale (spettro, autocorrelazione, deriva)."""
import os, sys, json, itertools, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

REPO = os.path.expanduser("~/dev/AutCell.NET")
sys.path.insert(0, REPO)
from autcell.cli import _load_config
from autcell.simulation import Simulation

SIDE, TRANS, TWIN, EPS = int(os.environ.get("SIDE",16)), int(os.environ.get("TRANS",1500)), int(os.environ.get("TWIN",1000)), 1e-4


def metrics(act, n):
    x = np.asarray(act) / n
    tail = x[500:]                              # scarta l'avvio
    d = tail - tail.mean()
    f = np.fft.rfftfreq(len(d)); p = np.abs(np.fft.rfft(d)) ** 2
    band = (f >= 0.005) & (f <= 0.2)
    beta = -np.polyfit(np.log(f[band]), np.log(p[band] + 1e-30), 1)[0] if d.std() > 0 else float("nan")
    peak = float(p[1:].max() / np.median(p[1:])) if d.std() > 0 else float("nan")
    fpk = float(f[1:][p[1:].argmax()])
    ac = np.correlate(d, d, "full")[len(d) - 1:]; ac = ac / ac[0] if ac[0] > 0 else ac
    tau = int(np.argmax(ac < 1 / np.e)) if ac[0] > 0 and (ac < 1 / np.e).any() else -1
    q = len(x) // 4
    return dict(act=float(tail.mean()), cv=float(tail.std() / max(tail.mean(), 1e-9)),
                beta=float(beta), peak=peak, fpeak=fpk, tau=tau,
                drift=float(x[-q:].mean() - x[q:2 * q].mean()))


def one(params):
    g, s, inh, pr = params
    over = [f"grid.shape=[{SIDE},{SIDE},{SIDE}]", "run.electrodes=[]", f"neuron.gain={g}",
            f"neuron.slope={s}", f"init.excitatory_inhibitory=[{1-inh},{inh}]", f"neuron.refractory={pr}"]
    cfg = _load_config(os.path.join(REPO, "configs/default.toml"), over)
    t0 = time.time()
    a = Simulation(cfg); n = a.state.alive.size; act = []; th = []; w = []
    for i in range(TRANS):
        a.step(); act.append(float(a.state.buf[(a.state.t - 1) % a.state.buf.shape[0]].sum()))
        # rete morta: attivita' congelata (variabilita' ~0) o spenta -> passa oltre
        if i >= 300 and i % 50 == 0:
            win = np.asarray(act[-200:]) / n
            if win.mean() < 1e-3 or win.std() / max(win.mean(), 1e-9) < 1e-4 or a.state.alive.mean() < 0.01:
                return dict(gain=g, slope=s, inh=inh, refr=pr, lyap=float("nan"), act=float(win.mean()),
                            cv=float(win.std() / max(win.mean(), 1e-9)), beta=float("nan"), peak=float("nan"),
                            fpeak=float("nan"), tau=-1, drift=0.0, dead=float(1 - a.state.alive.mean()),
                            theta=float(a.state.theta.mean()), absw=float(np.abs(a.state.w).mean()),
                            secs=round(time.time() - t0, 1), morta=True, ciclo=i)
    b = Simulation(cfg, a.state.copy())
    rng = np.random.default_rng(12345)
    pert = rng.standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (EPS / np.linalg.norm(pert)) * pert
    keys = ("buf", "theta", "w"); ls = 0.0; dead_traj = False
    for _ in range(TWIN):
        a.step(); b.step()
        act.append(float(a.state.buf[(a.state.t - 1) % a.state.buf.shape[0]].sum()))
        diffs = [getattr(b.state, k).astype(np.float64) - getattr(a.state, k) for k in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        if d == 0.0:
            dead_traj = True; break
        ls += np.log(d / EPS)
        for k, x in zip(keys, diffs):
            setattr(b.state, k, (getattr(a.state, k) + x * (EPS / d)).astype(np.float32))
    lam = float("-inf") if dead_traj else ls / TWIN
    m = metrics(act, n)
    m.update(gain=g, slope=s, inh=inh, refr=pr, lyap=lam,
             dead=float(1 - a.state.alive.mean()), theta=float(a.state.theta.mean()),
             absw=float(np.abs(a.state.w).mean()), secs=round(time.time() - t0, 1))
    np.save(os.path.join(OUT, "act_g%s_s%s_i%s_r%s.npy" % (g, s, inh, pr)), np.array(act, np.float32))
    return m


if __name__ == "__main__":
    OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    grid = json.loads(sys.argv[2])
    combos = list(itertools.product(grid["gain"], grid["slope"], grid["inh"], grid["refr"]))
    rp = os.path.join(OUT, "results.jsonl")
    if os.path.exists(rp):  # salta quelle gia' fatte
        done = {(r["gain"], r["slope"], r["inh"], r["refr"]) for r in map(json.loads, open(rp))}
        combos = [c for c in combos if c not in done]
    print(len(combos), "configurazioni", flush=True)
    with Pool(4) as pool, open(os.path.join(OUT, "results.jsonl"), "a") as fo:
        for m in pool.imap_unordered(one, combos):
            fo.write(json.dumps(m) + "\n"); fo.flush()
            if m.get("morta"):
                print("g=%(gain)s s=%(slope)s inh=%(inh)s pr=%(refr)s  MORTA al ciclo %(ciclo)s act=%(act).3f (%(secs)ss)" % m, flush=True)
                continue
            print("g=%(gain)s s=%(slope)s inh=%(inh)s pr=%(refr)s  λ=%(lyap)+.3f act=%(act).2f cv=%(cv).3f "
                  "β=%(beta).2f peak=%(peak).0f f=%(fpeak).3f τ=%(tau)s dead=%(dead).2f (%(secs)ss)" % m, flush=True)
else:
    OUT = sys.argv[1]
