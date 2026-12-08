"""Esperimento 34, moduli isolati e lettura per modulo (bRain, fase B).

Uso: python isolamento.py CARTELLA_OUT [processi]   (riprende da sola)
     python isolamento.py --conta                    (solo il conteggio delle sinapsi tagliate)

Perché: nelle prove 31–33 la rete a due moduli (lastra veloce dalla rete breve, lastra lenta
dalla rete lunga del GA) batte entrambe le reti pure. Due domande:
  1. i due moduli si aiutano attraverso le sinapsi che passano il confine, o il guadagno
     viene solo dal lettore che legge entrambi? → variante "isolati": tutte le sinapsi fra
     un neurone veloce e uno lento (locali e lontane, nei due versi) azzerate alla nascita;
     con Hebb una sinapsi a 0 resta 0. Controllo "taglio casuale": lo stesso numero di
     sinapsi azzerate a caso dentro i moduli, per separare l'effetto del confine da quello
     di avere meno sinapsi.
  2. che cosa porta ciascun modulo? → oltre al lettore solito (gli stessi neuroni delle
     prove 31–33, quindi la stessa misura) si leggono, nello stesso run, altrettanti
     neuroni presi solo dalla lastra veloce e altrettanti solo dalla lenta. La lettura non
     tocca la dinamica: il lettore "tutti" dei moduli intatti deve ridare i numeri della
     prova 32 (controllo).

Moduli 50/50 a 32³, semi 0–1, batteria delle prove 29–33 (S v2 + L).
"""
import os, sys, json, time, fcntl
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-08-due-popolazioni"))
import popolazioni as P
from popolazioni import ga9, TASKS, LEN, lunghi, ga5, eeg, versione, hardware, autcell
from autcell.analysis.tasks import capacity_scores, short_score_v2

VARIANTS = {"moduli 50": "intatti", "moduli 50 isolati": "isolati", "moduli 50 taglio casuale": "casuale"}
SEEDS = (0, 1)
LATO = int(os.environ.get("ISO_LATO", 32))   # ISO_LATO=16 con GA9_T per una prova rapida
TAGLIO = None   # "intatti" | "isolati" | "casuale", impostato per ogni job


class Tagliata(P.Mista):
    """Mista con le sinapsi fra i due moduli azzerate (o lo stesso numero a caso dentro i moduli)."""

    def __init__(self, cfg, state=None):
        super().__init__(cfg, state)
        if state is not None or P.SPEC is None or TAGLIO in (None, "intatti"):
            return
        self.n_tagli = taglia(self.state.w, self.topo, self.fast, TAGLIO, cfg.init.seed)


def cross_masks(topo, fast):
    """Per ogni sinapsi a: True dove presinaptico e postsinaptico stanno in moduli diversi."""
    f = fast.astype(np.float32)
    return [topo.shift(f, d) != f for d in topo.offsets]


def taglia(w, topo, fast, kind, seed):
    cross = cross_masks(topo, fast)
    n = 0
    if kind == "isolati":
        for a, c in enumerate(cross):
            n += int((w[a][c] != 0).sum()); w[a][c] = 0.0
        return n
    # casuale: tante sinapsi non nulle quante ne taglierebbe "isolati", scelte a caso fra
    # quelle non nulle dentro i moduli, con la stessa ripartizione fra locali e lontane
    rng = np.random.default_rng([int(seed), 0xC0, 7])
    for sel in (range(topo.n_local), range(topo.n_local, topo.K)):
        k = sum(int((w[a][cross[a]] != 0).sum()) for a in sel)
        cand = [(a, np.flatnonzero(((w[a] != 0) & ~cross[a]).reshape(-1))) for a in sel]
        tot = np.concatenate([np.full(len(ix), a) for a, ix in cand]) if cand else np.empty(0, int)
        pos = np.concatenate([ix for a, ix in cand]) if cand else np.empty(0, int)
        pick = rng.choice(len(tot), size=k, replace=False)
        for a in sel:
            m = tot[pick] == a
            w[a].reshape(-1)[pos[pick][m]] = 0.0
        n += k
    return n


ga9.Simulation = Tagliata
lunghi.Simulation = Tagliata


def picks(base_pick, pool, fast_flat, n):
    """Il lettore solito e due lettori dello stesso numero di neuroni, uno per modulo."""
    rng = np.random.default_rng(1)
    pv = rng.permutation(pool[fast_flat[pool]])[:n]
    pl = rng.permutation(pool[~fast_flat[pool]])[:n]
    return dict(tutti=base_pick, veloce=pv, lenta=pl)


def run_base(ind, seed, out, tag):
    """Come ga9.run_base, con i tre lettori sugli stessi stati."""
    sim = ga9.Simulation(ga9.rv.config(ind, seed)); shape = sim.topo.shape; n_all = int(np.prod(shape))
    win = ga9.input_weights(shape, ga9.FRAC, 0); quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(n_all)[:ga9.N_READ]
    pk = picks(pick, np.arange(n_all), sim.fast.reshape(-1), ga9.N_READ)
    allp = np.concatenate(list(pk.values())); N = ga9.N_READ
    amp = ga9.C_IN * ind["gain"]; T = LEN["base"] - ga9.WARM
    u, shift = ga9.safe_input(seed, LEN["base"])
    X = np.empty((T, len(allp)), np.float32); mq = np.empty(T, np.float32)
    for t in range(LEN["base"]):
        sim.ext = (amp * u[t]) * win
        sim.step()
        if t >= ga9.WARM:
            a = sim.state.last_activity.reshape(-1); X[t - ga9.WARM] = a[allp]; mq[t - ga9.WARM] = a[quiet].mean()
    frozen = float((X[:, :N].std(axis=0) < 1e-6).mean()); alive = float(sim.state.alive.mean())
    res = {}
    for i, k in enumerate(pk):
        with open(os.path.join(ga9.HERE, ".lettori.lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            c = capacity_scores(np.ascontiguousarray(X[:, i * N:(i + 1) * N]), u[ga9.WARM:], 0,
                                max_delay=min(300, T // 10), nl_delay=20)
        res[k] = dict({q: v for q, v in c.items() if q != "r2"}, r2=[round(v, 4) for v in c["r2"]], S2=short_score_v2(c))
    del X
    x = mq[-ga9.EEG_N:]
    np.save(os.path.join(out, "tracce", f"{tag}_s{seed}_base.npy"), x)
    e = eeg(x.astype(float))
    return dict(res["tutti"], per_modulo=dict(veloce=res["veloce"], lenta=res["lenta"]), u_shift=shift,
                frozen=frozen, alive=alive, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)),
                act=float(x.mean()), n_tagli=getattr(sim, "n_tagli", 0))


def run_task(task, ind, seed):
    """Come lunghi.run_task (senza riscaldamento), con i tre lettori sugli stessi stati."""
    L, LT = lunghi, lunghi.LT
    sim = L.Simulation(L.alfa.config(ind, seed)); shape = sim.topo.shape; g = ind["gain"]
    T = L.length(task); rng = np.random.default_rng(seed + 1000 + L.TASKS.index(task))
    white = lambda: rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    if task == "accumulo":
        fr, sg, amps = (0.1, 0.1), (False, False), (L.EV * g, L.EV * g)
        U = LT.clicks(T, rng)
    elif task == "memoria":
        fr, sg, amps = (0.2, .05, .05, .05, .05), (True,) + (False,) * 4, (L.C_IN * g,) + (L.EV * g,) * 4
        Uc, label, since = LT.cues(T, rng); U = np.concatenate([white(), Uc], axis=1)
    elif task.startswith("ritmo"):
        fr, sg, amps = (0.1,), (False,), (L.EV * g,)
        U, phase, part = LT.rhythm(T, int(task[5:]), rng)
    masks = LT.channel_masks(shape, fr, 0, signed=sg)
    quiet = np.flatnonzero(sum((m != 0) for m in masks).reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(quiet)[:L.N_READ]
    pk = picks(pick, quiet, sim.fast.reshape(-1), L.N_READ)
    allp = np.concatenate(list(pk.values())); N = L.N_READ
    states, mq = LT.drive_channels(sim, U, masks, amps, allp, quiet)

    def score(S):
        if task == "accumulo": return LT.score_accumulation(S, U, L.T0)
        if task == "memoria": return LT.score_working_memory(S, label, since, L.T0)
        return LT.score_rhythm(S, phase, part, L.T0)
    res = {}
    for i, k in enumerate(pk):
        S = np.ascontiguousarray(states[:, i * N:(i + 1) * N])
        res[k] = score(S); res[k]["controllo"] = score(np.roll(S, T // 2, axis=0))
    x = mq[-L.EEG_N:].astype(float)
    S = states[:, :N]
    return res, x, dict(alive=float(sim.state.alive.mean()), frozen=float((S[L.T0:].std(axis=0) < 1e-6).mean()),
                        n_tagli=getattr(sim, "n_tagli", 0))


def run_job(j):
    global TAGLIO
    t0 = time.time(); s, task, out = j["seed"], j["task"], j["out"]
    P.SPEC = ("moduli", 0.5); TAGLIO = VARIANTS[j["nome"]]; ga5.SIDE = LATO
    ind = dict(ga9.to_ind(P.SLOW), lato=LATO)
    tag = f"{TAGLIO}_{LATO}"
    r = dict(nome=j["nome"], spec=P.SPEC, taglio=TAGLIO, seed=s, task=task, lato=LATO)
    if task == "base":
        r.update(run_base(ind, s, out, tag))
    else:
        res, x, extra = run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{tag}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(res["tutti"], per_modulo=dict(veloce=res["veloce"], lenta=res["lenta"]), **extra, bianco=e,
                 eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def conta():
    """Quante sinapsi taglia l'isolamento, a 16³ e 32³ (semi 0–1), senza simulare."""
    global TAGLIO
    P.SPEC = ("moduli", 0.5)
    for lato in (16, 32):
        ga5.SIDE = lato
        ind = dict(ga9.to_ind(P.SLOW), lato=lato)
        for s in SEEDS:
            for kind in ("isolati", "casuale"):
                TAGLIO = kind
                sim = Tagliata(ga9.rv.config(ind, s)); w = sim.state.w; t = sim.topo
                nz_loc = int((w[:t.n_local] != 0).sum()); nz_lon = int((w[t.n_local:] != 0).sum())
                print(f"{lato}³ s{s} {kind}: tagliate {sim.n_tagli} sinapsi; restano {nz_loc} locali e "
                      f"{nz_lon} lontane non nulle", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--conta":
        conta(); sys.exit()
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", cicli=LEN,
                veloce=dict(gk=P.GK_FAST, geni=P.FAST), lenta=dict(gk=P.GK_SLOW, geni=P.SLOW),
                punteggio="(S v2 + L)/2 per seme", eeg_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "isolamento.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(nome=n, seed=s, task=t, out=OUT) for n in VARIANTS for s in SEEDS for t in TASKS]
    jobs = [j for j in jobs if (j["nome"], j["seed"], j["task"]) not in done]
    jobs.sort(key=lambda j: -LEN[j["task"]])
    print("META", json.dumps(meta, ensure_ascii=False, default=str), flush=True)
    print(f"{len(jobs)} run da fare ({len(done)} già fatti), {nproc} processi", flush=True)
    with Pool(nproc) as pool, open(path, "a") as fc:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            pm = r["per_modulo"]
            if r["task"] == "base":
                extra = (f"S2 {r['S2']:.3f} MC300 {r['mc300']:.1f} | veloce S2 {pm['veloce']['S2']:.3f} "
                         f"| lenta S2 {pm['lenta']['S2']:.3f}")
            elif r["task"] == "ritmo60":
                extra = (f"R_off {r['rhythm_R_off']:.3f} | veloce {pm['veloce']['rhythm_R_off']:.3f} "
                         f"| lenta {pm['lenta']['rhythm_R_off']:.3f}")
            else:
                extra = ""
            print(f"[{time.strftime('%H:%M:%S')}] {r['nome']} s{r['seed']} {r['task']} {extra} tagli {r['n_tagli']} "
                  f"EEG {r['eeg']:.2f} {r['secs']:.0f}s", flush=True)
    print("FINE", flush=True)
