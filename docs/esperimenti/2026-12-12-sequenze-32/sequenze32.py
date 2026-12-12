"""Esperimento 54: il compito delle sequenze della prova 52 a 32³ (Kaggle, JAX, due T4).

Domande: a 32³ (32.768 neuroni, baseline 7) la traccia del primo stimolo è più forte che a 16³?
L'interazione dei due stimoli (XOR) prende una direzione propria negli stati?

Come: stessi stimoli (10% dei neuroni per A e per B, ampiezza 0,3 · gain), stesse prove (A o B
20 cicli, pausa 20, A o B 20, pausa 20), stesse sequenze casuali e stessi semi d'uscita della
prova 52. Il cubo gira sulla GPU (BatchSimulation, i 3 semi di un processo insieme); gli stati di
ogni prova tornano sulla CPU e vengono dati, ciclo per ciclo, a 18 strati d'uscita per seme
(3 varianti × 3 regole × 2 semi d'uscita) che imparano in parallelo: l'uscita non agisce sul
cubo, quindi è esattamente l'apprendimento ad anello chiuso (prova 52), senza salvare gli stati.
Alla fine: d' di ogni regola lungo la differenza delle medie (ultime 400 prove, cicli 50–60),
sugli stati grezzi e normalizzati per neurone.

Uso: python sequenze32.py CARTELLA_OUT [prove]          (Kaggle: un processo per GPU, semi 0–5)
     SEQ32_LATO=8 SEQ32_SEMI=0 python sequenze32.py OUT 5   (prova rapida sulla CPU)
     python sequenze32.py OUT --tabella
"""
import os, sys, json, time, tomllib, platform, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
from autcell import Config, Simulation
from autcell.output_layer import RewardOutput
from banco import VARIANTI, REGOLE, FINESTRA, DEC, BLK, SEQ
from dprime import dprime

LATO = int(os.environ.get("SEQ32_LATO", "32"))
SEMI = tuple(int(s) for s in os.environ.get("SEQ32_SEMI", "0,1,2,3,4,5").split(","))
STIM, PAUSA, WARM, C_IN, FRAC = 20, 20, 1000, 0.3, 0.1
L = 2 * STIM + 2 * PAUSA
USCITE = ("come la prova 50", "normalizza", "normalizza + dopo + R̄ comune")
SEMI_USCITA = (0, 1)
NLETT = 400


def versione():
    r = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.strip()
    return f"{r('rev-parse', '--short', 'HEAD')} (branch {r('rev-parse', '--abbrev-ref', 'HEAD')})"


def hardware():
    import importlib.metadata as im
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.split("\n")
    except FileNotFoundError:
        g = []
    g = [x for x in g if x.strip()] or ["CPU"]
    return (f"{len(g)} × {g[0]}, JAX {im.version('jax')}, un processo per GPU (BatchSimulation, 3 semi insieme); "
            f"Python {platform.python_version()}, NumPy {np.__version__}, {os.cpu_count()} CPU")


class Uscita:
    """Uno strato d'uscita che impara dagli stati di una prova (stesso codice di banco.gioca)."""

    def __init__(self, variante, regola, cubo, uscita, n):
        self.v = VARIANTI[variante]; self.f = REGOLE[regola]
        self.nome = dict(variante=variante, regola=regola, cubo=cubo, uscita=uscita)
        self.out = RewardOutput(n, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=self.v["decay"],
                                normalizza=self.v["normalizza"], seed=4000 + 10 * cubo + uscita)
        self.a0, self.a1 = FINESTRA[self.v["finestra"]]
        self.Rbar, self.ok, self.ngate = {}, [], 0

    def prova(self, q, Y):
        giusta = self.f(q); acc = np.zeros(2); self.out.reset_trace()
        for t in range(L):
            dec = self.a0 <= t < self.a1
            a = self.out.step(Y[t], dec)
            if dec:
                acc += a
            if t == self.a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                k = "tutte" if self.v["comune"] else q; rb = self.Rbar.setdefault(k, 0.0)
                gate = float(rb <= -0.8); self.ngate += gate
                self.out.reward(R - rb, gate); self.Rbar[k] = rb + (R - rb) / 20.0
                self.ok.append(g)

    def risultato(self):
        okv = np.array(self.ok, float); P = len(okv)
        m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
        return dict(self.nome, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                    prove_al_90=int(np.argmax(m)) + BLK if m.any() else None, ultime_200=float(okv[-200:].mean()),
                    cancello=self.ngate / P)


def gruppo(args):
    """Un processo: i semi `semi` insieme sulla GPU `gpu`."""
    out, semi, prove, gpu = args
    if gpu is not None:
        os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
        os.environ.setdefault("XLA_PYTHON_CLIENT_MEM_FRACTION", "0.85")
    from autcell.jax_batch import BatchSimulation
    t0 = time.time()
    sims, masks, rrs = [], [], []
    for s in semi:
        d = tomllib.load(open(os.path.join(ROOT, "configs/baseline7.toml"), "rb"))
        d["grid"]["shape"] = [LATO] * 3; d["init"]["seed"] = s; d["run"]["backend"] = "numpy"
        sim = Simulation(Config.from_dict(d)); sims.append(sim)
        n = int(np.prod(sim.topo.shape))
        perm = np.random.default_rng(1000 + s).permutation(n); k = int(FRAC * n)
        amp = C_IN * sim.config.neuron.gain
        m = np.zeros((2, n), np.float32); m[0, perm[:k]] = amp; m[1, perm[k:2 * k]] = amp
        masks.append(m); rrs.append(np.random.default_rng(3000 + s))
    B = len(semi); masks = np.stack(masks)
    bs = BatchSimulation.from_simulations(sims); del sims
    bs.run(WARM)
    usc = [[Uscita(v, r, s, u, n) for v in USCITE for r in REGOLE for u in SEMI_USCITA] for s in semi]
    nl = min(NLETT, prove)
    lett = np.zeros((B, nl, n), np.float32); seqs = [[] for _ in semi]; attiv = [[] for _ in semi]
    pick = np.arange(n)
    for i in range(prove):
        qs = [SEQ[rr.integers(4)] for rr in rrs]
        U = np.zeros((L, B, 2), np.float32)
        for b, q in enumerate(qs):
            U[:STIM, b, "AB".index(q[0])] = 1.0
            U[STIM + PAUSA:2 * STIM + PAUSA, b, "AB".index(q[1])] = 1.0
        Y = bs.run(L, U=U, masks=masks, pick=pick, chunk=L)["states"]           # B × L × n
        for b, q in enumerate(qs):
            Yb = Y[b].astype(np.float64)
            for o in usc[b]:
                o.prova(q, Yb)
            seqs[b].append(q); attiv[b].append(float(Y[b].mean()))
            if i >= prove - nl:
                lett[b, i - (prove - nl)] = Y[b, 50:60].mean(0)
        if (i + 1) % 100 == 0:
            print(f"semi {semi}: prova {i + 1}/{prove}, {(time.time() - t0) / 60:.1f} min", flush=True)
    meta = dict(versione=versione(), hardware=hardware(), lato=LATO, prove=prove, rete="baseline 7 (configs/baseline7.toml)",
                secs=round(time.time() - t0, 1))
    res = []
    for b, s in enumerate(semi):
        qs = seqs[b][-nl:]; X = lett[b] - lett[b].mean(0); sd = X.std(0); Xz = X[:, sd > 1e-6] / sd[sd > 1e-6]
        dp = {r: dict(grezzo=round(dprime(X, np.array([g(q) == "X" for q in qs])), 2),
                      normalizzato=round(dprime(Xz, np.array([g(q) == "X" for q in qs])), 2)) for r, g in REGOLE.items()}
        st = bs.state(b)
        cubo = dict(cubo=s, dprime=dp, attivita=float(np.mean(attiv[b][-50:])), vivi=float(st.alive.mean()),
                    attivita_prove=attiv[b], **meta)
        with open(os.path.join(out, "cubi.jsonl"), "a") as fh:
            fh.write(json.dumps(cubo, ensure_ascii=False) + "\n")
        with open(os.path.join(out, "uscite.jsonl"), "a") as fh:
            for o in usc[b]:
                fh.write(json.dumps(dict(o.risultato(), **meta), ensure_ascii=False) + "\n")
        res.append(cubo)
    return res


def tabella(OUT):
    C = [json.loads(l) for l in open(os.path.join(OUT, "cubi.jsonl"))]
    U = [json.loads(l) for l in open(os.path.join(OUT, "uscite.jsonl"))]
    print("| cubo | attività | vivi | d′ secondo (norm.) | d′ primo (norm.) | d′ XOR (norm.) |")
    print("|---|---|---|---|---|---|")
    for c in sorted(C, key=lambda c: c["cubo"]):
        d = c["dprime"]
        print(f"| {c['cubo']} | {c['attivita']:.3f} | {c['vivi']:.3f} | " +
              " | ".join(f"{d[r]['grezzo']} ({d[r]['normalizzato']})" for r in REGOLE) + " |")
    print("\n| variante | regola | imparato (90%) | prove al 90% (mediana) | ultime 200 | cancello |")
    print("|---|---|---|---|---|---|")
    for v in USCITE:
        for r in REGOLE:
            rr = [u for u in U if u["variante"] == v and u["regola"] == r]
            if not rr: continue
            p = [u["prove_al_90"] for u in rr if u["prove_al_90"] is not None]
            print(f"| {v} | {r} | {len(p)} / {len(rr)} | {int(np.median(p)) if p else '—'} | "
                  f"{np.mean([u['ultime_200'] for u in rr]):.2f} | {np.mean([u['cancello'] for u in rr]):.1%} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    prove = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout
        ngpu = len([x for x in g.split("\n") if x.strip()])
    except FileNotFoundError:
        ngpu = 0
    gruppi = [SEMI[i::max(ngpu, 1)] for i in range(max(ngpu, 1))]
    jobs = [(OUT, list(gr), prove, i if ngpu else None) for i, gr in enumerate(gruppi) if gr]
    print(f"{len(jobs)} processi, semi {[j[1] for j in jobs]}, {prove} prove, lato {LATO}", flush=True)
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(len(jobs)) as p:
        for res in p.imap_unordered(gruppo, jobs):
            for c in res:
                print(f"cubo {c['cubo']}: d′ " + ", ".join(f"{r} {v['grezzo']} ({v['normalizzato']})" for r, v in c["dprime"].items()), flush=True)
    tabella(OUT)
