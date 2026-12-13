"""Esperimento 55: quanto dura la memoria del primo stimolo? Pausa lunga fra i due stimoli (Kaggle).

Domande: allungando la pausa fra i due stimoli (20, 60, 150 cicli) l'uscita impara ancora la
regola del primo stimolo e lo XOR? Fino a che pausa la traccia del primo stimolo resta leggibile
(d′)? E un'uscita che legge **insieme il cubo e l'espansione** tiene la rapidità della lettura
lineare sulle regole facili (prova 52) e lo XOR dell'espansione (prova 53)?

Come: compito della prova 52 a 16³ (baseline 7): A o B per 20 cicli, pausa P, A o B per 20,
pausa finale 20 (fissa, così cambia solo il ritardo). Stessi stimoli, sequenze e semi delle prove
52–54. Il cubo gira sulla GPU (BatchSimulation, i 3 semi di un processo insieme); su ogni cubo
imparano in parallelo, ad anello chiuso, 16 strati d'uscita: 4 letture × 2 regole (primo, XOR) ×
2 semi d'uscita. Letture:
  cubo                 RewardOutput(normalizza=True) sugli stati del cubo (prova 52, "normalizza")
  espansione           Espansione(1.000 unità, fan_in 32, f 20%) → RewardOutput(normalizza=True)
                       (prova 53)
  cubo ×c + espansione  stati del cubo e uscita dell'espansione, ciascuno normalizzato per
                       componente, la parte del cubo moltiplicata per c (0,5 e 0,25), affiancati:
                       z = [c · y_norm, h_norm] → RewardOutput(normalizza=False). Con c = 1 lo XOR
                       non si impara (prova 56: l'espansione porta solo il 20% di |x|²)
Decisione negli ultimi 10 cicli del secondo stimolo, R̄ per sequenza, decadimento su errore λ 0,1
se R̄ ≤ −0,8. Semi: uscita 4000 + 10·cubo + uscita, espansione 5000 + 10·cubo + uscita: con P = 20
"cubo" deve ridare la prova 54 a 16³ (prova 52) ed "espansione" la prova 53, il controllo.
Alla fine di ogni pausa: d′ del primo stimolo e dello XOR lungo la differenza delle medie
(ultime 400 prove, ultimi 10 cicli del secondo stimolo) sugli stati grezzi e normalizzati, e d′
del primo stimolo **alla fine della pausa** (ultimi 10 cicli prima del secondo stimolo).

Uso: python pausa.py CARTELLA_OUT [prove]                (Kaggle: un processo per GPU, semi 0–5)
     PAUSA_LATO=8 PAUSA_SEMI=0 PAUSA_LISTA=20 python pausa.py OUT 5   (prova rapida sulla CPU)
     python pausa.py OUT --tabella
"""
import os, sys, json, time, tomllib, platform, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
from autcell import Config, Simulation
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, DEC, BLK, SEQ
from dprime import dprime

LATO = int(os.environ.get("PAUSA_LATO", "16"))
SEMI = tuple(int(s) for s in os.environ.get("PAUSA_SEMI", "0,1,2,3,4,5").split(","))
PAUSE = tuple(int(s) for s in os.environ.get("PAUSA_LISTA", "20,60,150").split(","))
STIM, FINE, WARM, C_IN, FRAC = 20, 20, 1000, 0.3, 0.1
LETTURE = ("cubo", "espansione", "cubo ×0,5 + espansione", "cubo ×0,25 + espansione")
PESO = {"cubo ×0,5 + espansione": 0.5, "cubo ×0,25 + espansione": 0.25}
REG = ("primo", "XOR")
SEMI_USCITA = (0, 1)
N_EXP, FAN_IN, F_EXP = 1000, 32, 0.2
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


class Norma:
    """Centra e divide per la deviazione standard mobile, come RewardOutput(normalizza=True)."""

    def __init__(self, tau=1000.0):
        self.tau, self.m, self.v = tau, None, None

    def __call__(self, y):
        if self.m is None:
            self.m = y.copy()
        x = y - self.m; self.m += x / self.tau
        self.v = x * x if self.v is None else self.v + (x * x - self.v) / self.tau
        return x / np.sqrt(self.v + 1e-4)


class Uscita:
    """Uno strato d'uscita (con la sua espansione, se la lettura la usa) che impara prova per prova."""

    def __init__(self, lettura, regola, cubo, uscita, n, pausa):
        self.f = REGOLE[regola]; self.lettura = lettura
        self.nome = dict(lettura=lettura, regola=regola, cubo=cubo, uscita=uscita, pausa=pausa)
        s = 10 * cubo + uscita
        self.E = Espansione(n, N_EXP, fan_in=FAN_IN, frazione=F_EXP, seed=5000 + s) if lettura != "cubo" else None
        self.c = PESO.get(lettura)
        n_in = n + N_EXP if self.c else (n if lettura == "cubo" else N_EXP)
        if self.c: self.ny, self.nh = Norma(), Norma()
        self.out = RewardOutput(n_in, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1,
                                normalizza=not self.c, seed=4000 + s)
        self.a1 = 2 * STIM + pausa; self.a0 = self.a1 - DEC
        self.Rbar, self.ok, self.ngate, self.per = {}, [], 0, {q: [] for q in SEQ}

    def prova(self, q, Y):
        giusta = self.f(q); acc = np.zeros(2); self.out.reset_trace()
        for t in range(len(Y)):
            y = Y[t]
            if self.E is not None:
                h = self.E.step(y)
                y = np.concatenate([self.c * self.ny(y), self.nh(h)]) if self.c else h
            dec = self.a0 <= t < self.a1
            a = self.out.step(y, dec)
            if dec:
                acc += a
            if t == self.a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                rb = self.Rbar.setdefault(q, 0.0)
                gate = float(rb <= -0.8); self.ngate += gate
                self.out.reward(R - rb, gate); self.Rbar[q] = rb + (R - rb) / 20.0
                self.ok.append(g); self.per[q].append(g)

    def risultato(self):
        okv = np.array(self.ok, float); P = len(okv)
        m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
        return dict(self.nome, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                    prove_al_90=int(np.argmax(m)) + BLK if m.any() else None, ultime_200=float(okv[-200:].mean()),
                    per_sequenza={q: float(np.mean(v[-50:])) for q, v in self.per.items()}, cancello=self.ngate / P)


def una_pausa(out, semi, prove, pausa, BatchSimulation):
    t0 = time.time(); L = 2 * STIM + pausa + FINE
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
    usc = [[Uscita(l, r, s, u, n, pausa) for l in LETTURE for r in REG for u in SEMI_USCITA] for s in semi]
    nl = min(NLETT, prove); a1 = 2 * STIM + pausa
    lett = np.zeros((B, nl, n), np.float32); lett_p = np.zeros((B, nl, n), np.float32)
    seqs = [[] for _ in semi]; attiv = [[] for _ in semi]; pick = np.arange(n)
    for i in range(prove):
        qs = [SEQ[rr.integers(4)] for rr in rrs]
        U = np.zeros((L, B, 2), np.float32)
        for b, q in enumerate(qs):
            U[:STIM, b, "AB".index(q[0])] = 1.0
            U[STIM + pausa:a1, b, "AB".index(q[1])] = 1.0
        Y = bs.run(L, U=U, masks=masks, pick=pick, chunk=L)["states"]           # B × L × n
        for b, q in enumerate(qs):
            Yb = Y[b].astype(np.float64)
            for o in usc[b]:
                o.prova(q, Yb)
            seqs[b].append(q); attiv[b].append(float(Y[b].mean()))
            if i >= prove - nl:
                lett[b, i - (prove - nl)] = Y[b, a1 - DEC:a1].mean(0)
                lett_p[b, i - (prove - nl)] = Y[b, STIM + pausa - DEC:STIM + pausa].mean(0)
        if (i + 1) % 100 == 0:
            print(f"semi {semi}, pausa {pausa}: prova {i + 1}/{prove}, {(time.time() - t0) / 60:.1f} min", flush=True)
    meta = dict(versione=versione(), hardware=hardware(), lato=LATO, prove=prove, rete="baseline 7 (configs/baseline7.toml)",
                secs=round(time.time() - t0, 1))

    def dp(X, lab):
        Xc = X - X.mean(0); sd = Xc.std(0); Xz = Xc[:, sd > 1e-6] / sd[sd > 1e-6]
        return dict(grezzo=round(dprime(Xc, lab), 2), normalizzato=round(dprime(Xz, lab), 2))

    res = []
    for b, s in enumerate(semi):
        qs = seqs[b][-nl:]
        lab = {r: np.array([REGOLE[r](q) == "X" for q in qs]) for r in REGOLE}
        cubo = dict(cubo=s, pausa=pausa, dprime={r: dp(lett[b], lab[r]) for r in REGOLE},
                    dprime_primo_fine_pausa=dp(lett_p[b], lab["primo"]),
                    attivita=float(np.mean(attiv[b][-50:])), vivi=float(bs.state(b).alive.mean()), **meta)
        with open(os.path.join(out, "cubi.jsonl"), "a") as fh:
            fh.write(json.dumps(cubo, ensure_ascii=False) + "\n")
        with open(os.path.join(out, "uscite.jsonl"), "a") as fh:
            for o in usc[b]:
                fh.write(json.dumps(dict(o.risultato(), **meta), ensure_ascii=False) + "\n")
        res.append(cubo)
    return res


def gruppo(args):
    """Un processo: i semi `semi` insieme sulla GPU `gpu`, una pausa dopo l'altra."""
    out, semi, prove, gpu = args
    if gpu is not None:
        os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
        os.environ.setdefault("XLA_PYTHON_CLIENT_MEM_FRACTION", "0.85")
    from autcell.jax_batch import BatchSimulation
    res = []
    for pausa in PAUSE:
        r = una_pausa(out, semi, prove, pausa, BatchSimulation)
        for c in r:
            print(f"cubo {c['cubo']}, pausa {pausa}: d′ " + ", ".join(f"{k} {v['grezzo']} ({v['normalizzato']})" for k, v in c["dprime"].items())
                  + f"; primo a fine pausa {c['dprime_primo_fine_pausa']['grezzo']}", flush=True)
        res += r
    return res


def tabella(OUT):
    C = [json.loads(l) for l in open(os.path.join(OUT, "cubi.jsonl"))]
    U = [json.loads(l) for l in open(os.path.join(OUT, "uscite.jsonl"))]
    print("| pausa | cubo | attività | vivi | d′ primo (norm.) | d′ primo a fine pausa (norm.) | d′ XOR (norm.) |")
    print("|---|---|---|---|---|---|---|")
    for c in sorted(C, key=lambda c: (c["pausa"], c["cubo"])):
        d = c["dprime"]; e = c["dprime_primo_fine_pausa"]
        print(f"| {c['pausa']} | {c['cubo']} | {c['attivita']:.3f} | {c['vivi']:.3f} | {d['primo']['grezzo']} ({d['primo']['normalizzato']}) | "
              f"{e['grezzo']} ({e['normalizzato']}) | {d['XOR']['grezzo']} ({d['XOR']['normalizzato']}) |")
    print("\n| pausa | lettura | regola | stabili (ultime 200 ≥ 0,9) | toccato il 90% | prove al 90% (mediana) | ultime 200 |")
    print("|---|---|---|---|---|---|---|")
    for p in sorted({u["pausa"] for u in U}):
        for l in LETTURE:
            for r in REG:
                rr = [u for u in U if (u["pausa"], u["lettura"], u["regola"]) == (p, l, r)]
                if not rr: continue
                q = [u["prove_al_90"] for u in rr if u["prove_al_90"] is not None]
                print(f"| {p} | {l} | {r} | {sum(u['ultime_200'] >= 0.9 for u in rr)} / {len(rr)} | {len(q)} / {len(rr)} | "
                      f"{int(np.median(q)) if q else '—'} | {np.mean([u['ultime_200'] for u in rr]):.2f} |")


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
    print(f"{len(jobs)} processi, semi {[j[1] for j in jobs]}, {prove} prove, lato {LATO}, pause {PAUSE}", flush=True)
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(len(jobs)) as p:
        for _ in p.imap_unordered(gruppo, jobs):
            pass
    tabella(OUT)
