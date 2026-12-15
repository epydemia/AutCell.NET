"""Esperimento 62, passo 2: scala di difficoltà sugli stati del cubo con tre stimoli.

Sequenze di tre stimoli A/B (8 sequenze), registrate da `registra3.py`. Otto compiti, tutti letti
negli ultimi 10 cicli del terzo stimolo; la risposta è X se la condizione è vera, altrimenti Y:
  terzo        il terzo stimolo è A (lo stimolo è presente: nessuna memoria)
  secondo      il secondo è A (memoria di ~40 cicli)
  primo        il primo è A (memoria di ~80 cicli)
  maggioranza  almeno due A (lineare nei tre stimoli)
  XOR 2-3      secondo = terzo (lo XOR delle prove 53–61)
  XOR 1-3      primo = terzo
  XOR 1-2      primo = secondo (entrambi solo in memoria)
  parità       numero di A dispari (XOR dei tre)

Due misure per compito e cubo:
  decodifica   (`decodifica.py`) un classificatore ideale offline: quanta informazione c'è negli stati;
  impara       (qui) la lettura di riferimento della prova 59, che impara solo dal premio
               (cubo ×c + espansione 1.000, c adattivo, discesa immediata, risalita τ 200).

Uso: python difficolta.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python difficolta.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-13-cambio-regola"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-13-peso-adattivo"))
from autcell.output_layer import RewardOutput, Espansione
from banco import DEC, BLK
from unione import Norma
from peso_adattivo import C_MAX, C_MIN, G, TAU_G

STIM, PAUSA = 20, 20
FIN = (3 * STIM + 2 * PAUSA - DEC, 3 * STIM + 2 * PAUSA)          # ultimi 10 cicli del terzo stimolo
SEQ = tuple(a + b + c for a in "AB" for b in "AB" for c in "AB")
_v = lambda b: "X" if b else "Y"
COMPITI = {"terzo": lambda q: _v(q[2] == "A"),
           "secondo": lambda q: _v(q[1] == "A"),
           "primo": lambda q: _v(q[0] == "A"),
           "maggioranza": lambda q: _v(q.count("A") >= 2),
           "XOR 2-3": lambda q: _v(q[1] == q[2]),
           "XOR 1-3": lambda q: _v(q[0] == q[2]),
           "XOR 1-2": lambda q: _v(q[0] == q[1]),
           "parità": lambda q: _v(q.count("A") % 2 == 1)}
TAU_SU = 200
SEMI_USCITA = (0, 1)


def gioca(j):
    t0 = time.time(); f = COMPITI[j["compito"]]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FIN; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + s)
    ny, nh = Norma(), Norma()
    out = RewardOutput(n + 1000, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=False, seed=4000 + s)
    c = C_MAX; g = 0.0
    Rbar = {}; ok = []; per = {q: [] for q in SEQ}; gates = []; cs = []
    for i in range(P):
        q = str(qs[i]); giusta = f(q)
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
                ok.append(ok_); per[q].append(ok_)
        g += (gates[-1] - g) / TAU_G
        bers = C_MAX - (C_MAX - C_MIN) * min(1.0, g / G)
        c = bers if bers < c else c + (bers - c) / TAU_SU
    okv = np.array(ok, float)
    m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                ultime_200=float(okv[-200:].mean()), ultime_500=float(okv[-500:].mean()),
                per_sequenza={q: float(np.mean(per[q][-30:])) for q in SEQ},
                cancello=float(np.mean(gates)), c_medio=float(np.mean(cs)),
                c=[float(np.mean(cs[b:b + BLK])) for b in range(0, P, BLK)], secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "difficolta.jsonl"))]
    D = os.path.join(OUT, "decodifica.jsonl")
    D = [json.loads(l) for l in open(D)] if os.path.exists(D) else []
    print("| compito | decodifica: cubo | decodifica: cubo + espansione | impara: al 90% (casi) | prove al 90% (mediana) | ultime 200 ≥ 0,9 | ultime 200 | ultime 500 | c medio |")
    print("|---|---|---|---|---|---|---|---|---|")
    for cp in COMPITI:
        rr = [r for r in R if r["compito"] == cp]
        dd = [d for d in D if d["compito"] == cp]
        dc = f"{np.mean([d['dec_cubo'] for d in dd]):.2f}" if dd else "—"
        de = f"{np.mean([d['dec_esp'] for d in dd]):.2f}" if dd else "—"
        if not rr:
            print(f"| {cp} | {dc} | {de} | | | | | | |"); continue
        p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
        print(f"| {cp} | {dc} | {de} | {len(p)} / {len(rr)} | {int(np.median(p)) if p else '—'} | "
              f"{sum(r['ultime_200'] >= 0.9 for r in rr)} / {len(rr)} | {np.mean([r['ultime_200'] for r in rr]):.2f} | "
              f"{np.mean([r['ultime_500'] for r in rr]):.2f} | {np.mean([r['c_medio'] for r in rr]):.2f} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "difficolta.jsonl")
    fatti = {(r["compito"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(compito=cp, cubo=cb, uscita=u, stati=ST) for cp, cb, u in
            itertools.product(COMPITI, cubi, SEMI_USCITA) if (cp, cb, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['compito']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  f"90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f}, c {r['c_medio']:.2f} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
