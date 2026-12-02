"""Checkpoint e risultati su disco (.npz + .json)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from .config import Config
from .simulation import Simulation
from .state import State

CHECKPOINT = "checkpoint.npz"
RESULTS = "results.npz"
CONFIG = "config.json"
FORMAT_VERSION = 1


def _atomic_savez(path: Path, arrays: dict[str, np.ndarray]) -> None:
    tmp = path.with_name(path.name + ".tmp.npz")
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def save_checkpoint(sim: Simulation, path: str | Path) -> None:
    """Salva stato completo, misure e configurazione: basta per riprendere il run."""
    path = Path(path)
    arrays = {f"state/{k}": v for k, v in sim.state.arrays().items()}
    arrays.update({f"rec/{k}": v for k, v in sim.recorder.to_arrays().items()})
    arrays["t"] = np.array(sim.state.t)
    arrays["config_json"] = np.array(json.dumps(sim.config.to_dict()))
    arrays["format_version"] = np.array(FORMAT_VERSION)
    _atomic_savez(path, arrays)


def load_checkpoint(path: str | Path) -> Simulation:
    with np.load(path, allow_pickle=False) as z:
        if int(z["format_version"]) != FORMAT_VERSION:
            raise ValueError(f"formato checkpoint {int(z['format_version'])} non supportato")
        config = Config.from_dict(json.loads(str(z["config_json"])))
        state = State(t=int(z["t"]), **{k[6:]: z[k] for k in z.files if k.startswith("state/")})
        rec = {k[4:]: z[k] for k in z.files if k.startswith("rec/")}
    sim = Simulation(config, state)
    sim.recorder.load_arrays(rec)
    return sim


def save_results(sim: Simulation, out_dir: str | Path) -> Path:
    """Scrive ``results.npz`` (misure) e ``config.json`` in ``out_dir``."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    arrays = sim.recorder.to_arrays()
    arrays["steps"] = np.array(sim.state.t)
    _atomic_savez(out_dir / RESULTS, arrays)
    (out_dir / CONFIG).write_text(json.dumps(sim.config.to_dict(), indent=2, ensure_ascii=False))
    return out_dir / RESULTS


def load_results(path: str | Path) -> dict[str, np.ndarray]:
    path = Path(path)
    if path.is_dir():
        path = path / RESULTS
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}
