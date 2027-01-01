"""Prova 65: consolidamento dei pesi d'uscita (idea di Francesco), sugli stati delle prove 62 e 64.

Idea (nota di Francesco al documento sui neuroni frattali): se un ramo è saturo e l'errore resta
basso, la dimenticanza va a zero e il ramo non dimentica più. Nella lettura delta della prova 63 non
c'è un decadimento dei pesi: si dimentica perché l'apprendimento nuovo sovrascrive i pesi vecchi.
Qui quindi il consolidamento abbassa la plasticità di ogni peso:

  ΔW_ki = η (1 − c_ki) (t_k − u_k) z_i / (|z|² + 1)          regola delta (NLMS) della prova 63
  Ā     ← Ā + (ok − Ā) / 50                                   accuratezza recente (dal premio)
  c_ki  ← c_ki + κ s_ki (1 − c_ki)      se Ā ≥ 0,9            consolidamento
  c_ki  ← c_ki (1 − ρ)                  altrimenti            lento ritorno alla plasticità

Due criteri per s (quali pesi consolidare):
  saturo    s_ki = |W_ki| / max_j |W_kj|  (Francesco: il ramo "saturo", il peso grande);
  utile     s_ki = ω_ki / max_j ω_kj, ω = somma nel tempo di (t_k − u_k)·z_i·ΔW_ki, il contributo del
            peso alla riduzione dell'errore (synaptic intelligence, Zenke, Poole e Ganguli 2017).
Confronto dalla letteratura, che protegge direzioni dell'ingresso invece di singoli pesi:
  proiezione  (orthogonal weights modification, Zeng, Chen, Cui e Yu 2019): gli ingressi delle
            prove con Ā ≥ 0,9 si accumulano nelle righe di Z, e la correzione usa l'ingresso proiettato
            P z, con P = I − Zᵀ (αI + Z Zᵀ)⁻¹ Z:
              ΔW = η (t − u) (P z)ᵀ / (zᵀ P z + 1).
            Le direzioni viste molte volte nelle prove riuscite (energia ≫ α) non si correggono più;
            quelle deboli (il rumore fra prova e prova) restano libere. α in unità di |z|² medio.
            Tenuto a parte: (αI + Z Zᵀ)⁻¹ si aggiorna riga per riga (inversa a blocchi).
Controlli: la regola delta senza consolidamento con η 1 (riferimento), 0,5 e 0,25 (imparare più
piano protegge da solo?).

Due misure, sempre con le feature "cubo + espansione" della prova 62 (cache feat_s{c}_u{u}.npy):
  cambio    tre segmenti da 500 prove, regola A → B → A (coppie in CAMBI);
  domini    due segmenti da 600 prove con lo stesso compito su due metà delle sequenze: prima quelle
            che iniziano con A, poi quelle che iniziano con B (dimenticanza catastrofica classica).
Le prove di allenamento vengono dalle prove 0–1299 (in ordine casuale, con ripetizione fra
segmenti); le prove 1300–1499 sono la sonda: ogni 25 prove si misura l'accuratezza dei pesi fermi
sulla sonda, per il compito A e per il compito B (o per i due domini).

Uso: python consolidamento.py OUT STATI[,STATI...] [processi]   |   ... --prova (poche corse)
"""
import os, sys, json, time, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-15-difficolta"))
from difficolta import COMPITI, SEQ, SEMI_USCITA

NOT = lambda f: (lambda q: "Y" if f(q) == "X" else "X")
CAMBI = {"terzo → primo": ("terzo", "primo"),
         "primo → maggioranza": ("primo", "maggioranza"),
         "maggioranza → XOR 2-3": ("maggioranza", "XOR 2-3"),
         "terzo → inverso": ("terzo", "inverso del terzo")}
DOMINI = ("parità", "XOR 1-2", "terzo")
SEG_CAMBIO, SEG_DOMINI, SONDA_OGNI, TAU_A = 500, 600, 25, 50.0
PROIEZ = (0.01, 0.1, 1)   # dopo la prova breve: α 30 e 1000 non proteggono nulla
NMAX = 1600                                                   # più delle prove di una corsa
ADDESTRA, SONDA = np.arange(1300), np.arange(1300, 1500)


def compito(nome):
    return NOT(COMPITI["terzo"]) if nome == "inverso del terzo" else COMPITI[nome]


def varianti():
    V = [dict(nome="delta η 1", eta=1.0), dict(nome="delta η 0,5", eta=0.5), dict(nome="delta η 0,25", eta=0.25)]
    for crit, k, r in itertools.product(("saturo", "utile"), (0.002, 0.01, 0.05), (0.0, 0.002, 0.02)):
        V.append(dict(nome=f"{crit} κ {k} ρ {r}", eta=1.0, crit=crit, kappa=k, rho=r))
    V += [dict(nome=f"proiezione α {a}", eta=1.0, proj=a) for a in PROIEZ]
    return V


class Lettura:
    def __init__(self, d, v):
        self.W = np.zeros((2, d)); self.v = v; self.A = 0.5
        self.c = np.zeros((2, d)); self.om = np.zeros((2, d)); self.alfa = None
        if v.get("proj"):
            self.Zb = np.zeros((NMAX, d)); self.Mb = np.zeros((NMAX, NMAX)); self.n = 0

    def scegli(self, z):
        u = self.W @ z
        return u, (0 if u[0] >= u[1] else 1)

    def impara(self, z, giusta):
        u, k = self.scegli(z); ok = k == giusta; R = 1.0 if ok else -1.0
        t = np.full(2, -R); t[k] = R; e = t - u
        a = self.v.get("proj")
        if a and self.n:
            Z, M = self.Zb[:self.n], self.Mb[:self.n, :self.n]
            pz = z - ((Z @ z) @ M) @ Z          # P z: niente correzioni lungo le direzioni protette
        else:
            pz = z
        g = np.outer(e, pz) / (z @ pz + 1.0)
        dW = self.v["eta"] * (1.0 - self.c) * g
        self.W += dW
        self.A += (float(ok) - self.A) / TAU_A
        if a and self.A >= 0.9 and self.n < NMAX:           # aggiunge z a Z e aggiorna M = (αI + Z Zᵀ)⁻¹
            if self.alfa is None: self.alfa = a * float(z @ z)
            n = self.n; Z, M = self.Zb[:n], self.Mb[:n, :n]
            vz = Z @ z; b = M @ vz; sc = self.alfa + z @ z - vz @ b
            M += np.outer(b, b) / sc
            self.Mb[:n, n] = self.Mb[n, :n] = -b / sc; self.Mb[n, n] = 1.0 / sc
            self.Zb[n] = z; self.n = n + 1
        crit = self.v.get("crit")
        if crit:
            if crit == "utile":
                self.om += np.outer(e, z) * dW                  # contributo alla riduzione dell'errore (≥ 0)
                s = self.om
            else:
                s = np.abs(self.W)
            s = s / (s.max(axis=1, keepdims=True) + 1e-12)
            if self.A >= 0.9:
                self.c += self.v["kappa"] * s * (1.0 - self.c)
            elif self.v["rho"] > 0:
                self.c *= 1.0 - self.v["rho"]
        return ok

    def sonda(self, Z, g):
        return float(np.mean(np.argmax(Z @ self.W.T, axis=1) == g))   # a parità vince X, come in scegli


def etichette(qs, f):
    return np.array([0 if f(str(q)) == "X" else 1 for q in qs])


def corsa(Z, qs, segmenti, v, seme, sonde):
    """segmenti: lista di (etichette, indici ammessi, lunghezza); sonde: dict nome -> (etichette, maschera sulla sonda)."""
    L = Lettura(Z.shape[1], v); rng = np.random.default_rng(seme)
    ok, traccia, fine, cmedio = [], {n: [] for n in sonde}, [], []
    for gl, idx, n in segmenti:
        ordine = rng.choice(idx, size=n, replace=True) if len(idx) < n else rng.permutation(idx)[:n]
        for i in ordine:
            ok.append(L.impara(Z[i], gl[i]))
            if len(ok) % SONDA_OGNI == 0:
                for nm, (gs, m) in sonde.items():
                    traccia[nm].append(L.sonda(Z[SONDA][m], gs[SONDA][m]))
                cmedio.append(float(L.c.mean()) if "proj" not in v else L.n)
        fine.append({nm: L.sonda(Z[SONDA][m], gs[SONDA][m]) for nm, (gs, m) in sonde.items()})
    return np.array(ok), traccia, fine, cmedio


def al90(okv):
    m = np.convolve(okv.astype(float), np.ones(50) / 50, "valid") >= 0.9
    return int(np.argmax(m)) + 50 if m.any() else None


def lavora(args):
    ST, cubo, uscita, solo = args; t0 = time.time()
    F = np.load(os.path.join(ST, f"feat_s{cubo}_u{uscita}.npy"))
    Z = np.hstack([F, np.ones((len(F), 1))]).astype(np.float64)
    qs = np.array([str(q) for q in np.load(os.path.join(ST, f"seq_s{cubo}.npy"))])
    tutte = np.ones(len(SONDA), bool); base = os.path.basename(ST.rstrip("/"))
    V = varianti() if not solo else [v for v in varianti() if v["nome"] in solo]
    res = []
    for ci, (nome, (a, b)) in enumerate(CAMBI.items()):
        ga, gb = etichette(qs, compito(a)), etichette(qs, compito(b))
        confl = (ga != gb)[SONDA]
        sonde = {"A": (ga, tutte), "B": (gb, tutte), "A in conflitto": (ga, confl), "A d'accordo": (ga, ~confl)}
        segs = [(ga, ADDESTRA, SEG_CAMBIO), (gb, ADDESTRA, SEG_CAMBIO), (ga, ADDESTRA, SEG_CAMBIO)]
        for v in V:
            ok, tr, fine, cm = corsa(Z, qs, segs, v, 6500 + 100 * cubo + 10 * uscita + ci, sonde)
            s = SEG_CAMBIO
            res.append(dict(misura="cambio", caso=nome, variante=v["nome"], stati=base, cubo=cubo, uscita=uscita,
                            A1_al90=al90(ok[:s]), B_al90=al90(ok[s:2 * s]), A3_al90=al90(ok[2 * s:]),
                            A3_prime50=float(ok[2 * s:2 * s + 50].mean()), B_prime50=float(ok[s:s + 50].mean()),
                            B_ultime100=float(ok[2 * s - 100:2 * s].mean()), A3_ultime100=float(ok[-100:].mean()),
                            fine=fine, traccia=tr, c_medio=cm))
    for di, nome in enumerate(DOMINI):
        g = etichette(qs, compito(nome)); d1 = np.array([q[0] == "A" for q in qs])
        sonde = {"dominio 1": (g, d1[SONDA]), "dominio 2": (g, ~d1[SONDA]), "tutte": (g, tutte)}
        segs = [(g, ADDESTRA[d1[ADDESTRA]], SEG_DOMINI), (g, ADDESTRA[~d1[ADDESTRA]], SEG_DOMINI)]
        for v in V:
            ok, tr, fine, cm = corsa(Z, qs, segs, v, 6600 + 100 * cubo + 10 * uscita + di, sonde)
            res.append(dict(misura="domini", caso=nome, variante=v["nome"], stati=base, cubo=cubo, uscita=uscita,
                            D1_al90=al90(ok[:SEG_DOMINI]), D2_al90=al90(ok[SEG_DOMINI:]),
                            fine=fine, traccia=tr, c_medio=cm))
    for r in res: r["secs"] = round(time.time() - t0, 1)
    return res


if __name__ == "__main__":
    from multiprocessing import Pool
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True)
    STATI = [os.path.abspath(s) for s in sys.argv[2].split(",")]
    nproc = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 3
    prova = "--prova" in sys.argv
    solo = ("delta η 1", "proiezione α 1", "proiezione α 30", "proiezione α 1000") if prova else None
    jobs = [(st, c, u, solo) for st in STATI for c in (0, 1, 2) for u in SEMI_USCITA]
    if prova: jobs = jobs[:1]
    path = os.path.join(OUT, "prova.jsonl" if prova else "consolidamento.jsonl")
    fatti = set()
    if os.path.exists(path) and not prova:
        fatti = {(r["stati"], r["cubo"], r["uscita"]) for r in map(json.loads, open(path))}
    jobs = [j for j in jobs if (os.path.basename(j[0].rstrip("/")), j[1], j[2]) not in fatti]
    print(f"{len(jobs)} lavori", flush=True); t0 = time.time()
    with Pool(nproc) as p, open(path, "w" if prova else "a") as fh:
        for rr in p.imap_unordered(lavora, jobs):
            for r in rr: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"[{(time.time() - t0) / 60:.1f} min] {rr[0]['stati']} cubo {rr[0]['cubo']} uscita {rr[0]['uscita']} fatto "
                  f"({rr[-1]['secs']:.0f} s)", flush=True)
    print("FINE", flush=True)
