"""Interfaccia a riga di comando: ``autcell run|resume|info|summary|lyapunov|view``."""

from __future__ import annotations

import argparse
import json
import signal
import sys
import time
import tomllib
from pathlib import Path

from . import io
from .analysis import lyapunov_twin, summarize
from .config import Config, ConfigError
from .simulation import Simulation
from .topology import Topology


def _apply_overrides(data: dict, overrides: list[str]) -> dict:
    """Applica ``sezione.parametro=valore`` (valore in sintassi TOML)."""
    for item in overrides:
        key, sep, raw = item.partition("=")
        if not sep:
            raise ConfigError(f"override non valido '{item}': usare chiave=valore")
        try:
            value = tomllib.loads(f"v = {raw}")["v"]
        except tomllib.TOMLDecodeError:
            value = raw  # stringa senza virgolette
        node = data
        *parents, leaf = key.strip().split(".")
        for p in parents:
            node = node.setdefault(p, {})
        node[leaf] = value
    return data


def _load_config(path: str, overrides: list[str]) -> Config:
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return Config.from_dict(_apply_overrides(data, overrides))


def _progress(sim: Simulation, rate: float) -> None:
    target = sim.config.run.steps
    ga = sim.recorder.data["global_activity"][-1]
    print(f"\r  ciclo {sim.state.t}/{target}  attività globale {ga:10.2f}  {rate:7.1f} cicli/s", end="", file=sys.stderr)


def _run(sim: Simulation, out: Path, steps: int | None) -> None:
    ck = out / io.CHECKPOINT

    def checkpoint(s: Simulation) -> None:
        io.save_checkpoint(s, ck)

    stop = {"flag": False}

    def on_sigint(signum, frame):
        stop["flag"] = True

    previous = signal.signal(signal.SIGINT, on_sigint)
    t0 = time.monotonic()
    try:
        done = sim.run(steps, checkpoint=checkpoint, progress=_progress, should_stop=lambda: stop["flag"])
    finally:
        signal.signal(signal.SIGINT, previous)
    print(file=sys.stderr)
    io.save_results(sim, out)
    if not done:
        print(f"interrotto al ciclo {sim.state.t}: riprendere con 'autcell resume {out}'")
        return
    dt = time.monotonic() - t0
    print(f"completato: {sim.state.t} cicli in {dt:.1f} s → {out}")
    print(json.dumps(summarize(io.load_results(out)), indent=2, ensure_ascii=False))


def cmd_run(args) -> int:
    config = _load_config(args.config, args.set)
    if args.steps is not None:
        config.run.steps = args.steps
    out = Path(args.out or f"runs/{Path(args.config).stem}-{time.strftime('%Y%m%d-%H%M%S')}")
    out.mkdir(parents=True, exist_ok=True)
    if (out / io.CHECKPOINT).exists() and not args.force:
        print(f"{out} contiene già un checkpoint: usare 'autcell resume {out}' o --force", file=sys.stderr)
        return 2
    _print_info(config)
    _run(Simulation(config), out, None)
    return 0


def cmd_resume(args) -> int:
    out = Path(args.run_dir)
    sim = io.load_checkpoint(out / io.CHECKPOINT)
    if args.steps is not None:
        sim.config.run.steps = args.steps
    print(f"ripresa dal ciclo {sim.state.t}")
    _run(sim, out, None)
    return 0


def _print_info(config: Config) -> None:
    g = config.grid
    topo = Topology.build(g.shape, g.levels, g.boundary == "periodic", g.delays)
    n, K = topo.n_neurons, topo.K
    syn = n * K
    w_bytes = syn * 4
    # pesi + attività presinaptiche ritardate + ingresso effettivo + Δw (versione NumPy)
    peak = w_bytes * 4 + n * 4 * (g.levels + 8)
    print(f"griglia {g.shape[0]}×{g.shape[1]}×{g.shape[2]} ({g.boundary}), livelli {g.levels}")
    print(f"neuroni {n:,}   sinapsi {syn:,} (K = {K})")
    print(f"pesi float32 {w_bytes / 2**20:,.1f} MiB   memoria di picco stimata {peak / 2**20:,.1f} MiB")


def cmd_info(args) -> int:
    _print_info(_load_config(args.config, args.set))
    return 0


def cmd_summary(args) -> int:
    print(json.dumps(summarize(io.load_results(args.run_dir)), indent=2, ensure_ascii=False))
    return 0


def cmd_lyapunov(args) -> int:
    config = _load_config(args.config, args.set)
    lam = lyapunov_twin(config, args.steps, transient=args.transient)
    print(f"esponente di Lyapunov massimo stimato: {lam:+.4f} per ciclo")
    return 0


def cmd_view(args) -> int:
    from .viewer.server import serve
    config = _load_config(args.config, args.set)
    serve(config, host=args.host, port=args.port, task_amp=args.task_amp, thal_k=args.thal_k, thal_tau=args.thal_tau)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="autcell", description="Automa cellulare 3D di neuroni (AutCell)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_config(sp):
        sp.add_argument("config", help="file di configurazione TOML")
        sp.add_argument("--set", action="append", default=[], metavar="CHIAVE=VALORE",
                        help="sovrascrive un parametro, es. --set grid.shape=[16,16,16]")

    sp = sub.add_parser("run", help="esegue una simulazione")
    add_config(sp)
    sp.add_argument("-o", "--out", help="cartella di output (default runs/<nome>-<data>)")
    sp.add_argument("--steps", type=int, help="numero di cicli (sovrascrive run.steps)")
    sp.add_argument("--force", action="store_true", help="sovrascrive un run esistente")
    sp.set_defaults(func=cmd_run)

    sp = sub.add_parser("resume", help="riprende un run dal checkpoint")
    sp.add_argument("run_dir")
    sp.add_argument("--steps", type=int, help="nuovo numero totale di cicli")
    sp.set_defaults(func=cmd_resume)

    sp = sub.add_parser("info", help="dimensioni e memoria stimata")
    add_config(sp)
    sp.set_defaults(func=cmd_info)

    sp = sub.add_parser("summary", help="riassunto di un run")
    sp.add_argument("run_dir")
    sp.set_defaults(func=cmd_summary)

    sp = sub.add_parser("lyapunov", help="stima l'esponente di Lyapunov massimo")
    add_config(sp)
    sp.add_argument("--steps", type=int, default=500)
    sp.add_argument("--transient", type=int, default=200)
    sp.set_defaults(func=cmd_lyapunov)

    sp = sub.add_parser("view", help="visualizzatore 3D in tempo reale nel browser")
    add_config(sp)
    sp.add_argument("--host", default="0.0.0.0", help="indirizzo di ascolto (default tutte le interfacce)")
    sp.add_argument("--port", type=int, default=8765)
    sp.add_argument("--task-amp", type=float, default=0.3, help="ampiezza dell'ingresso del compito / guadagno")
    sp.add_argument("--thal-k", type=float, default=0.05, help="ampiezza del talamo / guadagno")
    sp.add_argument("--thal-tau", type=float, default=20.0, help="memoria del talamo in cicli")
    sp.set_defaults(func=cmd_view)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ConfigError as e:
        print(f"errore di configurazione: {e}", file=sys.stderr)
        return 2
