"""Esperimento 31, "due popolazioni" (bRain, fase B): una popolazione veloce e una lenta nello
stesso cubo.

Uso: python popolazioni.py CARTELLA_OUT [processi]   (riprende da sola)
     GA9_T=N: prova rapida (compiti accorciati a N cicli).

Perché: il GA con i ritardi (prova 29) ha trovato due famiglie che si dividono il lavoro. La
"breve" (feb3ad04b4: guadagno 3,88, inibizione 0,58, α 0,36–1, η 0,64, J4 M2) ha la memoria
breve migliore (S v2 0,91) ma perde il ritmo; la "lunga" (52d21b97b9: guadagno 6,43,
inibizione 0,50, α 0,039–0,49, η 0,58, J4 M5) tiene la memoria lunga (L 0,94) con S v2 0,68.
Nel cervello convivono circuiti con costanti di tempo diverse: qui si mettono le due reti
nello stesso cubo e si guarda se il lettore unico prende il meglio di entrambe.

Costruzione: la configurazione è quella della rete lunga (J4 M5). Nei neuroni della
popolazione veloce si sostituiscono guadagno e η (``Simulation.gain_map``/``th_rate_map``),
α (estratto log-uniforme in 0,36–1), la frazione inibitoria (segno per neurone
presinaptico, principio di Dale come in ``init_state``) e si azzerano 3 delle 5 connessioni
lontane entranti (una sinapsi a 0 resta 0 con Hebb). La corrente d'ingresso di ogni neurone
è proporzionale al suo guadagno, come nelle reti pure (ampiezza C_IN · guadagno).

Varianti (VARIANTS): mista 50/50 (neuroni a caso), moduli 50/50 (due metà del cubo lungo x),
mista 25% e 75% veloci. Batteria come la prova 29 (S v2 + L, 16³), semi 0–5; le reti pure
hanno già gli stessi run nelle prove 29 (semi 0–1) e 30 (semi 2–5). Controllo: la rete lunga
pura sul seme 0 nel compito ritmo60, rifatta con il codice nuovo, deve dare lo stesso numero
della prova 29.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
GA = os.path.join(HERE, "../2026-12-07-ga-ritardi")
sys.path.insert(0, GA)
import ga9
from ga9 import TASKS, LEN, gkey, lunghi, ga5, eeg, versione, hardware, autcell
from autcell import Simulation as _Sim

SEEDS = (0, 1, 2, 3, 4, 5)
GK_FAST, GK_SLOW = "feb3ad04b4", "52d21b97b9"
VARIANTS = {"mista 50": ("mista", 0.5), "moduli 50": ("moduli", 0.5), "mista 25": ("mista", 0.25), "mista 75": ("mista", 0.75)}


def genes():
    A = {}
    for l in open(os.path.join(GA, "ga9/generazioni.jsonl")):
        for x in json.loads(l)["pop"]:
            A[x["gk"]] = x["genes"]
    return A[GK_FAST], A[GK_SLOW]


FAST, SLOW = genes()
SPEC = None    # popolazioni della simulazione da costruire: (tipo, frazione veloce) o None (rete pura)


def amin(g):
    return g["alpha"] * g["ratio"] if g["ratio"] < 0.9 else g["alpha"]


def fast_mask(shape, kind, frac, seed):
    if kind == "moduli":
        m = np.zeros(shape, bool); m[: int(round(frac * shape[0]))] = True
        return m
    rng = np.random.default_rng([int(seed), 0xB0B])
    n = int(np.prod(shape)); m = np.zeros(n, bool); m[rng.permutation(n)[: int(round(frac * n))]] = True
    return m.reshape(shape)


class Mista(_Sim):
    """Simulation con due popolazioni (SPEC); con SPEC = None è la rete pura della configurazione."""

    def __init__(self, cfg, state=None):
        self._amp = None
        super().__init__(cfg, state)
        if SPEC is None:
            return
        kind, frac = SPEC; shape = self.topo.shape; seed = cfg.init.seed
        f = fast_mask(shape, kind, frac, seed); self.fast = f
        rng = np.random.default_rng([int(seed), 0xB0B, 1])
        self.gain_map = np.where(f, FAST["gain"], SLOW["gain"]).astype(np.float32)
        self.th_rate_map = np.where(f, FAST["eta"], SLOW["eta"]).astype(np.float32)
        a_f = np.exp(rng.uniform(np.log(amin(FAST)), np.log(FAST["alpha"]), shape))
        self.alpha = np.where(f, a_f, self.alpha).astype(np.float32)
        if self._stepper is not None:
            self._stepper.alpha = np.ascontiguousarray(self.alpha)
        if state is None:
            w = self.state.w; t = self.topo
            r = np.where(f, FAST["inh"], SLOW["inh"])
            sign = np.where(rng.random(shape) < r, -1.0, 1.0).astype(np.float32)
            for a, d in enumerate(t.offsets):
                w[a] = np.abs(w[a]) * t.shift(sign, d)
            keep = int(FAST["long"])
            for a in range(t.n_local + keep, t.K):
                w[a][f] = 0.0
        self._amp = (self.gain_map / np.float32(cfg.neuron.gain)).astype(np.float32)

    @property
    def ext(self):
        return self._ext_v

    @ext.setter
    def ext(self, v):
        self._ext_v = v if (v is None or getattr(self, "_amp", None) is None) else v * self._amp


ga9.Simulation = Mista
lunghi.Simulation = Mista


def run_job(j):
    global SPEC
    t0 = time.time(); s, task, out = j["seed"], j["task"], j["out"]
    SPEC = VARIANTS.get(j["nome"]); ga5.SIDE = 16
    ind = ga9.to_ind(SLOW)
    tag = j["nome"].replace(" ", "")
    r = dict(nome=j["nome"], spec=SPEC, seed=s, task=task)
    if task == "base":
        r.update(ga9.run_base(ind, s, out, tag))
    else:
        sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{tag}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", lato=16, cicli=LEN,
                veloce=dict(gk=GK_FAST, geni=FAST), lenta=dict(gk=GK_SLOW, geni=SLOW),
                punteggio="(S v2 + L)/2 per seme", eeg_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "popolazioni.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(nome="controllo lunga pura", seed=0, task="ritmo60", out=OUT)]
    jobs += [dict(nome=n, seed=s, task=t, out=OUT) for n in VARIANTS for s in SEEDS for t in TASKS]
    jobs = [j for j in jobs if (j["nome"], j["seed"], j["task"]) not in done]
    jobs.sort(key=lambda j: -LEN[j["task"]])
    print("META", json.dumps(meta, ensure_ascii=False, default=str), flush=True)
    print(f"{len(jobs)} run da fare ({len(done)} già fatti), {nproc} processi", flush=True)
    with Pool(nproc) as pool, open(path, "a") as fc:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            extra = f"S2 {r['S2']:.3f} MC300 {r['mc300']:.1f} C2 {r['c2']:.0f}" if r["task"] == "base" else ""
            if r["task"] == "ritmo60": extra = f"R_off {r['rhythm_R_off']:.3f}"
            print(f"[{time.strftime('%H:%M:%S')}] {r['nome']} s{r['seed']} {r['task']} {extra} EEG {r['eeg']:.2f} {r['secs']:.0f}s", flush=True)
    print("FINE", flush=True)
