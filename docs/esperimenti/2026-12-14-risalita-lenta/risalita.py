"""Esperimento 59: peso del cubo adattivo con risalita lenta.

Nella prova 58 il peso c della lettura cubo ×c + espansione segue subito il bersaglio
    c* = c_max − (c_max − c_min) · min(1, g / G),   g = media mobile (τ 50 prove) del cancello,
quindi quando lo XOR è imparato e il cancello si chiude c risale a 0,5 in ~150 prove e in 3 casi
su 6 lo XOR ricade. Qui la discesa resta immediata (c = c* se c* < c), la risalita è lenta:
    c ← c + (c* − c) / τ_su     se c* > c,   τ_su = 200 o 500 prove.
Idea: dare all'uscita il tempo di spostare il peso dello XOR sull'espansione (e al decadimento di
accorciare i pesi sul cubo) prima che il cubo torni a pesare.

Tutto il resto come `../2026-12-13-peso-adattivo/peso_adattivo.py` (banco della prova 52, stessi
semi); i due ordini in cui lo XOR arriva dopo un cambio. Con τ_su = 0 si riottiene la prova 58.

Uso: python risalita.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python risalita.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-13-cambio-regola"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-13-peso-adattivo"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK
from cambio import SEG, SEMI_USCITA
from unione import Norma
from peso_adattivo import ORDINI as ORD58, C_MAX, C_MIN, G, TAU_G

ORDINI = {o: ORD58[o] for o in ("primo → XOR → secondo", "secondo → primo → XOR")}
TAU_SU = (200, 500)


def gioca(j):
    t0 = time.time(); tau_su = j["tau_su"]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + s)
    ny, nh = Norma(), Norma()
    out = RewardOutput(n + 1000, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=False, seed=4000 + s)
    ordine = ORDINI[j["ordine"]]
    c = C_MAX; g = 0.0
    Rbar = {}; ok = []; gates = []; cs = []
    for i in range(P):
        q = str(qs[i]); giusta = REGOLE[ordine[min(i // SEG, len(ordine) - 1)]](q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2); cs.append(c)
        for t in range(L):
            z = np.concatenate([c * ny(Y[t]), nh(E.step(Y[t]))])
            dec = a0 <= t < a1
            a = out.step(z, dec)
            if dec: acc += a
            if t == a1 - 1:
                ok_ = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if ok_ else -1.0
                rb = Rbar.setdefault(q, 0.0); gate = float(rb <= -0.8); gates.append(gate)
                out.reward(R - rb, gate); Rbar[q] = rb + (R - rb) / 20.0
                ok.append(ok_)
        g += (gates[-1] - g) / TAU_G
        bers = C_MAX - (C_MAX - C_MIN) * min(1.0, g / G)
        c = bers if (bers < c or tau_su == 0) else c + (bers - c) / tau_su
    okv = np.array(ok, float); seg = []
    for k, rg in enumerate(ordine):
        o = okv[k * SEG:(k + 1) * SEG]
        m = np.convolve(o, np.ones(BLK) / BLK, "valid") >= 0.9
        seg.append(dict(regola=rg, prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                        ultime_100=float(o[-100:].mean()), cancello=float(np.mean(gates[k * SEG:(k + 1) * SEG])),
                        c_medio=float(np.mean(cs[k * SEG:(k + 1) * SEG]))))
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)], segmenti=seg,
                c=[float(np.mean(cs[b:b + BLK])) for b in range(0, P, BLK)],
                ok=[int(x) for x in ok], secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "risalita.jsonl"))]
    print("| ordine | τ risalita | segmento | regola | al 90% (casi) | prove al 90% (mediana) | (max) | ultime 100 ≥ 0,9 | ultime 100 | cancello | c medio |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for o in ORDINI:
        for ts in TAU_SU:
            rr = [r for r in R if r["ordine"] == o and r["tau_su"] == ts]
            if not rr: continue
            for k, rg in enumerate(ORDINI[o]):
                sg = [r["segmenti"][k] for r in rr]; p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
                print(f"| {o} | {ts} | {k + 1} | {rg} | {len(p)} / {len(sg)} | {int(np.median(p)) if p else '—'} | "
                      f"{max(p) if p else '—'} | {sum(x['ultime_100'] >= 0.9 for x in sg)} / {len(sg)} | "
                      f"{np.mean([x['ultime_100'] for x in sg]):.2f} | {np.mean([x['cancello'] for x in sg]):.1%} | "
                      f"{np.mean([x['c_medio'] for x in sg]):.2f} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "risalita.jsonl")
    fatti = {(r["ordine"], r["tau_su"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(ordine=o, tau_su=ts, cubo=cb, uscita=u, stati=ST) for o, ts, cb, u in
            itertools.product(ORDINI, TAU_SU, cubi, SEMI_USCITA) if (o, ts, cb, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['ordine']} | τ {r['tau_su']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  + ", ".join(f"{x['regola']} {x['prove_al_90']} ({x['ultime_100']:.2f}, c {x['c_medio']:.2f})" for x in r["segmenti"])
                  + f" ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
