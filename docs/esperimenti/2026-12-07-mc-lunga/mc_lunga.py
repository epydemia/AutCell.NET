"""Esperimento 28: memory capacity con ritardi lunghi e più neuroni letti.

Uso: python mc_lunga.py CARTELLA_OUT [processi]   (riprende da sola)
     MC28_T=N per una prova rapida (N cicli registrati invece di 30.000).

Perché: la MC della batteria usa ritardi 0–50 e 1.000 neuroni letti su 7.000 cicli, quindi
non può superare 51 e le reti migliori delle prove 26 e 27 ci sono già vicine (47–50).
Qui la stessa rete riceve lo stesso tipo d'ingresso del compito base (u uniforme in
[−1, 1], 20% dei neuroni, ampiezza 0,3 · guadagno) per 1.000 cicli di riscaldamento più
30.000 registrati. Si registrano 4.000 neuroni scelti a caso fra tutti (come nel compito
base: a 16³ quasi tutta la rete), e si allenano lettori ridge (70/30 nel tempo, ridge 1e-4
come sempre) su sottoinsiemi annidati di 500, 1.000, 2.000 e 4.000 neuroni:

- capacità lineare r²(k) per k = 0..300: MC50 (k 1–50, la misura vecchia) e MC300;
- capacità non lineare di grado 2 (Dambre et al. 2012): polinomi di Legendre
  P2(u(t−i)) e prodotti u(t−i)·u(t−j), 0 ≤ i < j ≤ 20; somma = C2;
- controllo: gli stessi lettori con stati e bersagli sfasati di T/2 (ogni r² del controllo è il
  livello del caso; la somma dice quanto pesa l'errore di stima);
- verifica: MC50 con 1.000 neuroni sui primi 7.000 cicli, il protocollo della batteria
  (deve tornare vicina ai valori delle prove 26–27).

Reti e condizioni (16³, 3 semi): α 0,1–1 con M0, J2, J4, M4 J2; prestazioni η 0,5 con M0,
J2, M4 (M = connessioni lontane della prova 26, J = ritardi eterogenei della prova 27).
A 32³ (semi 0–1): α 0,1–1 M0 e J2. Domande: quanto è grande davvero la memoria dei ritardi?
Cresce con i neuroni letti (limite del lettore) o si ferma (limite della rete)?
"""
import os, sys, json, time, fcntl
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-07-ritardi-var"))
import ritardi_var as rv        # config con connessioni lontane e ritardi eterogenei, reti, percorsi
import autcell
import ga5
from talamo2 import mappa, versione, hardware, eeg, C_IN, FRAC, Simulation, input_weights
from ga7 import to_ind as _to_ind
from autcell.analysis.tasks import task_scores

NETS = {"α 0,1–1": rv.NETS["α 0,1–1"], "prestazioni η 0,5": rv.NETS["prestazioni η 0,5"]}
CONDS = {"M0": (0, 0), "J2": (0, 2), "J4": (0, 4), "M4": (4, 0), "M4 J2": (4, 2)}
PLAN = {"α 0,1–1": ("M0", "J2", "J4", "M4 J2"), "prestazioni η 0,5": ("M0", "J2", "M4")}
SEEDS = (0, 1, 2)
BIG = ("M0", "J2")                     # α 0,1–1 a 32³, semi 0–1
WARM, T, EEG_N = 1000, int(os.environ.get("MC28_T", "30000")), 5000
N_READ = (500, 1000, 2000, 4000)
KMAX, D2 = 300, 20
OLD_T, OLD_WASH = 7000, 500             # protocollo della batteria per la verifica


def make_ind(nome, cond, lato):
    g = dict(NETS[nome]); M, J = CONDS[cond]
    return dict(_to_ind(g, mappa.base()), th_rate=g.get("th_rate", 1.0), long_range=M, long_delays="distance",
                jitter=J, lato=lato)


def targets(u):
    """Bersagli: u(t−k) per k 0..KMAX, poi P2(u(t−i)) e u(t−i)·u(t−j) per 0 ≤ i < j ≤ D2."""
    n = len(u)
    d = lambda k: np.concatenate([np.zeros(k), u[:n - k]])
    lin = [d(k) for k in range(KMAX + 1)]
    p2 = [1.5 * lin[i] ** 2 - 0.5 for i in range(D2 + 1)]
    cr = [lin[i] * lin[j] for i in range(D2 + 1) for j in range(i + 1, D2 + 1)]
    return np.stack(lin + p2 + cr, axis=1)


def readout(X, Y, t0, sizes, ridge=1e-4, frac=0.7):
    """r² sul test di lettori ridge annidati: per ogni n in ``sizes`` usa le prime n colonne.

    X (T × nmax, float32) viene standardizzato sul training sul posto; la matrice di Gram si
    calcola una volta (a blocchi, in float64) e i lettori più piccoli ne usano un angolo.
    """
    ntr = int((len(Y) - t0) * frac)
    tr, te = slice(t0, t0 + ntr), slice(t0 + ntr, len(Y))       # viste, niente copie
    mu = X[tr].mean(axis=0, dtype=np.float64); sd = X[tr].std(axis=0, dtype=np.float64)
    sd[sd < 1e-9] = np.inf                      # neuroni costanti: colonna nulla
    X -= mu.astype(np.float32); X *= (1 / sd).astype(np.float32)
    ym = Y[tr].mean(axis=0); Ytr = Y[tr] - ym
    G = np.zeros((X.shape[1], X.shape[1])); XY = np.zeros((X.shape[1], Y.shape[1]))
    for a in range(0, ntr, 4000):
        B = X[t0 + a:t0 + min(a + 4000, ntr)].astype(np.float64)
        G += B.T @ B; XY += B.T @ Ytr[a:a + 4000]
    Xte = X[te]; Yte = Y[te]
    out = {}
    for n in sizes:
        beta = np.linalg.solve(G[:n, :n] + ridge * ntr * np.eye(n), XY[:n])
        P = (Xte[:, :n] @ beta.astype(np.float32)).astype(np.float64) + ym
        Pc, Yc = P - P.mean(0), Yte - Yte.mean(0)
        num = (Pc * Yc).sum(0) ** 2; den = (Pc ** 2).sum(0) * (Yc ** 2).sum(0)
        out[n] = np.where(den > 1e-24, num / np.maximum(den, 1e-300), 0.0)
    return out


def summarize(r2):
    lin, nl = r2[:KMAX + 1], r2[KMAX + 1:]
    return dict(mc50=float(lin[1:51].sum()), mc100=float(lin[1:101].sum()), mc300=float(lin[1:].sum()),
                c2=float(nl.sum()), c2_p2=float(nl[:D2 + 1].sum()), c2_cross=float(nl[D2 + 1:].sum()),
                r2=[round(float(v), 4) for v in lin])


def run_job(j):
    t0 = time.time(); nome, cond, s, lato, out = j["nome"], j["cond"], j["seed"], j["lato"], j["out"]
    ind = make_ind(nome, cond, lato)
    ga5.SIDE = lato                       # sempre: i processi del pool riusano il modulo
    sim = Simulation(rv.config(ind, s)); shape = sim.topo.shape; n_all = int(np.prod(shape))
    win = input_weights(shape, FRAC, 0); quiet = (win.reshape(-1) == 0)
    pick = np.random.default_rng(1).permutation(n_all)[:max(N_READ)]
    amp = C_IN * ind["gain"]
    u = np.random.default_rng(s + 2800).uniform(-1, 1, WARM + T)
    X = np.empty((T, len(pick)), np.float32); mq = np.empty(T, np.float32)
    for t in range(WARM + T):
        sim.ext = (amp * u[t]) * win
        sim.step()
        if t >= WARM:
            a = sim.state.last_activity.reshape(-1)
            X[t - WARM] = a[pick]; mq[t - WARM] = a[quiet].mean()
    sim_secs = time.time() - t0
    u = u[WARM:]
    alive = float(sim.state.alive.mean()); frozen = float((X.std(axis=0) < 1e-6).mean())
    old = task_scores(X[:OLD_T, :1000].copy(), u[:OLD_T], OLD_WASH, max_delay=50, nl_delay=10)
    Y = targets(u)
    # un lettore alla volta tra i processi (Gram 4.000² e stati in float64 a blocchi).
    # Controllo: stati e bersagli sfasati di T/2. Si sposta Y invece di X (stesse coppie
    # stato–bersaglio di np.roll sugli stati, senza copiare 480 MB di stati).
    with open(os.path.join(HERE, ".lettori.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        res = readout(X, Y, KMAX, N_READ)
        ctl = readout(X, np.roll(Y, -(T // 2), axis=0), KMAX, (1000, max(N_READ)))
    del X
    np.save(os.path.join(out, "tracce", f"{j['key']}.npy"), mq[-EEG_N:])
    e = eeg(mq[-EEG_N:].astype(float))
    return dict(nome=nome, cond=cond, seed=s, lato=lato, gain=ind["gain"], long_range=ind["long_range"],
                jitter=ind["jitter"], cicli=T, riscaldamento=WARM, kmax=KMAX, d2=D2,
                lettori={str(n): summarize(v) for n, v in res.items()},
                controllo={str(n): {k: v for k, v in summarize(r).items() if k != "r2"} for n, r in ctl.items()},
                verifica=dict(mc=old["mc"], qc=old["qc"], xc=old["xc"], narma=old["narma_nrmse"]),
                alive=alive, frozen=frozen, act=float(mq.mean()), bianco=e, eeg=e["eeg"],
                cv=float(mq[-EEG_N:].std() / max(mq[-EEG_N:].mean(), 1e-12)),
                key=j["key"], secs=round(time.time() - t0, 1), secs_sim=round(sim_secs, 1),
                pacchetto=os.path.dirname(autcell.__file__))


def jobs_all(out):
    key = lambda n, c, s, l: f"{n}_{c}_s{s}_{l}".replace(" ", "_").replace(",", "")
    J = [dict(nome=n, cond=c, seed=s, lato=16, out=out, key=key(n, c, s, 16)) for n in PLAN for c in PLAN[n] for s in SEEDS]
    J += [dict(nome="α 0,1–1", cond=c, seed=s, lato=32, out=out, key=key("α 0,1–1", c, s, 32)) for c in BIG for s in (0, 1)]
    return sorted(J, key=lambda j: -(j["lato"] ** 3) * (26 + CONDS[j["cond"]][0]))


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="nessuna; eegscore4.py solo misura")
    path = os.path.join(OUT, "mc_lunga.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    todo = [j for j in jobs_all(OUT) if j["key"] not in done]
    print(f"{len(todo)} run da fare ({len(done)} già fatti), {nproc} processi; {meta['versione']}", flush=True)
    with Pool(nproc) as pool:
        for r in pool.imap_unordered(run_job, todo):
            r.update(meta)
            with open(path, "a") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            L = r["lettori"]
            print(f"[{time.strftime('%H:%M:%S')}] {r['nome']} {r['cond']} {r['lato']}³ s{r['seed']}: "
                  + " ".join(f"n{n} MC50 {L[n]['mc50']:.1f} MC300 {L[n]['mc300']:.1f} C2 {L[n]['c2']:.1f}" for n in ("1000", "4000"))
                  + f" | ctl4000 MC300 {r['controllo']['4000']['mc300']:.2f} | vecchia {r['verifica']['mc']:.1f} | {r['secs']:.0f}s",
                  flush=True)
    print("FINE", flush=True)
