"""Esperimento 53: strato di espansione fisso fra cubo e uscita, sul banco della prova 52.

Gli stati del cubo sono quelli registrati nella prova 52 (baseline 7, 16³, 3 cubi × 1.500 prove,
`../2026-12-11-direzioni-deboli/registra.py`). Per ogni run: `Espansione` (n_exp unità, fan_in
ingressi, frazione f accesa) e sopra `RewardOutput(normalizza=True)` come la variante
"normalizza" della prova 52 (decisione negli ultimi 10 cicli del secondo stimolo, R̄ per
sequenza, decadimento su errore 0,1), più una configurazione con R̄ comune.
Alla fine misura il d' dello XOR lungo la differenza delle medie sull'uscita dell'espansione
(ultime 400 prove, cicli 50–60), da confrontare con 0,2–0,7 degli stati del cubo.

Uso: [ESP_REGOLE='XOR|primo'] [ESP_CONF='N 1000 f 0.20 K 32|…'] python espansione.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python espansione.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK, SEQ
from dprime import dprime

CONF = {f"N {n} f {f:.2f} K 32": dict(n=n, f=f, k=32, comune=False) for n in (1000, 4000, 16000) for f in (0.05, 0.1, 0.2)}
CONF.update({"N 4000 f 0.10 K 8": dict(n=4000, f=0.1, k=8, comune=False),
             "N 4000 f 0.10 K 128": dict(n=4000, f=0.1, k=128, comune=False),
             "N 4000 f 0.10 K 32, R̄ comune": dict(n=4000, f=0.1, k=32, comune=True)})
CONF.update({f"N {n} f {f:.2f} K 32": dict(n=n, f=f, k=32, comune=False) for n, f in ((1000, 0.3), (1000, 0.4), (4000, 0.3))})
SEMI_USCITA = (0, 1)


def gioca(j):
    t0 = time.time(); c = CONF[j["conf"]]; f = REGOLE[j["regola"]]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]
    s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, c["n"], fan_in=c["k"], frazione=c["f"], seed=5000 + s)
    out = RewardOutput(c["n"], 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=True, seed=4000 + s)
    Rbar = {}; ngate = 0; ok = []; per = {q: [] for q in SEQ}
    Hm = np.zeros((min(400, P), c["n"]), np.float32); accese = []
    for i in range(P):
        q = str(qs[i]); giusta = f(q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2)
        for t in range(L):
            h = E.step(Y[t])
            dec = a0 <= t < a1
            a = out.step(h, dec)
            if dec:
                acc += a
                if i >= P - len(Hm): Hm[i - (P - len(Hm))] += h / DEC
                if i >= P - 50: accese.append(float((h > 0).mean()))
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                k = "tutte" if c["comune"] else q; rb = Rbar.setdefault(k, 0.0)
                gate = float(rb <= -0.8); ngate += gate
                out.reward(R - rb, gate); Rbar[k] = rb + (R - rb) / 20.0
                ok.append(g); per[q].append(g)
    okv = np.array(ok, float); m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    lab = np.array([REGOLE["XOR"](str(q)) == "X" for q in qs[-len(Hm):]])
    Hc = Hm - Hm.mean(0); sd = Hc.std(0); Hz = Hc[:, sd > 1e-6] / sd[sd > 1e-6]
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                prove_al_90=int(np.argmax(m)) + BLK if m.any() else None, ultime_200=float(okv[-200:].mean()),
                per_sequenza={q: float(np.mean(per[q][-50:])) for q in SEQ}, cancello=ngate / P,
                dprime_xor=round(dprime(Hc, lab), 2), dprime_xor_norm=round(dprime(Hz, lab), 2),
                accese=float(np.mean(accese)), secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "espansione.jsonl"))]
    print("| espansione | regola | stabili (ultime 200 ≥ 0,9) | toccato il 90% | prove al 90% (mediana) | ultime 200 | d′ XOR (norm.) | accese |")
    print("|---|---|---|---|---|---|---|---|")
    for cn in CONF:
        for rg in REGOLE:
            rr = [r for r in R if r["conf"] == cn and r["regola"] == rg]
            if not rr: continue
            p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
            print(f"| {cn} | {rg} | {sum(r['ultime_200'] >= 0.9 for r in rr)} / {len(rr)} | {len(p)} / {len(rr)} | {int(np.median(p)) if p else '—'} | "
                  f"{np.mean([r['ultime_200'] for r in rr]):.2f} | {np.mean([r['dprime_xor'] for r in rr]):.1f} "
                  f"({np.mean([r['dprime_xor_norm'] for r in rr]):.1f}) | {np.mean([r['accese'] for r in rr]):.1%} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "espansione.jsonl")
    fatti = {(r["conf"], r["regola"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    ordine = os.environ.get("ESP_REGOLE", "XOR|primo|secondo").split("|")   # prima lo XOR, la domanda della prova
    scelte = os.environ.get("ESP_CONF", "|".join(CONF)).split("|")         # sottoinsieme delle configurazioni
    jobs = [dict(conf=cn, regola=rg, cubo=c, uscita=u, stati=ST) for rg, cn, c, u in
            itertools.product(ordine, CONF, cubi, SEMI_USCITA) if (cn, rg, c, u) not in fatti and cn in scelte]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['conf']} | {r['regola']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  f"90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f}, d′ XOR {r['dprime_xor']} ({r['dprime_xor_norm']}), "
                  f"accese {r['accese']:.1%} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
