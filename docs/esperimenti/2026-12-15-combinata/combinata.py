"""Esperimento 61: lettura di riferimento con espansione scolpita.

Unisce i due risultati migliori delle prove 59 e 60:
  - lettura z = [c · Norma(y), Norma(h)] con c adattivo a discesa immediata e risalita lenta
    (τ_su 200 prove, prova 59);
  - espansione che si scolpisce (prova 60): ogni 50 prove, fra le unità con almeno 200 prove di
    vita, il 3% con utilità |W[X, n+j] − W[Y, n+j]| più bassa viene ricablato.
Nella lettura combinata gli ingressi dell'espansione sono le colonne n … n+N−1 di W; la loro
normalizzazione è la classe Norma (non RewardOutput), quindi al ricablaggio media e varianza mobili
di quell'unità in Norma vanno alla mediana delle altre unità.

Tre ordini (come la prova 58), regola che cambia ogni 500 prove, banco della prova 52, stessi semi
(espansione 5000 + s, uscita 4000 + s, ricablaggio 7000 + s), espansione fissa o scolpita.
Controllo: con l'espansione fissa i primi due ordini devono riprodurre la prova 59 (τ_su 200).

Uso: python combinata.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python combinata.py _ OUT --tabella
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
from peso_adattivo import ORDINI, C_MAX, C_MIN, G, TAU_G

TAU_SU = 200
N = 1000
OGNI, QUOTA, VITA = 50, 0.03, 200


def ricabla(E, out, nh, n, j, rng, theta0):
    """Nuovi ingressi e segni per l'unità j; pesi, traccia, soglia e statistiche di Norma ripartono."""
    a, b = E.P.indptr[j], E.P.indptr[j + 1]
    E.P.indices[a:b] = rng.choice(E.n_in, E.fan_in, replace=False)
    E.P.data[a:b] = rng.choice((-1.0, 1.0), E.fan_in) / np.sqrt(E.fan_in)
    E.P.has_sorted_indices = False
    E.theta[j] = theta0
    out.W[:, n + j] = 0.0; out.e[:, n + j] = 0.0
    altri = np.ones(E.n_exp, bool); altri[j] = False
    nh.m[j] = np.median(nh.m[altri]); nh.v[j] = np.median(nh.v[altri])


def gioca(j):
    t0 = time.time(); scolpita = j["scolpita"]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, N, fan_in=32, frazione=0.2, seed=5000 + s); theta0 = float(E.theta[0])
    ny, nh = Norma(), Norma()
    out = RewardOutput(n + N, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=False, seed=4000 + s)
    rng = np.random.default_rng(7000 + s); nascita = np.zeros(N, int); ricablate = 0; mai = np.ones(N, bool)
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
        c = bers if bers < c else c + (bers - c) / TAU_SU
        if scolpita and (i + 1) % OGNI == 0:
            idonee = np.flatnonzero(i + 1 - nascita >= VITA)
            k = min(int(round(QUOTA * N)), len(idonee))
            if k:
                ut = np.abs(out.W[0, n + idonee] - out.W[1, n + idonee])
                for u in idonee[np.argsort(ut)[:k]]:
                    ricabla(E, out, nh, n, u, rng, theta0); nascita[u] = i + 1; mai[u] = False
                ricablate += k
    okv = np.array(ok, float); seg = []
    for k, rg in enumerate(ordine):
        o = okv[k * SEG:(k + 1) * SEG]
        m = np.convolve(o, np.ones(BLK) / BLK, "valid") >= 0.9
        seg.append(dict(regola=rg, prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                        ultime_100=float(o[-100:].mean()), cancello=float(np.mean(gates[k * SEG:(k + 1) * SEG])),
                        c_medio=float(np.mean(cs[k * SEG:(k + 1) * SEG]))))
    return dict(j, acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)], segmenti=seg,
                c=[float(np.mean(cs[b:b + BLK])) for b in range(0, P, BLK)], ricablate=ricablate,
                mai_ricablate=float(mai.mean()), ok=[int(x) for x in ok], secs=round(time.time() - t0, 1))


def tabella(OUT):
    R = [json.loads(l) for l in open(os.path.join(OUT, "combinata.jsonl"))]
    print("| ordine | espansione | segmento | regola | al 90% (casi) | prove al 90% (mediana) | (max) | ultime 100 ≥ 0,9 | ultime 100 | cancello | c medio |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for o in ORDINI:
        for sc in (False, True):
            rr = [r for r in R if r["ordine"] == o and r["scolpita"] == sc]
            if not rr: continue
            for k, rg in enumerate(ORDINI[o]):
                sg = [r["segmenti"][k] for r in rr]; p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
                print(f"| {o} | {'scolpita' if sc else 'fissa'} | {k + 1} | {rg} | {len(p)} / {len(sg)} | {int(np.median(p)) if p else '—'} | "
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
    path = os.path.join(OUT, "combinata.jsonl")
    fatti = {(r["ordine"], r["scolpita"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(ordine=o, scolpita=sc, cubo=cb, uscita=u, stati=ST) for o, sc, cb, u in
            itertools.product(ORDINI, (True, False), cubi, SEMI_USCITA) if (o, sc, cb, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['ordine']} | {'scolpita' if r['scolpita'] else 'fissa'} | cubo {r['cubo']} uscita {r['uscita']}: "
                  + ", ".join(f"{x['regola']} {x['prove_al_90']} ({x['ultime_100']:.2f}, c {x['c_medio']:.2f})" for x in r["segmenti"])
                  + f" (ricablate {r['ricablate']}) ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
