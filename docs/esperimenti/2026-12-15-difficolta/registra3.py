"""Esperimento 62, passo 1: registra l'attività del cubo (baseline 7, 16³) durante sequenze di TRE
stimoli (A o B, 8 sequenze), ciclo per ciclo, senza strato d'uscita. È `registra.py` della prova 52
con un terzo stimolo: stessi pattern A e B, stessi tempi, stesso riscaldamento.

Lo strato d'uscita non agisce sul cubo (prove 44–50: tracce identiche fra le condizioni), quindi
l'apprendimento dell'uscita è una funzione dei soli stati del cubo: con gli stati registrati si
può rigiocare esattamente qualunque variante dell'uscita (`banco.py`) in pochi secondi invece di
mezz'ora per run sul Pi. Le varianti migliori si confermano poi ad anello chiuso.

Prova: tre volte stimolo (20 cicli) + pausa (20), 120 cicli.
Uso: python registra.py CARTELLA_OUT [semi, es. 0,1,2] [prove] [rete, default baseline7]
(con "baseline6" registra la rete della prova 50: controllo del banco.)
Salva per seme: stati_sS.npy (prove × 120 × 4096, float16), seq_sS.npy (le sequenze), meta_sS.json.
"""
import os, sys, json, time, tomllib, platform, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, ROOT)
from autcell import Config, Simulation

LATO, STIM, PAUSA, WARM, C_IN, FRAC = 16, 20, 20, 1000, 0.3, 0.1
SEQ = tuple(a + b + c for a in "AB" for b in "AB" for c in "AB")
L = 3 * (STIM + PAUSA)


def versione():
    r = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout.strip()
    return f"{r('rev-parse', '--short', 'HEAD')} (branch {r('rev-parse', '--abbrev-ref', 'HEAD')})"


def hardware(nproc):
    import numba
    return (f"Raspberry Pi 4 ({platform.machine()}, {os.cpu_count()} core), {nproc} processi × 1 thread Numba; "
            f"Python {platform.python_version()}, NumPy {np.__version__}, Numba {numba.__version__}")


def registra(args):
    out, seed, prove, nproc, rete = args
    t0 = time.time()
    d = tomllib.load(open(os.path.join(ROOT, f"configs/{rete}.toml"), "rb"))
    d["grid"]["shape"] = [LATO] * 3; d["init"]["seed"] = seed; d["run"]["backend"] = "numba"
    sim = Simulation(Config.from_dict(d))
    n = int(np.prod(sim.topo.shape))
    perm = np.random.default_rng(1000 + seed).permutation(n); k = int(FRAC * n)   # stimoli della prova 50
    ind = lambda idx: np.isin(np.arange(n), idx).astype(np.float32).reshape(sim.topo.shape)
    amp = C_IN * sim.config.neuron.gain
    pat = {"A": ind(perm[:k]) * amp, "B": ind(perm[k:2 * k]) * amp}
    rr = np.random.default_rng(3000 + seed)
    for _ in range(WARM):
        sim.ext = None; sim.step()
    X = np.lib.format.open_memmap(os.path.join(out, f"stati_s{seed}.npy"), "w+", np.float16, (prove, L, n))
    qs = []
    for i in range(prove):
        q = SEQ[rr.integers(len(SEQ))]; qs.append(q)
        exts = sum(([pat[s]] * STIM + [None] * PAUSA for s in q), [])
        for t, e in enumerate(exts):
            sim.ext = e; sim.step()
            X[i, t] = sim.state.last_activity.reshape(-1)
    X.flush()
    np.save(os.path.join(out, f"seq_s{seed}.npy"), np.array(qs))
    meta = dict(seed=seed, prove=prove, lato=LATO, stim=STIM, pausa=PAUSA, warm=WARM, rete=f"{rete} (configs/{rete}.toml)",
                versione=versione(), hardware=hardware(nproc), secs=round(time.time() - t0, 1),
                attivita=float(X[-50:].astype(np.float32).mean()), vivi=float(sim.state.alive.mean()))
    json.dump(meta, open(os.path.join(out, f"meta_s{seed}.json"), "w"), ensure_ascii=False)
    return meta


if __name__ == "__main__":
    from multiprocessing import Pool
    out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
    semi = [int(s) for s in (sys.argv[2] if len(sys.argv) > 2 else "0,1,2").split(",")]
    prove = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
    rete = sys.argv[4] if len(sys.argv) > 4 else "baseline7"
    with Pool(len(semi)) as p:
        for m in p.imap_unordered(registra, [(out, s, prove, len(semi), rete) for s in semi]):
            print(json.dumps(m, ensure_ascii=False), flush=True)
