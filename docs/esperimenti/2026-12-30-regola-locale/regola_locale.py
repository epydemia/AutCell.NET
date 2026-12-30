"""Esperimento 63: lettura con errore locale (regola delta) sugli stati della prova 62.

La prova 62 ha mostrato che gli stati del cubo contengono tutti gli otto compiti (decodificatore
ideale al 100%), ma la lettura che impara per perturbazione dei nodi ne impara solo cinque. Qui si
cambia solo la regola d'uscita e si tengono gli stessi stati, le stesse feature e gli stessi compiti.

Regola "a due compartimenti" (forma a frequenze della regola di Urbanczik e Senn, che si riduce alla
regola delta). Ogni prova:
  z   = ingresso della lettura mediato sulla finestra di decisione (gli ultimi 10 cicli del terzo
        stimolo): [Norma(y), Norma(h)] come nel decodificatore della prova 62, più 1 (soglia);
  u   = W z, il "basale" delle due unità d'uscita; la scelta è l'unità con u più grande;
  R   = +1 se la scelta è giusta, −1 se no: è l'unico segnale dall'ambiente;
  t   = l'"apicale", ricavato da scelta e premio: l'unità scelta riceve t = R, l'altra t = −R.
        In un compito a due scelte il premio dice anche quale uscita era giusta;
  ΔW  = η (t − u) zᵀ / (|z|² + 1)            regola delta normalizzata (NLMS).
Varianti:
  delta     aggiorna a ogni prova;
  errori    aggiorna solo quando R = −1 (il premio negativo apre la plasticità, terzo fattore);
  delta, cubo   la regola delta con le sole feature del cubo (Norma(y)), senza espansione.
Controllo: etichette mescolate fra le prove (la risposta giusta presa da un'altra prova a caso);
l'accuratezza deve restare al caso.

η in {0,02; 0,1; 0,5; 1} (1 aggiunto dopo la prima corsa, perché il migliore della regola delta era 0,5, al bordo): tutti i valori sono in risultati.txt; nel confronto principale c'è il valore
con la media migliore delle ultime 200 su tutti i compiti, lo stesso per tutti i compiti.

Uso: python regola_locale.py CARTELLA_STATI CARTELLA_OUT [processi]  |  ... --tabella
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-15-difficolta"))
from difficolta import COMPITI, FIN, SEQ, SEMI_USCITA, Norma, Espansione, BLK

ETA = (0.02, 0.1, 0.5, 1.0)
REGOLE = ("delta", "errori", "delta, cubo")


def feature(ST, cubo, uscita):
    """Ingresso della lettura mediato sulla finestra di decisione, con l'espansione della prova 62
    per lo stesso cubo e seme d'uscita (seme 5000 + 10·cubo + uscita). In cache accanto agli stati."""
    p = os.path.join(ST, f"feat_s{cubo}_u{uscita}.npy")
    if os.path.exists(p):
        return np.load(p)
    X = np.load(os.path.join(ST, f"stati_s{cubo}.npy"), mmap_mode="r")
    P, L, n = X.shape; a0, a1 = FIN
    E = Espansione(n, 1000, fan_in=32, frazione=0.2, seed=5000 + 10 * cubo + uscita)
    ny, nh = Norma(), Norma(); F = np.zeros((P, n + 1000), np.float32)
    for i in range(P):
        Y = np.asarray(X[i], dtype=np.float64)
        for t in range(L):
            z = np.concatenate([ny(Y[t]), nh(E.step(Y[t]))])
            if a0 <= t < a1: F[i] += z / (a1 - a0)
    np.save(p, F)
    return F


def impara(F, giuste, regola, eta):
    """Apprendimento online, prova per prova. giuste[i] = 0 se la risposta giusta è X, 1 se Y."""
    P = len(F)
    Z = np.hstack([F, np.ones((P, 1))]).astype(np.float64)
    W = np.zeros((2, Z.shape[1])); ok = np.zeros(P, bool)
    for i in range(P):
        z = Z[i]; u = W @ z
        k = 0 if u[0] >= u[1] else 1                       # pari: X, come la lettura della prova 62
        ok[i] = k == giuste[i]; R = 1.0 if ok[i] else -1.0
        if regola == "errori" and R > 0:
            continue
        t = np.full(2, -R); t[k] = R                       # apicale: dalla scelta e dal premio
        W += eta * np.outer(t - u, z) / (z @ z + 1.0)
    return ok


def misure(ok, qs):
    okv = ok.astype(float); P = len(okv)
    m = np.convolve(okv, np.ones(BLK) / BLK, "valid") >= 0.9
    return dict(acc=[float(okv[b:b + BLK].mean()) for b in range(0, P, BLK)],
                prove_al_90=int(np.argmax(m)) + BLK if m.any() else None,
                ultime_200=float(okv[-200:].mean()), ultime_500=float(okv[-500:].mean()),
                per_sequenza={q: float(okv[qs == q][-30:].mean()) for q in SEQ})


def lavora(args):
    ST, cubo, uscita = args; t0 = time.time()
    F = feature(ST, cubo, uscita); n = F.shape[1] - 1000
    qs = np.array([str(q) for q in np.load(os.path.join(ST, f"seq_s{cubo}.npy"))])
    rng = np.random.default_rng(6300 + 10 * cubo + uscita); perm = rng.permutation(len(qs))
    res = []
    for cp, f in COMPITI.items():
        g = np.array([0 if f(q) == "X" else 1 for q in qs])
        for regola, eta in itertools.product(REGOLE, ETA):
            Fr = F[:, :n] if regola == "delta, cubo" else F
            res.append(dict(compito=cp, cubo=cubo, uscita=uscita, regola=regola, eta=eta,
                            **misure(impara(Fr, g, regola, eta), qs)))
        for eta in ETA:                                    # controllo: etichette di un'altra prova
            res.append(dict(compito=cp, cubo=cubo, uscita=uscita, regola="mescolate", eta=eta,
                            **misure(impara(F, g[perm], "delta", eta), qs)))
    for r in res: r["secs"] = round(time.time() - t0, 1)
    return res


def carica(OUT):
    return [json.loads(l) for l in open(os.path.join(OUT, "regola_locale.jsonl"))]


def migliore_eta(R, regola):
    """η con la media più alta delle ultime 200 su compiti e casi (stesso η per tutti i compiti).
    Prima era la mediana sugli otto compiti, che con molti compiti a 1,00 non distingueva i valori."""
    return max(ETA, key=lambda e: np.mean([r["ultime_200"] for r in R if r["regola"] == regola and r["eta"] == e]))


def riga(rr):
    p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
    return (f"{len(p)} / {len(rr)} | {int(np.median(p)) if p else '—'} | "
            f"{sum(r['ultime_200'] >= 0.9 for r in rr)} / {len(rr)} | {np.mean([r['ultime_200'] for r in rr]):.2f}")


def tabella(OUT):
    R = carica(OUT)
    print("Celle: casi che toccano il 90% / casi | prove al 90% (mediana) | casi stabili (ultime 200 ≥ 0,9) | media ultime 200\n")
    for regola in REGOLE + ("mescolate",):
        print(f"\n### {regola}\n")
        print("| compito | " + " | ".join(f"η {e}: al 90% | mediana | stabili | ultime 200" for e in ETA) + " |")
        print("|---|" + "---|---|---|---|" * len(ETA))
        for cp in COMPITI:
            print(f"| {cp} | " + " | ".join(riga([r for r in R if r["regola"] == regola and r["eta"] == e and r["compito"] == cp]) for e in ETA) + " |")
    print("\nη scelto (media migliore delle ultime 200 su tutti i compiti): " +
          ", ".join(f"{g} {migliore_eta(R, g)}" for g in REGOLE))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
    if "--tabella" in sys.argv:
        tabella(OUT); sys.exit()
    from multiprocessing import Pool
    ST = os.path.abspath(sys.argv[1]); nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    cubi = sorted(int(f[7:-4]) for f in os.listdir(ST) if f.startswith("stati_s"))
    jobs = [(ST, c, u) for c, u in itertools.product(cubi, SEMI_USCITA)]
    t0 = time.time()
    with Pool(nproc) as p, open(os.path.join(OUT, "regola_locale.jsonl"), "w") as fh:
        for rr in p.imap_unordered(lavora, jobs):
            for r in rr:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] cubo {rr[0]['cubo']} uscita {rr[0]['uscita']} fatto", flush=True)
    tabella(OUT)
