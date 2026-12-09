"""Esperimento 36, seconda parte: punteggio della batteria (S v2 + L)/2 delle baseline 4 e 5 con
il ritmo v2. Si rifà solo il compito ritmo60, con lo stesso codice delle prove 30–33
(lunghi.run_task, ga9.to_ind, classe Mista, stessi semi e ingressi) ma backend MLX; base,
accumulo e memoria vengono dai run già fatti (conferma9, scala, conferma).

Uso: python batteria_v2.py [processi]   (default 3; riprende da sola) → batteria_v2.jsonl;
     python batteria_v2.py --tabella     → tabella dei punteggi con v1 e v2.
"""
import os, sys, json, time, collections
HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(EXP, "2026-12-08-due-popolazioni"))
import numpy as np
import popolazioni as P                                   # Mista dentro ga9 e lunghi
from popolazioni import ga9, lunghi, ga5, versione
import autcell.analysis.long_tasks as LT

OUT = os.path.join(HERE, "batteria_v2.jsonl")
NETS = {"baseline 5 moduli 50/50": (("moduli", 0.5), None, (0, 1, 2, 3)),
        "baseline 5 lenta pura": (None, None, (0, 1, 2, 3)),
        "baseline 4 α J2": (None, ga9.REF[1], (0, 1))}
_v1 = LT.score_rhythm


def _both(S, phase, part, t0, **kw):   # v1 come prima, più la v2 sugli stessi stati
    return dict(_v1(S, phase, part, t0, **kw), **LT.score_rhythm_v2(S, phase, part, t0))


_cfg = lunghi.alfa.config


def _mlx(ind, seed):
    c = _cfg(ind, seed); c.run.backend = "mlx"; return c.validate()


def run_job(j):
    LT.score_rhythm = _both; lunghi.alfa.config = _mlx
    spec, genes, _ = NETS[j["rete"]]
    P.SPEC = spec; ga5.SIDE = 32
    ind = dict(ga9.to_ind(ga9.fix(genes) if genes else P.SLOW), lato=32)
    t0 = time.time()
    sc, x, extra = lunghi.run_task("ritmo60", ind, j["seme"])
    return dict(rete=j["rete"], seme=j["seme"], lato=32, **sc, secs=round(time.time() - t0, 1))


def old_runs():
    """(rete, seme) -> {compito: riga} dai run delle prove 30, 32 e 33 (Numba)."""
    gk4 = ga9.gkey(ga9.fix(ga9.REF[1]))
    R = collections.defaultdict(dict)
    for r in map(json.loads, open(os.path.join(EXP, "2026-12-07-ga-ritardi/conferma9/conferma9.jsonl"))):
        if r["lato"] == 32 and r["gk"] in (gk4, P.GK_SLOW):
            R[("baseline 4 α J2" if r["gk"] == gk4 else "baseline 5 lenta pura", r["seed"])][r["task"]] = r
    for f, names in (("2026-12-08-moduli-scala/scala/scala.jsonl", {"moduli 50": "baseline 5 moduli 50/50"}),
                     ("2026-12-08-conferma-moduli/conferma/conferma.jsonl",
                      {"moduli 50": "baseline 5 moduli 50/50", "lenta pura (lunga)": "baseline 5 lenta pura"})):
        for r in map(json.loads, open(os.path.join(EXP, f))):
            if r["lato"] == 32 and r["nome"] in names:
                R[(names[r["nome"]], r["seed"])][r["task"]] = r
    return R


def tabella():
    R = old_runs(); new = {(r["rete"], r["seme"]): r for r in map(json.loads, open(OUT))}
    rows = collections.defaultdict(list)
    for (rete, s), nr in sorted(new.items()):
        rr = R[(rete, s)]
        tot1, S, L1, p = ga9.seed_score(rr)
        ry2 = min(max(nr["rhythm_R_off_v2"], 0.0), 1.0)
        L2 = (p["acc400"] + p["wm"] + ry2) / 3
        rows[rete].append(dict(S=S, acc=p["acc400"], wm=p["wm"], ry_old=p["ritmo"], ry1=nr["rhythm_R_off"], ry2=ry2,
                               L1=L1, L2=L2, tot1=tot1, tot2=(S + L2) / 2))
        print(f"{rete:26s} s{s}: v1 vecchio {p['ritmo']:.2f} v1 MLX {nr['rhythm_R_off']:.2f} v2 {ry2:.2f} | "
              f"(S+L)/2 {tot1:.3f} → {(S + L2) / 2:.3f}")
    print("\n| rete | semi | S v2 | accumulo | mem. lavoro | ritmo v1 (prove 30–33) | ritmo v1 (MLX, ora) | ritmo v2 | L v1 → v2 | (S+L)/2 v1 → **v2** | seme peggiore v2 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for rete, v in rows.items():
        m = lambda k: np.mean([x[k] for x in v])
        print(f"| {rete} | {len(v)} | {m('S'):.2f} | {m('acc'):.2f} | {m('wm'):.2f} | {m('ry_old'):.2f} | {m('ry1'):.2f} | "
              f"{m('ry2'):.2f} | {m('L1'):.2f} → {m('L2'):.2f} | {m('tot1'):.3f} → **{m('tot2'):.3f}** | {min(x['tot2'] for x in v):.3f} |")


if __name__ == "__main__":
    if "--tabella" in sys.argv:
        tabella(); sys.exit()
    from multiprocessing import Pool
    import platform, mlx.core as mx
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    meta = dict(versione=versione(), backend="mlx (Simulation, una rete per processo)",
                hardware=f"Mac M1 ({platform.machine()}), MLX {mx.__version__}, {nproc} processi sulla GPU")
    done = {(r["rete"], r["seme"]) for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
    jobs = [dict(rete=n, seme=s) for n, (_, _, ss) in NETS.items() for s in ss if (n, s) not in done]
    print(f"{len(jobs)} run da fare, {nproc} processi", flush=True)
    with Pool(nproc) as pool, open(OUT, "a") as fh:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta); fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n"); fh.flush()
            print(f"[{time.strftime('%H:%M:%S')}] {r['rete']} s{r['seme']}: v1 {r['rhythm_R_off']:.2f} v2 "
                  f"{r['rhythm_R_off_v2']:.2f} ({r['secs']:.0f} s)", flush=True)
