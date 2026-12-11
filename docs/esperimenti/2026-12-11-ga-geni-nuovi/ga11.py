"""Esperimento 49, "GA sui geni nuovi": la baseline 6 con le aggiunte M2–M5 del modello completo
(NMDA, normalizzazione, connessioni lontane per neurone, plasticità a breve termine), con le
intensità cercate da un GA invece che prese dalla letteratura.

Uso: GA10_BACKEND=jax GA10_LATO=32 python ga11.py CARTELLA_OUT [processi] [generazioni]   (Kaggle; riprende da sola)
     GA10_LATO=16 python ga11.py CARTELLA_OUT 3 [generazioni]                                (Pi, Numba)
     python ga11.py CARTELLA_OUT --conferma [processi]   le prime quattro reti e la baseline 6 sui semi 2–5
     GA9_T=N: prova rapida (compiti accorciati a N cicli).
Su Kaggle: kaggle_ga11.ipynb (un processo per GPU).

Perché: le prove 39–43 hanno provato ogni aggiunta con i valori tipici della letteratura. Nessuna
batte la baseline 6, ma quasi tutte cambiano qualcosa di preciso: NMDA alza la memoria breve
(MC300 69,6) e abbassa la memoria di lavoro; la normalizzazione fa il contrario (L 0,62); le
lontane per neurone con λ 2 danno un piccolo guadagno (0,773 contro 0,766); la STP che facilita,
con il guadagno ricorrente corretto (k ≈ 0,69), porta MC300 al record 81,7 ma toglie la memoria di
lavoro. Insieme con i valori fissi si danneggiano (prova 42). Un GA può trovare intensità
intermedie e combinazioni che a mano non sono state provate.

Geni (10), sopra i geni della baseline 6 che restano fissi:
- k [0,5, 1,5] (log): moltiplica il guadagno solo ricorrente (l'ingresso dei compiti resta quello
  della baseline 6, come nella prova 41). Serve soprattutto alla STP, che cambia il guadagno
  effettivo delle sinapsi; senza STP è una correzione fine del guadagno.
- nmda [0, 0,3]: frazione ρ della corrente NMDA (sotto 0,02 NMDA è spenta); nmda_a [0,01, 0,3]
  (log): α_s, la velocità della componente lenta.
- norm [0, 1]: normalizzazione dei pesi accesa sopra 0,5 (target automatici, prova 39).
- lont [0, 1]: connessioni lontane per neurone sopra 0,5 (sennò condivise, come la baseline 6);
  lont_l [0, 4]: λ della distanza (0 uniforme).
- stp [0, 1]: plasticità a breve termine accesa sopra 0,5; U [0,05, 0,6] (log), τ_f [10, 300]
  (log), τ_d [5, 100] (log), in cicli. Copre la facilitazione (U basso, τ_f lungo) e la
  depressione (U alto, τ_d lungo).
Gli interruttori sono geni continui con una soglia: così incrocio e mutazione li trattano come
gli altri, e i geni di un'aggiunta spenta restano latenti e possono servire quando si riaccende.

Fitness: come la prova 37, media − deviazione standard sui semi 0 e 1 di (S v2 + L)/2 (ritmo v2).
Ogni rete fa anche il compito "riposo" della prova 38 (nessun ingresso: m, congelamento, EEG):
è solo una misura, non entra nella fitness (le capacità sono l'obiettivo principale, l'EEG il
secondario). Popolazione 14, 4 élite, torneo 3, incrocio e mutazione della prova 29.
Generazione 0: la baseline 6, le cinque varianti più utili delle prove 39–43 e 8 reti casuali.
"""
import os, sys, json, time, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-09-rumore"))
import numpy as np
import rumore as R                                    # compito "riposo" (prova 38) e geni della baseline 6
from rumore import ga10, ga9, LATO, BACKEND
import ga7
from ga7 import gkey, rnd, crossover, mutate
P = ga10.P

GENI = {"k": ("log", 0.5, 1.5), "nmda": ("f", 0.0, 0.3), "nmda_a": ("log", 0.01, 0.3), "norm": ("f", 0.0, 1.0),
        "lont": ("f", 0.0, 1.0), "lont_l": ("f", 0.0, 4.0), "stp": ("f", 0.0, 1.0), "U": ("log", 0.05, 0.6),
        "tau_f": ("log", 10.0, 300.0), "tau_d": ("log", 5.0, 100.0)}
ga7.GENES.clear(); ga7.GENES.update(GENI)          # incrocio e mutazione lavorano solo sui geni nuovi
SEEDS = (0, 1)
SEEDS_CONF = (2, 3, 4, 5)
POP, ELITE, TOUR = 14, 4, 3
TASKS = R.TASKS                                       # base, accumulo, memoria, ritmo60, riposo
LEN = R.LEN
B6 = R.b6()                                           # geni della baseline 6 (fissi)

SPENTO = dict(k=1.0, nmda=0.0, nmda_a=0.05, norm=0.0, lont=0.0, lont_l=0.0, stp=0.0, U=0.1, tau_f=150.0, tau_d=20.0)
REF = {
    "baseline 6": dict(SPENTO),
    "lontane λ 2": dict(SPENTO, lont=1.0, lont_l=2.0),                         # prova 39: 0,773
    "NMDA ρ 0,1": dict(SPENTO, nmda=0.1),                                       # prova 42: 0,744
    "normalizzazione": dict(SPENTO, norm=1.0),                                  # prova 39: L 0,62
    "STP facilita k 0,69": dict(SPENTO, stp=1.0, k=0.69),                       # prova 43: MC300 76,9
    "lontane λ 2 + NMDA ρ 0,1": dict(SPENTO, lont=1.0, lont_l=2.0, nmda=0.1),
}


def fix(g):
    return {k: float(min(max(v, GENI[k][1]), GENI[k][2])) for k, v in g.items()}


def accese(g):
    """Le sezioni della configurazione da cambiare per questi geni."""
    o = {}
    if g["nmda"] >= 0.02:
        o["synapse"] = dict(nmda=True, nmda_fraction=round(g["nmda"], 4), nmda_alpha=round(g["nmda_a"], 4))
    if g["stp"] > 0.5:
        o.setdefault("synapse", {}).update(stp=True, U=round(g["U"], 4), tau_f=round(g["tau_f"], 2), tau_d=round(g["tau_d"], 2))
    if g["norm"] > 0.5:
        o["plasticity.normalize"] = dict(enabled=True)
    if g["lont"] > 0.5:
        o["grid"] = dict(long_mode="per_neuron", long_lambda=round(g["lont_l"], 3))
    return o


CUR = dict(SPENTO)                                    # geni nuovi della rete in costruzione (uno per processo)
_base_cfg = R._orig_cfg


def _cfg_nuovi(ind, seed):
    c = _base_cfg(ind, seed)
    for sec, vals in accese(CUR).items():
        obj = c
        for part in sec.split("."):
            obj = getattr(obj, part)
        for k, v in vals.items():
            setattr(obj, k, v)
    return c.validate()


ga10._cfg = _cfg_nuovi                                # usato da ga10._config (Numba) e da ga10._jax_net (JAX)
_init = P.Mista.__init__


def _init_k(self, cfg, state=None):
    """k moltiplica solo il guadagno ricorrente: la corrente d'ingresso dei compiti (∝ guadagno in Mista) resta quella."""
    _init(self, cfg, state)
    K = float(CUR["k"])
    if K != 1.0 and getattr(self, "gain_map", None) is not None and self._amp is not None:
        self.gain_map = (self.gain_map * np.float32(K)).astype(np.float32)
        self._amp = (self._amp / np.float32(K)).astype(np.float32)


P.Mista.__init__ = _init_k


def run_job(j):
    CUR.clear(); CUR.update(j["genes"])
    t0 = time.time(); g, s, task, out, gk = j["genes"], j["seed"], j["task"], j["out"], j["gk"]
    if task == "riposo":
        r = dict(gk=gk, seed=s, task=task, **R.run_rest(B6, s, out, gk))
    else:
        r = ga10.run_job(dict(genes=B6, gk=gk, seed=s, task=task, out=out))
    r.update(genes=g, accese=accese(g), cicli=LEN[task], secs=round(time.time() - t0, 1))
    if "nome" in j:
        r["nome"] = j["nome"]
    return r


def cost(j):
    g = j["genes"]
    return LEN[j["task"]] * (1 + 0.3 * (g["stp"] > 0.5) + 0.2 * (g["nmda"] >= 0.02))


def score(rr):
    """(S v2 + L)/2 e le sue parti per un seme (dizionario compito → run)."""
    return ga10.seed_score({t: rr[t] for t in ga10.TASKS})


def descr(g):
    a = accese(g); p = [f"k {g['k']:.2f}"]
    if "nmda" in a.get("synapse", {}): p.append(f"NMDA ρ {g['nmda']:.2f} α {g['nmda_a']:.3f}")
    if "stp" in a.get("synapse", {}): p.append(f"STP U {g['U']:.2f} τf {g['tau_f']:.0f} τd {g['tau_d']:.0f}")
    if "plasticity.normalize" in a: p.append("norm")
    if "grid" in a: p.append(f"lontane λ {g['lont_l']:.1f}")
    return ", ".join(p)


def _pool(nproc):
    from multiprocessing import Pool
    pool_args = {}
    if BACKEND == "jax":
        import multiprocessing as mp
        q = mp.Manager().Queue()
        for i in range(nproc): q.put(str(i))
        pool_args = dict(initializer=ga10._gpu_init, initargs=(q,))
    return Pool(nproc, **pool_args)


def _gpus():
    import subprocess
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.split("\n")
    except FileNotFoundError:
        g = []
    return [x for x in g if x.strip()]


def _meta(nproc):
    if BACKEND == "jax":
        import importlib.metadata as im
        gp = _gpus() or ["cpu"]
        hw = f"{len(gp)} × {gp[0]}, JAX {im.version('jax')}, {nproc} processi (uno per GPU), BatchSimulation B 1 chunk 64"
    else:
        hw = ga9.hardware(nproc)
    return dict(versione=ga9.versione(), hardware=hw, backend=BACKEND, lato=LATO, rete=f"baseline 6 ({R.GK_B6}) + geni nuovi",
                fitness="media − dev. std su 2 semi di (S v2 + L)/2, ritmo v2; riposo solo misura")


def conferma(OUT, nproc):
    """Le prime quattro reti dell'ultima generazione e la baseline 6, semi 2–5."""
    gens = [json.loads(l) for l in open(os.path.join(OUT, "generazioni.jsonl"))]
    nets = {f"{i + 1}ª": r["genes"] for i, r in enumerate(gens[-1]["pop"][:4])}
    nets["baseline 6"] = dict(SPENTO)
    C = os.path.join(OUT, "conferma"); os.makedirs(os.path.join(C, "tracce"), exist_ok=True)
    cpath = os.path.join(C, "run.jsonl")
    done = {(r["nome"], r["seed"], r["task"]) for r in map(json.loads, open(cpath))} if os.path.exists(cpath) else set()
    jobs = [dict(genes=g, gk=gkey(g), seed=s, task=t, out=C, nome=n) for n, g in nets.items() for s in SEEDS_CONF
            for t in TASKS if (n, s, t) not in done]
    jobs.sort(key=lambda j: -cost(j))
    meta = _meta(nproc); t0 = time.time()
    print(f"conferma: {len(jobs)} run da fare", flush=True)
    with _pool(nproc) as pool, open(cpath, "a") as fh:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta); fh.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['nome']} s{r['seed']} {r['task']} ({r['secs']:.0f} s)", flush=True)
    tabella_conferma(OUT)


def tabella_conferma(OUT):
    rows = [json.loads(l) for l in open(os.path.join(OUT, "conferma", "run.jsonl"))]
    by, gg = {}, {}
    for r in rows:
        by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r; gg[r["nome"]] = r["genes"]
    print("| rete | semi | (S v2 + L)/2 | seme peggiore | S v2 | L | MC300 | acc | mem. lavoro | ritmo v2 | riposo: m | EEG riposo | geni |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in sorted(gg, key=lambda n: (n == "baseline 6", n)):
        rr = [by[(n, s)] for s in SEEDS_CONF if all(t in by.get((n, s), {}) for t in TASKS)]
        if not rr: continue
        sc = [score(x) for x in rr]
        m = lambda v, d=2: f"{np.mean(v):.{d}f}"
        print(f"| {n} | {len(sc)} | {m([x[0] for x in sc], 3)} | {min(x[0] for x in sc):.3f} | {m([x[1] for x in sc])} | "
              f"{m([x[2] for x in sc])} | {m([x['base']['mc300'] for x in rr], 1)} | {m([x[3]['acc400'] for x in sc])} | "
              f"{m([x[3]['wm'] for x in sc])} | {m([x[3]['ritmo'] for x in sc])} | {m([x['riposo']['m'] for x in rr], 3)} | "
              f"{m([x['riposo']['eeg'] for x in rr])} | {descr(gg[n])} |")


def main():
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    if "--conferma" in sys.argv:
        a = [x for x in sys.argv[2:] if x != "--conferma"]
        conferma(OUT, int(a[0]) if a else max(1, len(_gpus())) if BACKEND == "jax" else 3); return
    if "--tabella-conferma" in sys.argv:
        tabella_conferma(OUT); return
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else (max(1, len(_gpus())) if BACKEND == "jax" else 3)
    NGEN = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    meta = _meta(nproc)
    cpath, gpath = os.path.join(OUT, "run.jsonl"), os.path.join(OUT, "generazioni.jsonl")
    cache = {}
    if os.path.exists(cpath):
        for r in map(json.loads, open(cpath)):
            cache[(r["gk"], r["seed"], r["task"])] = r
    gens = [json.loads(l) for l in open(gpath)] if os.path.exists(gpath) else []
    print("META", json.dumps(meta, ensure_ascii=False, default=str), f"| run in cache {len(cache)}, generazioni fatte {len(gens)}", flush=True)

    def rr(g, s): return {t: cache[(gkey(g), s, t)] for t in TASKS}

    def fitness(g):
        p = [score(rr(g, s))[0] for s in SEEDS]
        f = float(np.mean(p) - np.std(p))
        return f if np.isfinite(f) else -1.0          # un run guasto (nan) non deve vincere l'ordinamento

    random.seed(4911)
    pop = [x["genes"] for x in gens[-1]["pop"]] if gens else [fix(g) for g in REF.values()] + \
        [fix({k: rnd(k) for k in GENI}) for _ in range(POP - len(REF))]
    t_start = time.time()
    with _pool(nproc) as pool, open(cpath, "a") as fc, open(gpath, "a") as fg:
        for gen in range(len(gens), NGEN):
            random.seed(6143 + gen)
            if gen > 0:
                ranked = sorted(pop, key=fitness, reverse=True)
                tour = lambda: max(random.sample(ranked, TOUR), key=fitness)
                pop = ranked[:ELITE] + [fix(mutate(crossover(tour(), tour()))) for _ in range(POP - ELITE)]
            jobs = {(gkey(g), s, t): dict(genes=g, gk=gkey(g), seed=s, task=t, out=OUT)
                    for g in pop for s in SEEDS for t in TASKS if (gkey(g), s, t) not in cache}
            jobs = sorted(jobs.values(), key=lambda j: -cost(j))
            t0 = time.time()
            for r in pool.imap_unordered(run_job, jobs):
                r.update(meta); cache[(r["gk"], r["seed"], r["task"])] = r
                fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            rows = []
            for g in pop:
                sc = [score(rr(g, s)) for s in SEEDS]
                rows.append(dict(genes=g, gk=gkey(g), descr=descr(g), fitness=fitness(g),
                                 punteggio=[round(x[0], 4) for x in sc], S=[round(x[1], 4) for x in sc],
                                 L=[round(x[2], 4) for x in sc], parti=[x[3] for x in sc],
                                 mc300=[rr(g, s)["base"]["mc300"] for s in SEEDS], c2=[rr(g, s)["base"]["c2"] for s in SEEDS],
                                 riposo={k: [rr(g, s)["riposo"][k] for s in SEEDS] for k in ("m", "eeg", "frozen", "act")},
                                 eeg={t: [rr(g, s)[t]["eeg"] for s in SEEDS] for t in TASKS}))
            rows.sort(key=lambda x: -x["fitness"])
            fg.write(json.dumps(dict(gen=gen, pop=rows), default=str, ensure_ascii=False) + "\n"); fg.flush()
            b = rows[0]
            print(f"gen {gen} [{len(jobs)} run, {(time.time() - t0) / 60:.0f} min, tot {(time.time() - t_start) / 60:.0f} min] "
                  f"migliore: fitness {b['fitness']:.3f} (S2 {np.mean(b['S']):.2f}, L {np.mean(b['L']):.2f}, "
                  f"MC300 {np.mean(b['mc300']):.1f}, riposo m {np.mean(b['riposo']['m']):.3f} EEG {np.mean(b['riposo']['eeg']):.2f}) "
                  f"{b['descr']} | mediana fitness {np.median([x['fitness'] for x in rows]):.3f}", flush=True)
    print("FINE", flush=True)


if __name__ == "__main__":
    main()
