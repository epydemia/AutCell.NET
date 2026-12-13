"""Esperimento 57: cambio di regola con la lettura pesata "cubo × c + espansione" (banco della prova 52).

Domanda: la lettura combinata pesata della prova 56 (c = 0,25 e 0,5: primo in 125–159 prove, XOR
in 158–240) resta capace di cambiare regola durante il run? Nella prova 56 la sola espansione si
riadattava (XOR come terza regola 6/6), il cubo da solo non imparava mai lo XOR, e la lettura
"cubo + espansione" con c = 1 nemmeno.

Come: identico a `../2026-12-13-cambio-regola/cambio.py` (stessi stati, ordini, segmenti da 500
prove, semi, R̄ per sequenza, decadimento su errore), ma la lettura è quella di
`../2026-12-13-cambio-regola/unione.py`: y e h normalizzati per componente (classe Norma, τ 1.000),
z = [c · y_norm, h_norm] → RewardOutput(normalizza=False).

Uso: python cambio_pesato.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python cambio_pesato.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-13-cambio-regola"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK
from cambio import ORDINI, SEG, SEMI_USCITA
from unione import Norma

PESI = (0.5, 0.25)


def gioca(j):
    t0 = time.time(); c = j["peso_cubo"]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + s)
    ny, nh = Norma(), Norma()
    out = RewardOutput(n + 1000, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=False, seed=4000 + s)
    ordine = ORDINI[j["ordine"]]
    Rbar = {}; ok = []; gates = []
    for i in range(P):
        q = str(qs[i]); giusta = REGOLE[ordine[min(i // SEG, len(ordine) - 1)]](q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2)
        for t in range(L):
            z = np.concatenate([c * ny(Y[t]), nh(E.step(Y[t]))])
            dec = a0 <= t < a1
            a = out.step(z, dec)
            if dec: acc += a
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                rb = Rbar.setdefault(q, 0.0); gate = float(rb <= -0.8); gates.append(gate)
                out.reward(R - rb, gate); Rbar[q] = rb + (R - rb) / 20.0
                ok.append(g)
    okv = np.array(ok, float); seg = []
    for k, rg in enumerate(ordine):
        o = okv[k * SEG:(k + 1) * SEG]
        m = np.convolve(o, np.ones(BLK) / BLK, "valid") >= 0.9
        seg.append(dict(regola=rg, prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                        ultime_100=float(o[-100:].mean()), cancello=float(np.mean(gates[k * SEG:(k + 1) * SEG]))))
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)], segmenti=seg,
                ok=[int(x) for x in ok], secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "cambio_pesato.jsonl"))]
    print("| ordine | peso del cubo | segmento | regola | al 90% (casi) | prove al 90% (mediana) | (max) | ultime 100 ≥ 0,9 | ultime 100 | cancello |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for o in ORDINI:
        for c in PESI:
            rr = [r for r in R if r["ordine"] == o and r["peso_cubo"] == c]
            if not rr: continue
            for k, rg in enumerate(ORDINI[o]):
                sg = [r["segmenti"][k] for r in rr]; p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
                print(f"| {o} | {c} | {k + 1} | {rg} | {len(p)} / {len(sg)} | {int(np.median(p)) if p else '—'} | "
                      f"{max(p) if p else '—'} | {sum(x['ultime_100'] >= 0.9 for x in sg)} / {len(sg)} | "
                      f"{np.mean([x['ultime_100'] for x in sg]):.2f} | {np.mean([x['cancello'] for x in sg]):.1%} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "cambio_pesato.jsonl")
    fatti = {(r["ordine"], r["peso_cubo"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(ordine=o, peso_cubo=c, cubo=cb, uscita=u, stati=ST) for o, c, cb, u in
            itertools.product(ORDINI, PESI, cubi, SEMI_USCITA) if (o, c, cb, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['ordine']} | c {r['peso_cubo']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  + ", ".join(f"{x['regola']} {x['prove_al_90']} ({x['ultime_100']:.2f})" for x in r["segmenti"]) + f" ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
