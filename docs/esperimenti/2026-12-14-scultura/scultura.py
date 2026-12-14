"""Esperimento 60: espansione che si scolpisce (potatura e ricrescita delle unità).

Domanda: se le unità di espansione inutili vengono ricablate a caso, l'uscita impara lo XOR con
meno unità o più in fretta? È la plasticità strutturale dei dendriti ("i rami inutili si ritirano,
ne crescono di nuovi") e la voce "apoptosi e scultura" del piano, applicata allo strato di
espansione della prova 53, che è di fatto un neurone con rami fissi: ogni unità somma 32 neuroni
del cubo e applica una soglia (ramo), l'uscita somma le unità (soma).

Regola di scultura (locale: ogni unità guarda solo il suo peso verso l'uscita):
  utilità della unità j = |W[X, j] − W[Y, j]|, quanto il suo peso sposta la decisione fra le due
  uscite (con `normalizza` gli ingressi hanno varianza 1, quindi i pesi sono confrontabili).
  Ogni 50 prove, fra le unità con almeno 200 prove di vita, il 3% con utilità più bassa viene
  ricablato: nuovi 32 ingressi presi a caso e nuovi segni, soglia riportata al valore iniziale,
  pesi d'uscita e traccia azzerati, media e varianza mobili di quell'ingresso in RewardOutput
  portate alla mediana delle altre unità (così la nuova unità entra con la scala giusta).
In 1.500 prove si ricablano al più 26 × 3% ≈ 78% delle unità.

Compiti, banco della prova 52 e semi della prova 53 (espansione 5000 + s, uscita 4000 + s):
  XOR a regola fissa, N 250, 500, 1.000 (f 20%, fan_in 32), espansione fissa o scolpita;
  cambio di regola primo → XOR → secondo ogni 500 prove (come la prova 56), N 500.
La lettura è la sola espansione, RewardOutput(normalizza=True), come nelle prove 53 e 56.
Controllo: con l'espansione fissa, XOR N 1.000 deve riprodurre la prova 53, N 250 e 500 la 56.

Uso: python scultura.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python scultura.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK

SEG = 500
ORDINE = ("primo", "XOR", "secondo")
OGNI, QUOTA, VITA = 50, 0.03, 200
SEMI_USCITA = (0, 1)
LAVORI = [("XOR", n, sc) for n in (250, 500, 1000) for sc in (False, True)] + \
         [("primo → XOR → secondo", 500, sc) for sc in (False, True)]


def ricabla(E, out, j, rng, theta0):
    """Nuovi ingressi e segni per l'unità j; pesi, traccia, soglia e statistiche dell'ingresso ripartono."""
    a, b = E.P.indptr[j], E.P.indptr[j + 1]
    E.P.indices[a:b] = rng.choice(E.n_in, E.fan_in, replace=False)
    E.P.data[a:b] = rng.choice((-1.0, 1.0), E.fan_in) / np.sqrt(E.fan_in)
    E.P.has_sorted_indices = False
    E.theta[j] = theta0
    out.W[:, j] = 0.0; out.e[:, j] = 0.0
    altri = np.ones(E.n_exp, bool); altri[j] = False
    if out.xbar is not None: out.xbar[j] = np.median(out.xbar[altri])
    if out.v is not None: out.v[j] = np.median(out.v[altri])


def gioca(j):
    t0 = time.time(); compito, N, scolpita = j["compito"], j["n"], j["scolpita"]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, N, fan_in=32, frazione=0.2, seed=5000 + s)
    theta0 = float(E.theta[0])
    out = RewardOutput(N, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=True, seed=4000 + s)
    rng = np.random.default_rng(7000 + s); nascita = np.zeros(N, int); ricablate = 0; mai = np.ones(N, bool)
    regola = (lambda i: ORDINE[min(i // SEG, 2)]) if compito != "XOR" else (lambda i: "XOR")
    Rbar = {}; ok = []; gates = []
    for i in range(P):
        q = str(qs[i]); giusta = REGOLE[regola(i)](q)
        Y = np.asarray(X[i], dtype=np.float64)
        out.reset_trace(); acc = np.zeros(2)
        for t in range(L):
            h = E.step(Y[t])
            dec = a0 <= t < a1
            a = out.step(h, dec)
            if dec: acc += a
            if t == a1 - 1:
                g = (("X" if acc[0] > acc[1] else "Y") == giusta); R = 1.0 if g else -1.0
                rb = Rbar.setdefault(q, 0.0); gate = float(rb <= -0.8); gates.append(gate)
                out.reward(R - rb, gate); Rbar[q] = rb + (R - rb) / 20.0
                ok.append(g)
        if scolpita and (i + 1) % OGNI == 0:
            idonee = np.flatnonzero(i + 1 - nascita >= VITA)
            k = min(int(round(QUOTA * N)), len(idonee))
            if k:
                ut = np.abs(out.W[0, idonee] - out.W[1, idonee])
                for u in idonee[np.argsort(ut)[:k]]:
                    ricabla(E, out, u, rng, theta0); nascita[u] = i + 1; mai[u] = False
                ricablate += k
    okv = np.array(ok, float)
    def misura(o):
        m = np.convolve(o, np.ones(BLK) / BLK, "valid") >= 0.9
        return int(np.argmax(m)) + BLK if m.any() else None
    r = dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)], ricablate=ricablate,
             mai_ricablate=float(mai.mean()), cancello=float(np.mean(gates)), secs=round(time.time() - t0, 1))
    if compito == "XOR":
        r.update(prove_al_90=misura(okv), ultime_200=float(okv[-200:].mean()))
    else:
        r["segmenti"] = [dict(regola=rg, prove_al_90=misura(okv[k * SEG:(k + 1) * SEG]),
                              ultime_100=float(okv[(k + 1) * SEG - 100:(k + 1) * SEG].mean())) for k, rg in enumerate(ORDINE)]
    return r


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "scultura.jsonl"))]
    print("XOR a regola fissa\n")
    print("| N | espansione | stabili (ultime 200 ≥ 0,9) | toccato il 90% | prove al 90% (mediana) | (max) | ultime 200 | unità mai ricablate |")
    print("|---|---|---|---|---|---|---|---|")
    for cp, N, sc in LAVORI:
        if cp != "XOR": continue
        rr = [r for r in R if r["compito"] == cp and r["n"] == N and r["scolpita"] == sc]
        if not rr: continue
        p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
        print(f"| {N} | {'scolpita' if sc else 'fissa'} | {sum(r['ultime_200'] >= 0.9 for r in rr)} / {len(rr)} | {len(p)} / {len(rr)} | "
              f"{int(np.median(p)) if p else '—'} | {max(p) if p else '—'} | {np.mean([r['ultime_200'] for r in rr]):.2f} | "
              f"{np.mean([r['mai_ricablate'] for r in rr]):.0%} |")
    print("\nCambio di regola ogni 500 prove: primo → XOR → secondo\n")
    print("| N | espansione | segmento | regola | al 90% (casi) | prove al 90% (mediana) | ultime 100 ≥ 0,9 | ultime 100 |")
    print("|---|---|---|---|---|---|---|---|")
    for cp, N, sc in LAVORI:
        if cp == "XOR": continue
        rr = [r for r in R if r["compito"] == cp and r["n"] == N and r["scolpita"] == sc]
        if not rr: continue
        for k, rg in enumerate(ORDINE):
            sg = [r["segmenti"][k] for r in rr]; p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
            print(f"| {N} | {'scolpita' if sc else 'fissa'} | {k + 1} | {rg} | {len(p)} / {len(sg)} | {int(np.median(p)) if p else '—'} | "
                  f"{sum(x['ultime_100'] >= 0.9 for x in sg)} / {len(sg)} | {np.mean([x['ultime_100'] for x in sg]):.2f} |")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    path = os.path.join(OUT, "scultura.jsonl")
    fatti = {(r["compito"], r["n"], r["scolpita"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(compito=cp, n=N, scolpita=sc, cubo=cb, uscita=u, stati=ST) for (cp, N, sc), cb, u in
            itertools.product(LAVORI, cubi, SEMI_USCITA) if (cp, N, sc, cb, u) not in fatti]
    jobs.sort(key=lambda d: -d["n"])                       # le più lunghe prima
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            esito = (f"90% a {r['prove_al_90']}, ultime 200 {r['ultime_200']:.2f}" if r["compito"] == "XOR" else
                     ", ".join(f"{x['regola']} {x['prove_al_90']} ({x['ultime_100']:.2f})" for x in r["segmenti"]))
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['compito']} | N {r['n']} | {'scolpita' if r['scolpita'] else 'fissa'} | "
                  f"cubo {r['cubo']} uscita {r['uscita']}: {esito} (ricablate {r['ricablate']}) ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
