"""Esperimento 53, conferma ad anello chiuso: cubo vivo → Espansione → RewardOutput.

Come `../2026-12-11-direzioni-deboli/anello.py` (stessa rete, stimoli, sequenze e semi di
`registra.py`), ma l'uscita legge l'`Espansione` invece degli stati del cubo. Con i semi del banco
(Espansione 5000 + 10·cubo + uscita, uscita 4000 + 10·cubo + uscita) deve dare le stesse decisioni
di `espansione.py`, a meno dell'arrotondamento a float16 degli stati registrati.

Uso: python anello_esp.py CARTELLA_OUT "N 1000 f 0.20 K 32" regola [semi, es. 0,1,2] [prove] [uscita]
"""
import os, sys, json, time, tomllib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
D52 = os.path.join(HERE, "../2026-12-11-direzioni-deboli")
sys.path.insert(0, ROOT); sys.path.insert(0, D52); sys.path.insert(0, HERE)
from autcell import Config, Simulation
from autcell.output_layer import RewardOutput, Espansione
from registra import LATO, STIM, PAUSA, WARM, C_IN, FRAC, SEQ, versione, hardware
from banco import REGOLE, FINESTRA, DEC, BLK
from espansione import CONF


def gira(args):
    out, cn, rg, seed, prove, uscita, nproc = args
    t0 = time.time(); c = CONF[cn]; f = REGOLE[rg]
    d = tomllib.load(open(os.path.join(ROOT, "configs/baseline7.toml"), "rb"))
    d["grid"]["shape"] = [LATO] * 3; d["init"]["seed"] = seed; d["run"]["backend"] = "numba"
    sim = Simulation(Config.from_dict(d))
    n = int(np.prod(sim.topo.shape))
    perm = np.random.default_rng(1000 + seed).permutation(n); k = int(FRAC * n)
    ind = lambda idx: np.isin(np.arange(n), idx).astype(np.float32).reshape(sim.topo.shape)
    amp = C_IN * sim.config.neuron.gain
    pat = {"A": ind(perm[:k]) * amp, "B": ind(perm[k:2 * k]) * amp}
    rr = np.random.default_rng(3000 + seed)
    s = 10 * seed + uscita
    E = Espansione(n, c["n"], fan_in=c["k"], frazione=c["f"], seed=5000 + s)
    o = RewardOutput(c["n"], 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=True, seed=4000 + s)
    a0, a1 = FINESTRA["durante"]
    for _ in range(WARM):
        sim.ext = None; sim.step()
    Rbar, ok, attiv = {}, [], []
    for i in range(prove):
        q = SEQ[rr.integers(4)]; giusta = f(q)
        exts = [pat[q[0]]] * STIM + [None] * PAUSA + [pat[q[1]]] * STIM + [None] * PAUSA
        o.reset_trace(); acc = np.zeros(2)
        for t, e in enumerate(exts):
            sim.ext = e; sim.step()
            y = sim.state.last_activity.reshape(-1).astype(np.float64)
            h = E.step(y)
            dec = a0 <= t < a1
            a = o.step(h, dec)
            if dec: acc += a
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                kk = "tutte" if c["comune"] else q; rb = Rbar.setdefault(kk, 0.0)
                o.reward(R - rb, float(rb <= -0.8)); Rbar[kk] = rb + (R - rb) / 20.0
                ok.append(g)
        attiv.append(float(y.mean()))
    okv = np.array(ok, float); m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    r = dict(conf=cn, regola=rg, cubo=seed, uscita=uscita, ok=[int(x) for x in ok],
             acc=[float(okv[b:b + BLK].mean()) for b in range(0, prove, BLK)],
             prove_al_90=int(np.argmax(m)) + BLK if m.any() else None, ultime_200=float(okv[-200:].mean()),
             attivita=float(np.mean(attiv[-50:])), vivi=float(sim.state.alive.mean()),
             versione=versione(), hardware=hardware(nproc), secs=round(time.time() - t0, 1))
    with open(os.path.join(out, "anello.jsonl"), "a") as fh:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return r


if __name__ == "__main__":
    from multiprocessing import Pool
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    cn, rg = sys.argv[2], sys.argv[3]
    semi = [int(s) for s in (sys.argv[4] if len(sys.argv) > 4 else "0,1,2").split(",")]
    prove = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
    uscita = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    with Pool(len(semi)) as p:
        for r in p.imap_unordered(gira, [(out, cn, rg, s, prove, uscita, len(semi)) for s in semi]):
            print(f"{r['conf']} | {r['regola']} | cubo {r['cubo']}: 90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f} ({r['secs']:.0f} s)", flush=True)
