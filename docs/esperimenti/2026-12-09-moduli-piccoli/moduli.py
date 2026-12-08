"""Esperimento 35, "moduli più piccoli e numerosi" (bRain, fase B).

Uso: python moduli.py CARTELLA_OUT [processi]   (riprende da sola)
     GA9_T=N: prova rapida (compiti accorciati); MP_LATO=16: cubo piccolo per la prova.

Perché: la baseline 5 (prove 31–33) è fatta di due soli moduli, due lastre di 16 piani lungo x,
una veloce (geni della rete "breve") e una lenta (geni della "lunga"). A 32³ fa 0,894 su 4 semi.
Il cervello invece ha tanti moduli piccoli intercalati. Qui, a parità di quota (50% veloci) e di
geni, si cambia solo la forma e il numero dei moduli:
- lastre 4: 4 lastre alternate di 8 piani lungo x;
- blocchi 16: scacchiera 3D di 8 cubi 16³;
- blocchi 8: scacchiera 3D di 64 cubi 8³.
Più moduli vuol dire più superficie di contatto fra veloce e lenta (in proporzione circa 2, 3 e 5 volte
quella delle due lastre). Riferimento: "moduli 50" (2 lastre) sugli stessi semi 0–1 a 32³,
prova 32. Costruzione delle reti identica alle prove 31–33 (``popolazioni.Mista``); cambia solo la
maschera dei neuroni veloci.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-08-due-popolazioni"))
import popolazioni as P           # applica anche Mista a ga9 e lunghi
from popolazioni import ga9, TASKS, LEN, lunghi, ga5, eeg, versione, hardware, autcell

VARIANTS = {"lastre 4": ("lastre", 4), "blocchi 16": ("blocchi", 16), "blocchi 8": ("blocchi", 8)}
SEEDS = (0, 1)
LATO = int(os.environ.get("MP_LATO", 32))
_orig_mask = P.fast_mask


def fast_mask(shape, kind, par, seed):
    """lastre n: n lastre alternate lungo x; blocchi b: scacchiera 3D di cubi di lato b."""
    if kind == "lastre":
        x = np.arange(shape[0]) * par // shape[0]
        return np.broadcast_to((x % 2 == 0)[:, None, None], shape).copy()
    if kind == "blocchi":
        b = max(1, par * shape[0] // 32)       # stessa forma anche nel cubo di prova 16³
        i, j, k = np.indices(shape)
        return ((i // b + j // b + k // b) % 2 == 0)
    return _orig_mask(shape, kind, par, seed)


P.fast_mask = fast_mask


def run_job(j):
    t0 = time.time(); s, task, lato, out = j["seed"], j["task"], j["lato"], j["out"]
    P.SPEC = VARIANTS[j["nome"]]; ga5.SIDE = lato
    ind = dict(ga9.to_ind(P.SLOW), lato=lato)
    tag = f"{j['nome'].replace(' ', '')}_{lato}"
    r = dict(nome=j["nome"], spec=P.SPEC, seed=s, task=task, lato=lato)
    if task == "base":
        r.update(ga9.run_base(ind, s, out, tag))
    else:
        sc, x, extra = lunghi.run_task(task, ind, s)
        np.save(os.path.join(out, "tracce", f"{tag}_s{s}_{task}.npy"), x.astype(np.float32))
        e = eeg(x)
        r.update(sc, **extra, bianco=e, eeg=e["eeg"], cv=float(x.std() / max(x.mean(), 1e-12)), act=float(x.mean()))
    r.update(cicli=LEN[task], secs=round(time.time() - t0, 1), pacchetto=os.path.dirname(autcell.__file__))
    return r


def contatti(lato=32):
    """Quota delle coppie di vicini (26 locali) che uniscono veloce e lenta, per variante."""
    sh = (lato,) * 3
    for n, sp in {"moduli 50": ("moduli", 0.5), **VARIANTS}.items():
        f = fast_mask(sh, *sp, 0); c = t = 0
        for d in [(a, b, c_) for a in (-1, 0, 1) for b in (-1, 0, 1) for c_ in (-1, 0, 1) if (a, b, c_) != (0, 0, 0)]:
            g = np.roll(f, d, axis=(0, 1, 2)); c += int((g != f).sum()); t += f.size
        print(f"{n:12} veloci {f.mean():.3f}  coppie locali veloce–lenta {c / t:.3f}")


if __name__ == "__main__":
    if sys.argv[1] == "--contatti":
        contatti(); sys.exit()
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", cicli=LEN,
                veloce=dict(gk=P.GK_FAST, geni=P.FAST), lenta=dict(gk=P.GK_SLOW, geni=P.SLOW),
                punteggio="(S v2 + L)/2 per seme", eeg_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "moduli.jsonl")
    done = {(r["nome"], r["lato"], r["seed"], r["task"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(nome=n, lato=LATO, seed=s, task=t, out=OUT) for n in VARIANTS for s in SEEDS for t in TASKS]
    jobs = [j for j in jobs if (j["nome"], j["lato"], j["seed"], j["task"]) not in done]
    jobs.sort(key=lambda j: -LEN[j["task"]])
    print("META", json.dumps(meta, ensure_ascii=False, default=str), flush=True)
    print(f"{len(jobs)} run da fare ({len(done)} già fatti), {nproc} processi", flush=True)
    with Pool(nproc) as pool, open(path, "a") as fc:
        for r in pool.imap_unordered(run_job, jobs):
            r.update(meta)
            fc.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); fc.flush()
            extra = f"S2 {r['S2']:.3f} MC300 {r['mc300']:.1f} C2 {r['c2']:.0f}" if r["task"] == "base" else ""
            if r["task"] == "ritmo60": extra = f"R_off {r['rhythm_R_off']:.3f}"
            print(f"[{time.strftime('%H:%M:%S')}] {r['nome']} {r['lato']}³ s{r['seed']} {r['task']} {extra} EEG {r['eeg']:.2f} {r['secs']:.0f}s", flush=True)
    print("FINE", flush=True)
