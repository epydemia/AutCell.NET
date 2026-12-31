"""Esperimento 64, "Rall semplificato": attenuazione dendritica per sinapsi (docs/model.md §3.8).

Idea di Francesco Biancheri: l'equazione del cavo di Rall approssimata come ordine di grandezza,
base^livello, con il livello = generazione del ramo dendritico. Ogni sinapsi riceve a caso una
generazione g = 1…3 con probabilità ∝ 2^g; peso efficace w · base^(−g), con i fattori riscalati
a media 1 (synapse.rall_base, rall_generations, rall_seed). Base 1 = baseline 7.

Tre misure per ogni base (1; 1,1; 1,3; 1,6; 2), stessi 3 cubi (semi 0, 1, 2) a 16³:
  registra   stati della prova 62 (tre stimoli, 1.500 prove) con la base data;
  analizza   decodificatore ideale (prova 62) e lettura delta (prova 63, η 0,5 e 1) sugli 8 compiti;
  batteria   batteria della baseline 7, (S v2 + L)/2 con MC300 e spettro (ga11 con k 1,12 e
             normalizzazione), compiti base, accumulo, memoria, ritmo60, riposo.

Uso: python rall.py registra BASE STATI [semi]
     python rall.py analizza BASE STATI OUT
     python rall.py batteria OUT [basi] [semi] [processi]
"""
import os, sys, json, time, tomllib, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
P62 = os.path.join(HERE, "../2026-12-15-difficolta")
P63 = os.path.join(HERE, "../2026-12-30-regola-locale")
sys.path[:0] = [ROOT, P62, P63]
BASI = (1.0, 1.1, 1.3, 1.6, 2.0)
G = 3


# ----------------------------------------------------------------- 1. stati a tre stimoli
def registra(args):
    """registra3.registra della prova 62 con synapse.rall_base = base."""
    out, seed, prove, nproc, base, rseed = (tuple(args) + (None,))[:6]
    rseed = seed if rseed is None else rseed
    import registra3 as R3
    from autcell import Config, Simulation
    t0 = time.time()
    d = tomllib.load(open(os.path.join(ROOT, "configs/baseline7.toml"), "rb"))
    d["grid"]["shape"] = [R3.LATO] * 3; d["init"]["seed"] = seed; d["run"]["backend"] = "numba"
    d.setdefault("synapse", {}).update(rall_base=float(base), rall_generations=G, rall_seed=rseed)
    sim = Simulation(Config.from_dict(d))
    n = int(np.prod(sim.topo.shape))
    perm = np.random.default_rng(1000 + seed).permutation(n); k = int(R3.FRAC * n)
    ind = lambda idx: np.isin(np.arange(n), idx).astype(np.float32).reshape(sim.topo.shape)
    amp = R3.C_IN * sim.config.neuron.gain
    pat = {"A": ind(perm[:k]) * amp, "B": ind(perm[k:2 * k]) * amp}
    rr = np.random.default_rng(3000 + seed)
    for _ in range(R3.WARM):
        sim.ext = None; sim.step()
    X = np.lib.format.open_memmap(os.path.join(out, f"stati_s{seed}.npy"), "w+", np.float16, (prove, R3.L, n))
    qs = []
    for i in range(prove):
        q = R3.SEQ[rr.integers(len(R3.SEQ))]; qs.append(q)
        exts = sum(([pat[s]] * R3.STIM + [None] * R3.PAUSA for s in q), [])
        for t, e in enumerate(exts):
            sim.ext = e; sim.step()
            X[i, t] = sim.state.last_activity.reshape(-1)
    X.flush()
    np.save(os.path.join(out, f"seq_s{seed}.npy"), np.array(qs))
    meta = dict(seed=seed, prove=prove, base=base, generazioni=G, rall_seed=rseed, versione=R3.versione(), hardware=R3.hardware(nproc),
                secs=round(time.time() - t0, 1), attivita=float(X[-50:].astype(np.float32).mean()),
                vivi=float(sim.state.alive.mean()))
    json.dump(meta, open(os.path.join(out, f"meta_s{seed}.json"), "w"), ensure_ascii=False)
    return meta


# ----------------------------------------------------------------- 2. decodificatore e lettura delta
LETTURE = (("delta", 0.5), ("delta", 1.0), ("delta, cubo", 0.5), ("delta, cubo", 1.0))


def analizza(args):
    ST, cubo, uscita, base = args; t0 = time.time()
    import decodifica as D, regola_locale as RL
    res = []
    if uscita == 0:                                         # il decodificatore non dipende dall'uscita
        for r in D.lavora((ST, cubo)):
            res.append(dict(r, misura="decodificatore", base=base))
    F = RL.feature(ST, cubo, uscita); n = F.shape[1] - 1000
    qs = np.array([str(q) for q in np.load(os.path.join(ST, f"seq_s{cubo}.npy"))])
    perm = np.random.default_rng(6300 + 10 * cubo + uscita).permutation(len(qs))
    for cp, f in RL.COMPITI.items():
        g = np.array([0 if f(q) == "X" else 1 for q in qs])
        for regola, eta in LETTURE:
            Fr = F[:, :n] if regola == "delta, cubo" else F
            res.append(dict(misura="lettura", compito=cp, cubo=cubo, uscita=uscita, regola=regola, eta=eta, base=base,
                            **RL.misure(RL.impara(Fr, g, regola, eta), qs)))
        res.append(dict(misura="lettura", compito=cp, cubo=cubo, uscita=uscita, regola="mescolate", eta=1.0, base=base,
                        **RL.misure(RL.impara(F, g[perm], "delta", 1.0), qs)))
    for r in res: r["secs_analisi"] = round(time.time() - t0, 1)
    return res


# ----------------------------------------------------------------- 2b. decodificatore con poche prove
POCHE = (16, 32, 64, 128, 256)


def poche(args):
    """Decodificatore ridge allenato sulle prime n prove (λ scelto sulle 800–999, prova sulle 1.000–1.499).

    Il decodificatore della prova 62 con 1.000 prove è al tetto (1,00) su quasi tutti i compiti, quindi
    non può mostrare un miglioramento; con poche prove sì. Le feature sono quelle della cache della
    lettura (uscita 0: espansione con il seme 5000 + 10·cubo, come il decodificatore).
    """
    ST, cubo, base = args
    import decodifica as D, regola_locale as RL
    F = RL.feature(ST, cubo, 0).astype(np.float64); n = F.shape[1] - 1000
    qs = np.array([str(q) for q in np.load(os.path.join(ST, f"seq_s{cubo}.npy"))])
    acc = lambda p, t: float(np.mean(np.sign(p) == t))
    res = []
    for cp, f in RL.COMPITI.items():
        y = np.array([1.0 if f(q) == "X" else -1.0 for q in qs])
        for nome, X in (("cubo", F[:, :n]), ("cubo + espansione", F)):
            for k in POCHE:
                lam = max(D.LAMBDA, key=lambda l: acc(D.ridge(X[:k], y[:k], X[800:1000], l), y[800:1000]))
                res.append(dict(misura="poche", compito=cp, cubo=cubo, base=base, feature=nome, prove=k, lam=lam,
                                acc=acc(D.ridge(X[:k], y[:k], X[1000:], lam), y[1000:])))
    return res


# ----------------------------------------------------------------- 3. batteria della baseline 7
CUR_BASE = [1.0, 0]                                         # base e scarto del seme dei rami


def _batteria_setup():
    sys.path.insert(0, os.path.join(HERE, "../2026-12-11-ga-geni-nuovi"))
    import ga11
    nuovi = ga11._cfg_nuovi

    def cfg_rall(ind, seed):
        c = nuovi(ind, seed)
        c.synapse.rall_base, c.synapse.rall_generations, c.synapse.rall_seed = float(CUR_BASE[0]), G, int(seed) + CUR_BASE[1]
        return c.validate()
    ga11.ga10._cfg = cfg_rall
    return ga11


def batteria_job(j):
    ga11 = _batteria_setup()
    CUR_BASE[0], CUR_BASE[1] = j["base"], j.get("dr", 0)
    r = ga11.run_job(dict(genes=dict(ga11.SPENTO, norm=1.0, k=1.12), seed=j["seed"], task=j["task"],
                          out=j["out"], gk=j["gk"]))
    r.pop("genes", None)
    r.update(base=j["base"], generazioni=G, rall_dr=j.get("dr", 0))
    return r


if __name__ == "__main__":
    from multiprocessing import Pool
    cmd = sys.argv[1]
    if cmd == "registra":
        base, ST = float(sys.argv[2]), os.path.abspath(sys.argv[3]); os.makedirs(ST, exist_ok=True)
        semi = [int(s) for s in (sys.argv[4] if len(sys.argv) > 4 else "0,1,2").split(",")]
        prove = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
        dr = int(sys.argv[6]) if len(sys.argv) > 6 else 0        # controllo: rall_seed = seme + dr
        with Pool(len(semi)) as p:
            for m in p.imap_unordered(registra, [(ST, s, prove, len(semi), base, s + dr) for s in semi]):
                print(json.dumps(m, ensure_ascii=False), flush=True)
    elif cmd == "analizza":
        base, ST, OUT = float(sys.argv[2]), os.path.abspath(sys.argv[3]), os.path.abspath(sys.argv[4])
        os.makedirs(OUT, exist_ok=True)
        cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
        jobs = [(ST, c, u, base) for c, u in itertools.product(cubi, (0, 1))]
        t0 = time.time()
        with Pool(3) as p, open(os.path.join(OUT, "analisi.jsonl"), "a") as fh:
            for rr in p.imap_unordered(analizza, jobs):
                for r in rr:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                fh.flush()
                print(f"[{(time.time() - t0) / 60:.1f} min] base {base} cubo {rr[-1]['cubo']} uscita {rr[-1]['uscita']}", flush=True)
    elif cmd == "poche":                                 # python rall.py poche OUT BASE:STATI ...
        OUT = os.path.abspath(sys.argv[2])
        jobs = [(os.path.abspath(os.path.expanduser(a.split(":", 1)[1])), c, float(a.split(":", 1)[0]))
                for a in sys.argv[3:] for c in (0, 1, 2)]
        with Pool(3) as p, open(os.path.join(OUT, "poche.jsonl"), "a") as fh:
            for rr in p.imap_unordered(poche, jobs):
                for r in rr:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                fh.flush(); print(f"base {rr[0]['base']} cubo {rr[0]['cubo']} fatto", flush=True)
    elif cmd == "batteria":
        OUT = os.path.abspath(sys.argv[2]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
        basi = [float(b) for b in sys.argv[3].split(",")] if len(sys.argv) > 3 else BASI
        semi = [int(s) for s in sys.argv[4].split(",")] if len(sys.argv) > 4 else (0, 1, 2)
        nproc = int(sys.argv[5]) if len(sys.argv) > 5 else 3
        dr = int(sys.argv[6]) if len(sys.argv) > 6 else 0        # controllo: rall_seed = seme + dr
        ga11 = _batteria_setup()
        fn = os.path.join(OUT, "batteria.jsonl")
        fatti = set()
        if os.path.exists(fn):
            fatti = {(r["base"], r["seed"], r["task"]) for r in map(json.loads, open(fn))}
        jobs = [dict(base=b, seed=s, task=t, out=OUT, gk=f"rall{b:g}" + (f"r{dr}" if dr else ""), dr=dr)
                for b in basi for s in semi for t in ga11.TASKS if (b, s, t) not in fatti]
        jobs.sort(key=lambda j: -ga11.LEN[j["task"]])
        t0 = time.time()
        with Pool(nproc, maxtasksperchild=1) as p, open(fn, "a") as fh:
            for r in p.imap_unordered(batteria_job, jobs):
                fh.write(json.dumps(r, ensure_ascii=False, default=float) + "\n"); fh.flush()
                print(f"[{(time.time() - t0) / 60:.1f} min] base {r['base']} seme {r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
