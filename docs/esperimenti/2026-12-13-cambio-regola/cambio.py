"""Esperimento 56: la regola cambia durante il run, con tre letture dell'uscita (banco della prova 52).

Domanda: con lo strato di espansione (prova 53) l'uscita resta capace di cambiare regola (prove
45–48)? E la lettura "cubo + espansione" (prova 55) come si comporta?

Come: gli stati del cubo registrati nella prova 52 (baseline 7, 16³, 3 cubi × 1.500 prove,
`../2026-12-11-direzioni-deboli/registra.py`). La regola cambia ogni 500 prove, in due ordini:
  "primo → XOR → secondo"   e   "secondo → primo → XOR".
Letture (come in `../2026-12-13-pausa-lunga/pausa.py`):
  cubo                 RewardOutput(normalizza=True) sugli stati del cubo
  espansione           Espansione(1.000, fan_in 32, f 20%) → RewardOutput(normalizza=True)
  cubo + espansione    RewardOutput(normalizza=True) sul vettore [y, h]
Decisione negli ultimi 10 cicli del secondo stimolo, R̄ per sequenza (non azzerata al cambio:
è lei che si accorge del cambio e apre il cancello), decadimento su errore λ 0,1 se R̄ ≤ −0,8
(prova 48). Semi: uscita 4000 + 10·cubo + uscita, espansione 5000 + 10·cubo + uscita.

Uso: python cambio.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python cambio.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK, SEQ

ORDINI = {"primo → XOR → secondo": ("primo", "XOR", "secondo"),
          "secondo → primo → XOR": ("secondo", "primo", "XOR")}
LETTURE = ("cubo", "espansione", "cubo + espansione")
SEG = 500
SEMI_USCITA = (0, 1)


def gioca(j):
    t0 = time.time()
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]
    s = 10 * j["cubo"] + j["uscita"]; lt = j["lettura"]
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + s) if lt != "cubo" else None
    n_in = {"cubo": n, "espansione": 1000, "cubo + espansione": n + 1000}[lt]
    out = RewardOutput(n_in, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=True, seed=4000 + s)
    ordine = ORDINI[j["ordine"]]
    Rbar = {}; ngate = 0; ok = []; gates = []
    for i in range(P):
        q = str(qs[i]); giusta = REGOLE[ordine[min(i // SEG, len(ordine) - 1)]](q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2)
        for t in range(L):
            y = Y[t]
            if E is not None:
                h = E.step(y); y = h if lt == "espansione" else np.concatenate([y, h])
            dec = a0 <= t < a1
            a = out.step(y, dec)
            if dec: acc += a
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                rb = Rbar.setdefault(q, 0.0); gate = float(rb <= -0.8); ngate += gate; gates.append(gate)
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
    R = [json.loads(l) for l in open(os.path.join(OUT, "cambio.jsonl"))]
    print("| ordine | lettura | segmento | regola | al 90% (casi) | prove al 90% (mediana) | (max) | ultime 100 ≥ 0,9 | ultime 100 | cancello |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for o in ORDINI:
        for lt in LETTURE:
            rr = [r for r in R if r["ordine"] == o and r["lettura"] == lt]
            if not rr: continue
            for k, rg in enumerate(ORDINI[o]):
                sg = [r["segmenti"][k] for r in rr]; p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
                print(f"| {o} | {lt} | {k + 1} | {rg} | {len(p)} / {len(sg)} | {int(np.median(p)) if p else '—'} | "
                      f"{max(p) if p else '—'} | {sum(x['ultime_100'] >= 0.9 for x in sg)} / {len(sg)} | "
                      f"{np.mean([x['ultime_100'] for x in sg]):.2f} | {np.mean([x['cancello'] for x in sg]):.1%} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "cambio.jsonl")
    fatti = {(r["ordine"], r["lettura"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(ordine=o, lettura=lt, cubo=c, uscita=u, stati=ST) for o, lt, c, u in
            itertools.product(ORDINI, LETTURE, cubi, SEMI_USCITA) if (o, lt, c, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['ordine']} | {r['lettura']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  + ", ".join(f"{x['regola']} {x['prove_al_90']} ({x['ultime_100']:.2f})" for x in r["segmenti"]) + f" ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
