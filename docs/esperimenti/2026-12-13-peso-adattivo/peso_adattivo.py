"""Esperimento 58: lettura cubo ×c + espansione con c piccolo (0,1) o con c che si adatta agli errori.

Domanda: si può avere la rapidità di c = 0,5 sulle regole lineari senza perdere la flessibilità
verso lo XOR, che nella prova 57 c'è solo con c = 0,25?

Peso adattivo: g = media mobile (τ 50 prove) del cancello del decadimento (1 quando R̄ di quella
sequenza è ≤ −0,8, cioè quando una sequenza sbaglia di seguito), e
    c = c_max − (c_max − c_min) · min(1, g / G),   c_max 0,5, c_min 0,1, G 0,05.
Finché nessuna sequenza sbaglia di seguito c resta 0,5 (rapido sulle regole lineari); quando una
regola nuova fa sbagliare di seguito qualche sequenza c scende verso 0,1 e l'espansione prende la
maggior parte della potenza dell'ingresso. Il peso c moltiplica la parte del cubo dopo la
normalizzazione, quindi abbassarlo spegne anche il contributo dei pesi vecchi sul cubo.
c si aggiorna dopo ogni premio e vale per tutta la prova successiva.

Come la prova 57 (`../2026-12-13-cambio-pesato/cambio_pesato.py`), banco della prova 52, stessi semi;
un terzo ordine "XOR → primo → secondo" mette lo XOR all'inizio (regola fissa per 500 prove).
Letture: c = 0,1, adattivo; per il terzo ordine anche c = 0,5 e 0,25 (gli altri due ordini con
quei pesi sono nella prova 57).

Uso: python peso_adattivo.py CARTELLA_STATI CARTELLA_OUT [processi]  |  python peso_adattivo.py _ OUT --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
sys.path.insert(0, os.path.join(HERE, "../2026-12-11-direzioni-deboli"))
sys.path.insert(0, os.path.join(HERE, "../2026-12-13-cambio-regola"))
from autcell.output_layer import RewardOutput, Espansione
from banco import REGOLE, FINESTRA, DEC, BLK
from cambio import SEG, SEMI_USCITA
from unione import Norma

ORDINI = {"primo → XOR → secondo": ("primo", "XOR", "secondo"),
          "secondo → primo → XOR": ("secondo", "primo", "XOR"),
          "XOR → primo → secondo": ("XOR", "primo", "secondo")}
C_MAX, C_MIN, G, TAU_G = 0.5, 0.1, 0.05, 50.0
LETTURE = ("0.1", "adattivo", "0.5", "0.25")


def lavori():
    for o in ORDINI:
        for lt in LETTURE:
            if lt in ("0.5", "0.25") and not o.startswith("XOR"):
                continue                                   # già nella prova 57
            yield o, lt


def gioca(j):
    t0 = time.time(); lt = j["lettura"]
    X = np.load(os.path.join(j["stati"], f"stati_s{j['cubo']}.npy"), mmap_mode="r")
    qs = np.load(os.path.join(j["stati"], f"seq_s{j['cubo']}.npy"))
    P, L, n = X.shape
    a0, a1 = FINESTRA["durante"]; s = 10 * j["cubo"] + j["uscita"]
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + s)
    ny, nh = Norma(), Norma()
    out = RewardOutput(n + 1000, 2, rate=0.05, sigma=0.5, tau_e=10.0, hold=DEC, decay=0.1, normalizza=False, seed=4000 + s)
    ordine = ORDINI[j["ordine"]]
    c = C_MAX if lt == "adattivo" else float(lt); g = 0.0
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
        if lt == "adattivo":
            g += (gates[-1] - g) / TAU_G
            c = C_MAX - (C_MAX - C_MIN) * min(1.0, g / G)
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
    R = [json.loads(l) for l in open(os.path.join(OUT, "peso_adattivo.jsonl"))]
    print("| ordine | lettura | segmento | regola | al 90% (casi) | prove al 90% (mediana) | (max) | ultime 100 ≥ 0,9 | ultime 100 | cancello | c medio |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for o, lt in lavori():
        rr = [r for r in R if r["ordine"] == o and r["lettura"] == lt]
        if not rr: continue
        for k, rg in enumerate(ORDINI[o]):
            sg = [r["segmenti"][k] for r in rr]; p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
            print(f"| {o} | {lt} | {k + 1} | {rg} | {len(p)} / {len(sg)} | {int(np.median(p)) if p else '—'} | "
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
    path = os.path.join(OUT, "peso_adattivo.jsonl")
    fatti = {(r["ordine"], r["lettura"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    jobs = [dict(ordine=o, lettura=lt, cubo=cb, uscita=u, stati=ST) for (o, lt), cb, u in
            itertools.product(list(lavori()), cubi, SEMI_USCITA) if (o, lt, cb, u) not in fatti]
    print(f"{len(jobs)} apprendimenti da fare", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "a") as fh:
        for r in p.imap_unordered(gioca, jobs):
            r.pop("stati"); fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {r['ordine']} | {r['lettura']} | cubo {r['cubo']} uscita {r['uscita']}: "
                  + ", ".join(f"{x['regola']} {x['prove_al_90']} ({x['ultime_100']:.2f}, c {x['c_medio']:.2f})" for x in r["segmenti"])
                  + f" ({r['secs']:.0f} s)", flush=True)
    tabella(OUT)
