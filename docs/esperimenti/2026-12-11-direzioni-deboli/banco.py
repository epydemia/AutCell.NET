"""Esperimento 52, passo 2: banco di prova dello strato d'uscita sugli stati registrati.

Rigioca `RewardOutput` ciclo per ciclo sugli stati del cubo salvati da `registra.py`. Siccome
l'uscita non agisce sul cubo, è lo stesso apprendimento che si avrebbe ad anello chiuso con quella
sequenza di prove (a meno dell'arrotondamento a float16 degli stati).

Varianti (combinabili):
  normalizza   ingresso dell'uscita diviso per la deviazione standard mobile di ogni neurone
               (RewardOutput(normalizza=True), model.md §4.8)
  dopo         decisione nei 10 cicli subito dopo la fine del secondo stimolo, invece che negli
               ultimi 10 cicli del secondo stimolo
  comune       una sola media del premio R̄ per tutte le sequenze, invece di una per sequenza
  decay        λ del decadimento su errore (prova 48: 0,1 se R̄ ≤ −0,8; 0 = spento)

Uso: [BANCO_VARIANTI='a|b'] python banco.py CARTELLA_STATI CARTELLA_OUT [processi]   |   python banco.py _ CARTELLA_OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
from autcell.output_layer import RewardOutput

STIM, PAUSA, DEC, BLK = 20, 20, 10, 50
SEQ = ("AA", "AB", "BA", "BB")
REGOLE = {"secondo": lambda q: "X" if q[1] == "A" else "Y",
          "primo": lambda q: "X" if q[0] == "A" else "Y",
          "XOR": lambda q: "X" if q[0] == q[1] else "Y"}
FINESTRA = {"durante": (2 * STIM + PAUSA - DEC, 2 * STIM + PAUSA),        # ultimi 10 cicli del secondo stimolo
            "dopo": (2 * STIM + PAUSA, 2 * STIM + PAUSA + DEC)}           # 10 cicli dopo la sua fine
VARIANTI = {
    "come la prova 50": dict(normalizza=False, finestra="durante", comune=False, decay=0.1),
    "normalizza": dict(normalizza=True, finestra="durante", comune=False, decay=0.1),
    "dopo": dict(normalizza=False, finestra="dopo", comune=False, decay=0.1),
    "R̄ comune": dict(normalizza=False, finestra="durante", comune=True, decay=0.1),
    "normalizza + dopo": dict(normalizza=True, finestra="dopo", comune=False, decay=0.1),
    "normalizza + R̄ comune": dict(normalizza=True, finestra="durante", comune=True, decay=0.1),
    "normalizza + dopo + R̄ comune": dict(normalizza=True, finestra="dopo", comune=True, decay=0.1),
    "normalizza, senza decadimento": dict(normalizza=True, finestra="durante", comune=False, decay=0.0),
}
SEMI_USCITA = (0, 1)


def gioca(j):
    """Un apprendimento: variante, regola, seme del cubo, seme dell'uscita."""
    t0 = time.time()
    v = VARIANTI[j["variante"]]; f = REGOLE[j["regola"]]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA[v["finestra"]]
    out = RewardOutput(n, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=v["decay"],
                       normalizza=v["normalizza"], seed=4000 + 10 * j["cubo"] + j["uscita"])
    Rbar = {q: 0.0 for q in SEQ}; ngate = 0
    ok = []; per = {q: [] for q in SEQ}
    for i in range(P):
        q = str(qs[i]); giusta = f(q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2)
        for t in range(L):
            dec = a0 <= t < a1
            a = out.step(Y[t], dec)
            if dec:
                acc += a
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta)
                R = 1.0 if g else -1.0
                k = "tutte" if v["comune"] else q
                rb = Rbar.setdefault(k, 0.0)
                gate = float(rb <= -0.8); ngate += gate
                out.reward(R - rb, gate)
                Rbar[k] = rb + (R - rb) / 20.0
                ok.append(g); per[q].append(g)
    okv = np.array(ok, float)
    m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                ultime_200=float(okv[-200:].mean()), per_sequenza={q: float(np.mean(per[q][-50:])) for q in SEQ},
                cancello=ngate / P, norma_W=float(np.linalg.norm(out.W)), secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "banco.jsonl"))]
    print("| variante | regola | imparato (90%) | prove al 90% (mediana) | ultime 200 | cancello |")
    print("|---|---|---|---|---|---|")
    for vn in VARIANTI:
        for rg in REGOLE:
            rr = [r for r in R if r["variante"] == vn and r["regola"] == rg]
            if not rr: continue
            p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
            print(f"| {vn} | {rg} | {len(p)} / {len(rr)} | {int(np.median(p)) if p else '—'} | "
                  f"{np.mean([r['ultime_200'] for r in rr]):.2f} | {np.mean([r['cancello'] for r in rr]):.1%} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1])
    nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    SCELTE = os.environ.get("BANCO_VARIANTI", "|".join(VARIANTI)).split("|")   # sottoinsieme, separato da |
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "banco.jsonl")
    fatti = {(r["variante"], r["regola"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(variante=vn, regola=rg, cubo=c, uscita=u, stati=ST) for vn, rg, c, u in
            itertools.product(VARIANTI, REGOLE, cubi, SEMI_USCITA) if (vn, rg, c, u) not in fatti and vn in SCELTE]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['variante']} | {r['regola']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  f"90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f} ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
