"""Esperimento 47, "pesi a due scale di tempo": l'uscita plastica (model.md §4.8) con W_tot = W
(rapida, decade) + W_lento (lenta, non decade o decade solo quando la rete sbaglia sempre), e il
controllo con un solo W che decade solo quando la rete sbaglia sempre.

Stesso compito e codice delle prove 45–46 (../2026-12-10-sicurezza/sicurezza.py, copiato qui).
Uso: python due_scale.py CARTELLA_OUT [processi]   |   python due_scale.py CARTELLA_OUT --tabella
"""
import os, sys, json, time, tomllib, subprocess, platform
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, ROOT)
from autcell import Config, Simulation
from autcell.output_layer import RewardOutput

LATO = int(os.environ.get("USCITA_LATO", 16))
PROVE = int(os.environ.get("USCITA_PROVE", 1000))
BLK, NS = 50, 4
STIM, GAP, DEC = 20, 20, 10
WARM = 1000
C_IN, FRAC = 0.3, 0.1
SEEDS = (0, 1, 2, 3, 4, 5)
BASE = dict(rate=0.05, sigma=0.5, tau_e=10.0, hebb=True, rit=0, ritardo_premio=0, inverti=(400, 700),
            kappa=0.0, decay=0.0, semi=SEEDS, tau_R=20.0, soglia=None,
            rate_lento=0.0, quando="sempre", lento_decade=False, consolida=0.0)
# quando: in quali premi si apre il cancello della parte rapida
#   "|R̄|"    |R̄_s| ≥ 0,9 (prova 46)   "errore"  R̄_s ≤ −0,9 (sbaglia sempre)
# consolida > 0: quando R̄_s ≥ 0,9 (ha quasi sempre ragione) sposta quella frazione di W in W_lento
# lento_decade: anche W_lento decade quando R̄_s ≤ −0,9
D100 = dict(rit=100, inverti=(), semi=(0, 1, 2, 3))
_A = dict(decay=0.03, quando="|R̄|", rate_lento=0.01)
_B = dict(decay=0.03, quando="|R̄|", rate_lento=0.02)
_C = dict(decay=0.03, quando="errore")
_D = dict(decay=0.03, quando="errore", lento_decade=True, consolida=0.03)
CONDS = {
    "due scale, η_lento 0,01": _A,
    "due scale, η_lento 0,02": _B,
    "un W, λ 0,03 se R̄ ≤ −0,9": _C,
    "consolida se R̄ ≥ 0,9": _D,
    "decisione 100 cicli, due scale η_lento 0,01": dict(D100, **_A),
    "decisione 100 cicli, due scale η_lento 0,02": dict(D100, **_B),
    "decisione 100 cicli, un W λ se R̄ ≤ −0,9": dict(D100, **_C),
    "decisione 100 cicli, consolida": dict(D100, **_D),
}


def cond(nome):
    return dict(BASE, **CONDS[nome])


def config(seed, c):
    d = tomllib.load(open(os.path.join(ROOT, "configs/baseline6.toml"), "rb"))
    d["grid"]["shape"] = [LATO] * 3
    d["init"]["seed"] = seed
    d["run"]["backend"] = os.environ.get("USCITA_BACKEND", "numba")
    d["plasticity"]["hebb"]["enabled"] = bool(c["hebb"])
    return Config.from_dict(d)


def versione():
    r = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.strip()
    return f"{r('rev-parse', '--short', 'HEAD')} (branch {r('rev-parse', '--abbrev-ref', 'HEAD')})"


def hardware(nproc):
    import numba
    return (f"Raspberry Pi 4 ({platform.machine()}, {os.cpu_count()} core), {nproc} processi × 1 thread Numba; "
            f"Python {platform.python_version()}, NumPy {np.__version__}, Numba {numba.__version__}")


class Compito:
    def __init__(self, seed, c):
        self.c = c
        self.sim = sim = Simulation(config(seed, c))
        shape = sim.topo.shape; n = self.n = int(np.prod(shape))
        perm = np.random.default_rng(1000 + seed).permutation(n); k = int(FRAC * n)
        ind = lambda idx: np.isin(np.arange(n), idx).astype(np.float32).reshape(shape)
        amp = C_IN * sim.config.neuron.gain
        self.pat = {"A": ind(perm[:k]) * amp, "B": ind(perm[k:2 * k]) * amp}   # stessi stimoli della prova 40
        self.out = RewardOutput(n, 2, rate=c["rate"], sigma=c["sigma"], tau_e=c["tau_e"], hold=DEC, decay=c["decay"],
                                 rate_lento=c["rate_lento"],
                                 seed=4000 + seed)
        self.rr = np.random.default_rng(3000 + seed)
        self.Rbar = {"A": 0.0, "B": 0.0}
        self.ngate = 0.0
        self.trace = []
        for _ in range(WARM):
            self._ciclo(None, False)

    def _ciclo(self, ext, explore, scala=1.0):
        self.sim.ext = ext
        self.sim.step()
        y = self.sim.state.last_activity
        self.trace.append(float(y.mean()))
        return self.out.step(y, explore, scala)

    def prova(self, s, impara=True, giusta=None):
        c = self.c
        tot = STIM + c["rit"]
        acc = np.zeros(2)
        self.out.reset_trace()
        scala = 1.0 + c["kappa"] * max(0.0, -self.Rbar[s])        # frustrazione
        for t in range(tot):
            a = self._ciclo(self.pat[s] if t < STIM else None, impara and tot - DEC <= t, scala)
            if t >= tot - DEC:
                acc += a
        scelta = "X" if acc[0] > acc[1] else "Y"
        margine = (acc[0] - acc[1]) / DEC * (1 if giusta[s] == "X" else -1)
        R = None
        if impara:
            R = 1.0 if scelta == giusta[s] else -1.0
            for _ in range(c["ritardo_premio"]):
                self._ciclo(None, False)
            rb = self.Rbar[s]
            gate = {"sempre": 1.0, "|R̄|": float(abs(rb) >= 0.9), "errore": float(rb <= -0.9)}[c["quando"]]
            self.ngate += gate
            self.out.reward(R - rb, gate, gate if c["lento_decade"] else 0.0,
                            c["consolida"] if rb >= 0.9 else 0.0)
            self.Rbar[s] += (R - rb) / c["tau_R"]
        for _ in range(GAP):
            self._ciclo(None, False)
        return scelta == giusta[s], float(margine), R

    def sonda(self, giusta):
        r = [self.prova(s, False, giusta) for s in "AB" for _ in range(NS // 2)]
        return float(np.mean([x[0] for x in r])), float(np.mean([x[1] for x in r]))


def run(j):
    t0 = time.time()
    c = cond(j["nome"]); C = Compito(j["seed"], c)
    giusta = {"A": "X", "B": "Y"}
    s0 = C.sonda(giusta)
    sonde, marg, acc, ok, wnorm, wlen = [s0[0]], [s0[1]], [], [], [], []
    for i in range(PROVE):
        if i in c["inverti"]:
            giusta = {"A": giusta["B"], "B": giusta["A"]}
        s = "A" if C.rr.random() < 0.5 else "B"
        g, _, R = C.prova(s, True, giusta)
        ok.append(g)
        if (i + 1) % BLK == 0:
            p = C.sonda(giusta); sonde.append(p[0]); marg.append(p[1])
            acc.append(float(np.mean(ok[-BLK:]))); wnorm.append(float(np.linalg.norm(C.out.W + C.out.W_lento))); wlen.append(float(np.linalg.norm(C.out.W_lento)))
    tr = np.array(C.trace, np.float32)
    name = "".join(ch if ch.isalnum() else "_" for ch in j["nome"])[:40]
    np.save(os.path.join(j["out"], "tracce", f"{name}_s{j['seed']}.npy"), tr[-20000:])
    ok = np.array(ok, float)
    rip = []                                       # prove dopo ogni inversione per tornare al 90%
    for k, start in enumerate(c["inverti"]):
        end = (list(c["inverti"]) + [PROVE])[k + 1]
        m = np.convolve(ok[start:end], np.ones(BLK) / BLK, "valid") >= 0.9
        rip.append(int(np.argmax(m)) + BLK if m.any() else None)
    prima = int(np.argmax(np.convolve(ok, np.ones(BLK) / BLK, "valid") >= 0.9)) if (np.convolve(ok, np.ones(BLK) / BLK, "valid") >= 0.9).any() else None
    return dict(nome=j["nome"], seed=j["seed"], cond=c, sonde_acc=sonde, sonde_margine=marg, acc=acc, norma_W=wnorm, norma_W_lento=wlen,
                prove_al_90=prima, ripresa=rip, frazione_decadimento=C.ngate / PROVE, ok=ok.astype(int).tolist(), att=float(tr.mean()), alive=float(C.sim.state.alive.mean()), prove=PROVE,
                secs=round(time.time() - t0, 1))


def tabella(out):
    rows = [json.loads(l) for l in open(os.path.join(out, "run.jsonl"))]
    print("| condizione | semi | prove al 90% | ripresa dopo la 1ª inversione | dopo la 2ª | ultime 50 | margine finale | |W| | |W_lento| | prove con cancello |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for n in CONDS:
        r = sorted([x for x in rows if x["nome"] == n], key=lambda x: x["seed"])
        if not r: continue
        p90 = [x["prove_al_90"] for x in r]
        rp = lambda k: " / ".join("—" if len(x["ripresa"]) <= k else ("mai" if x["ripresa"][k] is None else str(x["ripresa"][k])) for x in r)
        print(f"| {n} | {len(r)} | {' / '.join('—' if v is None else str(v + BLK) for v in p90)} | {rp(0)} | {rp(1)} | "
              f"{np.mean([x['acc'][-1] for x in r]):.2f} | {np.mean([x['sonde_margine'][-1] for x in r]):+.2f} | "
              f"{np.mean([x['norma_W'][-1] for x in r]):.1f} | {np.mean([x['norma_W_lento'][-1] for x in r]):.1f} | "
              f"{np.mean([x['frazione_decadimento'] for x in r]):.0%} |")
        for x in r:
            print(f"   s{x['seed']} acc:", " ".join(f"{v:.2f}" for v in x["acc"]))


def main():
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    cpath = os.path.join(OUT, "run.jsonl")
    done = {(r["nome"], r["seed"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(nome=nm, seed=s, out=OUT) for nm in CONDS for s in cond(nm)["semi"] if (nm, s) not in done]
    jobs.sort(key=lambda j: -(cond(j["nome"])["rit"] + cond(j["nome"])["ritardo_premio"]))
    meta = dict(versione=versione(), backend="numba", lato=LATO, hardware=hardware(nproc), rete="baseline 6 (configs/baseline6.toml)")
    print(f"{len(jobs)} run da fare", json.dumps(meta, ensure_ascii=False), flush=True)
    t0 = time.time()
    with Pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run, jobs):
            r.update(meta)
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']}: acc {r['acc'][0]:.2f} → {r['acc'][-1]:.2f}, "
                  f"sonda {r['sonde_acc'][-1]:.2f} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)


if __name__ == "__main__":
    main()
