"""Esperimento 40, diagnosi: perché la regola a tre fattori fatica sulla baseline 6.

Uso: python diagnosi.py [CARTELLA_OUT]   (Pi 4, Numba, 16³; semi 0–1, ~15 minuti per seme)

Tre misure, sulla stessa rete e con gli stessi stimoli di premio.py:
1. informazione: quanto ogni neurone distingue A da B (|ȳ_A − ȳ_B| e d' fra prove), per ingressi,
   vicini degli ingressi e resto della rete;
2. oracolo uniforme: tutte le sinapsi eccitatorie verso X +30%, verso Y −30%, a mano; quanto si sposta
   d e quanto dura, con Hebb acceso (baseline) e spento;
3. oracolo selettivo: +30% alle sinapsi X←A e Y←B, −30% a X←B e Y←A (la soluzione "giusta" che la
   regola dovrebbe trovare); quanto si sposta d_A − d_B e quanto dura.
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import premio as P


def misura(C, n=3):
    a = [C.prova("A", False)[0] for _ in range(n)]
    b = [C.prova("B", False)[0] for _ in range(n)]
    return float(np.mean(a)), float(np.mean(b))


def info(seed):
    C = P.Compito(seed, P.cond("controllo (η₃ 0)") | dict(hebb=True))
    sim = C.sim; R = {"A": [], "B": []}
    for i in range(40):
        s = "AB"[C.rr.integers(2)]
        sim.ext = C.pat[s]; acc = 0
        for t in range(P.STIM):
            sim.step()
            if t >= P.STIM - P.DEC:
                acc = acc + sim.state.last_activity.reshape(-1)
        R[s].append(acc / P.DEC); sim.ext = None
        for t in range(P.GAP):
            sim.step()
    a, b = np.array(R["A"]), np.array(R["B"])
    diff = np.abs(a.mean(0) - b.mean(0)); sd = np.sqrt((a.var(0) + b.var(0)) / 2) + 1e-9
    vic = np.setdiff1d(np.where((C.PA.sum(0) >= 2) & (C.PB.sum(0) >= 2))[0], np.concatenate([C.inA, C.inB]))
    resto = np.setdiff1d(np.arange(C.n), np.concatenate([C.inA, C.inB, vic]))
    out = {}
    for nm, idx in (("ingressi", np.concatenate([C.inA, C.inB])), ("vicini", vic), ("resto", resto)):
        out[nm] = dict(n=int(len(idx)), diff_med=float(np.median(diff[idx])), diff_p90=float(np.percentile(diff[idx], 90)),
                       dprime_med=float(np.median(diff[idx] / sd[idx])))
    out["sd_fra_prove_med"] = float(np.median(sd)); out["att"] = float(a.mean())
    return out


def oracolo(seed, hebb, selettivo):
    C = P.Compito(seed, P.cond("controllo (η₃ 0)") | dict(hebb=hebb, uscite="vicini"))
    rows = [("prima", *misura(C))]
    w = C.sim.state.w.reshape(C.K, -1)
    if selettivo:
        up = (C.PA & C.isX[None]) | (C.PB & C.isY[None]); dn = (C.PB & C.isX[None]) | (C.PA & C.isY[None])
    else:
        up = np.broadcast_to(C.isX[None], w.shape); dn = np.broadcast_to(C.isY[None], w.shape)
    w[up & (w > 0)] *= 1.3; w[dn & (w > 0)] *= 0.7
    np.clip(w, -1, 1, out=w)
    for k in range(8):
        rows.append((f"dopo {k * 6 * (P.STIM + P.GAP)} cicli", *misura(C)))
    return [dict(quando=q, d_A=a, d_B=b) for q, a, b in rows]


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "diagnosi16"))
    os.makedirs(OUT, exist_ok=True)
    from multiprocessing import Pool
    jobs = [("info", s, None, None) for s in P.SEEDS] + \
           [("oracolo", s, h, sel) for s in P.SEEDS for h in (True, False) for sel in (False, True)]

    def job(j):
        kind, s, h, sel = j
        return dict(tipo=kind, seed=s, hebb=h, selettivo=sel,
                    risultato=info(s) if kind == "info" else oracolo(s, h, sel))
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    meta = dict(versione=P.versione(), hardware=P.hardware(3), lato=P.LATO)
    with ctx.Pool(3) as pool, open(os.path.join(OUT, "diagnosi.jsonl"), "w") as fh:
        for r in pool.imap_unordered(job, jobs):
            r.update(meta); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(json.dumps(r, ensure_ascii=False)[:400], flush=True)
