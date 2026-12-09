"""Esperimento 36: il ritmo nel silenzio è un orologio? Rivalutazione delle baseline 3–5 con
il punteggio v2 (rumore di lettura + periodi finti), su MLX (BatchSimulation).

Uso: python rivaluta.py [semi]          (default 4 semi: 0–3)
     AUTCELL_BATCH=jax python rivaluta.py  (GPU Nvidia; default mlx)
Scrive rivaluta.jsonl (una riga per rete e seme) con versione, hardware e backend.

Compito "ritmo60" come negli esperimenti 21–33 (lunghi.run_task): battito di 2 cicli sul 10%
dei neuroni, ampiezza 0,5 · guadagno (per neurone, con due popolazioni), 5 battiti di periodo
60 e 3 periodi di silenzio, 13.200 cicli, lettore su 500 neuroni senza ingresso, scarto 2.000.
Poi la stessa rete senza nessun ingresso per 3.000 cicli: quanto si muove ancora.
"""
import os, sys, json, time, subprocess, platform
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "docs/esperimenti/2026-12-08-due-popolazioni"))
import numpy as np
from autcell.cli import _load_config
from autcell import Simulation
import importlib
BACKEND = os.environ.get("AUTCELL_BATCH", "mlx")
BatchSimulation = importlib.import_module(f"autcell.{BACKEND}_batch").BatchSimulation
import autcell.analysis.long_tasks as LT
from autcell.analysis.memory import ridge_r2

T, P, T0, N_READ, EV, FREE = 13_200, 60, 2_000, 500, 0.5, 3_000
SEEDS = range(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
SIDE = ['grid.shape=[32,32,32]', 'run.backend="numpy"']
NETS = {   # nome: (file di configurazione, due popolazioni?)
    "baseline 3 α 0,1–1": ("configs/baseline3-alfa-eterogeneo.toml", False),
    "baseline 3 prestazioni α 0,91": ("configs/baseline3-prestazioni-a091.toml", False),
    "baseline 4 α J2": ("configs/baseline4-alfa-j2.toml", False),
    "baseline 5 lenta pura": ("configs/baseline5-moduli-lenta.toml", False),
    "baseline 5 moduli 50/50": ("configs/baseline5-moduli-lenta.toml", True),
}
OUT = os.path.join(HERE, os.environ.get("RIVALUTA_OUT", "rivaluta.jsonl"))


def versione():
    return subprocess.run(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()


def hardware():
    if BACKEND == "jax":
        import jax
        return f"{platform.machine()}, {jax.devices()[0]}, JAX {jax.__version__}, NumPy {np.__version__}, BatchSimulation"
    import mlx.core as mx
    return f"{platform.machine()} {platform.mac_ver()[0]} (Mac M1), MLX {mx.__version__}, NumPy {np.__version__}, BatchSimulation"


def lock(X, phase, part, sel):
    keep = np.flatnonzero(part[T0:] > 0) + T0
    Y = np.stack([np.sin(phase[keep]), np.cos(phase[keep])], 1)
    _, pred, Yte = ridge_r2(X[keep], Y, 0, LT.TRAIN_FRAC, 1e-4)
    z = np.exp(1j * (np.arctan2(pred[:, 0], pred[:, 1]) - np.arctan2(Yte[:, 0], Yte[:, 1])))
    p = part[keep][LT._test_index(len(keep), 0)]
    return float(abs(z[p == sel].mean()))


def build(path, mista, seed):
    cfg = _load_config(os.path.join(REPO, path), SIDE + [f"init.seed={seed}"])
    if not mista:
        return Simulation(cfg)
    import popolazioni as PP
    PP.SPEC = ("moduli", 0.5)
    return PP.Mista(cfg)


def main():
    done = set()
    if os.path.exists(OUT):
        done = {(r["rete"], r["seme"]) for r in map(json.loads, open(OUT))}
    ver, hw = versione(), hardware()
    for name, (path, mista) in NETS.items():
        seeds = [s for s in SEEDS if (name, s) not in done]
        if not seeds:
            continue
        t_start = time.time()
        sims = [build(path, mista, s) for s in seeds]
        shape = sims[0].topo.shape; N = int(np.prod(shape))
        mask = LT.channel_masks(shape, (0.1,), 0, signed=(False,))[0].reshape(-1)
        quiet = np.flatnonzero(mask == 0)
        pick = np.random.default_rng(1).permutation(quiet)[:N_READ]
        g = sims[0].config.neuron.gain
        # ampiezza per neurone ∝ guadagno (due popolazioni), come Mista.ext
        M = np.stack([(mask * (s.gain_map.reshape(-1) / np.float32(g) if s.gain_map is not None else 1.0))[None, :]
                      for s in sims]).astype(np.float32)
        tasks = [LT.rhythm(T, P, np.random.default_rng(s + 1003)) for s in seeds]
        U = np.stack([u for u, _, _ in tasks], axis=1)                       # T × B × 1
        bs = BatchSimulation.from_simulations(sims)
        out = bs.run(T, U, M, [EV * g], pick=pick, chunk=64)
        free = bs.run(FREE, pick=pick, chunk=64)                           # nessun ingresso
        for b, s in enumerate(seeds):
            _, phase, part = tasks[b]
            X = out["states"][b]
            beat = U[:, b, 0] > 0
            since = np.zeros(T); last = -10**6
            for t in range(T):
                last = t if beat[t] else last
                since[t] = t - last
            dX = np.abs(np.diff(X, axis=0, prepend=X[:1])).mean(1)
            sil = lambda a, b_: float(dX[(part == 2) & (since >= a) & (since < b_)].mean())
            Xf = free["states"][b]
            r = dict(rete=name, seme=s, lato=32, versione=ver, hardware=hw, backend=f"{BACKEND} (BatchSimulation, chunk 64)",
                     v1=LT.score_rhythm(X, phase, part, T0), v2=LT.score_rhythm_v2(X, phase, part, T0),
                     rumore={str(sd): (lock(X + np.random.default_rng(7).normal(0, sd, X.shape).astype(np.float32), phase, part, 2)
                                       if sd else lock(X, phase, part, 2)) for sd in (0, 1e-4, 1e-3, 3e-3, 1e-2)},
                     finti_senza_rumore={str(f): lock(X, phase / f, part, 2) for f in (0.73, 1.37, 2.28)},
                     delta_silenzio={"60-100": sil(60, 100), "100-150": sil(100, 150), "150-240": sil(150, 240)},
                     delta_battiti=float(dX[part == 1].mean()),
                     libera=dict(attivita=float(free["mean"][b, -1]),
                                 delta_ultimi_1000=float(np.abs(np.diff(Xf[-1000:], axis=0)).mean()),
                                 delta_primi_100=float(np.abs(np.diff(Xf[:100], axis=0)).mean())),
                     secondi=round((time.time() - t_start) / len(seeds), 1))
            with open(OUT, "a") as fh:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{name:32s} seme {s}: v1 {r['v1']['rhythm_R_off']:.2f}  v2 {r['v2']['rhythm_R_off_v2']:.2f} "
                  f"(rumore {r['v2']['rhythm_R_off_noisy']:.2f}, finto {r['v2']['rhythm_R_off_fake']:.2f})  "
                  f"libera Δ {r['libera']['delta_ultimi_1000']:.1e}", flush=True)


if __name__ == "__main__":
    main()
