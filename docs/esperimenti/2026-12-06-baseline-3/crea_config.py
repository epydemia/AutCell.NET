"""Baseline 3: scrive le configurazioni di riferimento in configs/ e controlla che, caricate,
diano gli stessi parametri delle configurazioni usate negli esperimenti (alfa.config).
Uso: python crea_config.py"""
import os, sys, dataclasses
import baseline3 as B
from autcell.config import Config
load_config = Config.load

REPO = B.REPO
RICETTE = {
    "baseline3-alfa-eterogeneo": ("α 0,1–1", dict(B.lunghi.NETS.get("α 0,1–1", dict(gain=8.0, inh=0.65, alpha=1.0, ratio=0.1))),
        "Rete α 0,1–1 (esperimenti 15, 20, 21): la migliore in media sulla batteria completa, l'unica che tiene il ritmo nel silenzio."),
    "baseline3-prestazioni-a091": ("prestazioni α 0,91", dict(B.PRE, alpha=0.9140346096534968),
        "Ricetta delle prestazioni con α 0,91 (esperimento 21): quasi tutta la memoria breve (MC 28) e memoria di lavoro 0,86 a 400–700 cicli."),
}
TEMPLATE = open(os.path.join(REPO, "configs/ga7-migliore.toml")).read().split("[grid]", 1)[1]


def write(name, nome, g, desc):
    import lunghi
    ind = lunghi.to_ind(g, lunghi.mappa.base()); B.ga5.SIDE = 16
    cfg = B.alfa.config(ind, 0)
    n = cfg.neuron
    body = "[grid]" + TEMPLATE
    rep = {"gain = 3.88": f"gain = {n.gain}", "membrane_alpha = 1.0": f"membrane_alpha = {n.membrane_alpha}",
           "membrane_alpha_min = 0.0": f"membrane_alpha_min = {n.membrane_alpha_min}",
           "excitatory_inhibitory = [0.38, 0.62]": f"excitatory_inhibitory = {list(cfg.init.excitatory_inhibitory)}"}
    for a, b in rep.items():
        assert a in body, a; body = body.replace(a, b)
    body = body.replace('threshold_step = 0.1\n', f'threshold_step = 0.1\nthreshold_rate = {n.threshold_rate}\nthreshold_leak = {n.threshold_leak}\n')
    head = (f"# Baseline 3 (6 dicembre 2026, docs/esperimenti/2026-12-06-baseline-3): \"{nome}\".\n# {desc}\n"
            "# Stessi parametri dei run degli esperimenti (default.toml + gli override di ga5/ga7/alfa), griglia 16³.\n"
            "# Negli esperimenti l'ingresso del compito è sul 20% dei neuroni (vedi docs/model.md §7.2); nessun talamo.\n\n")
    p = os.path.join(REPO, "configs", name + ".toml"); open(p, "w").write(head + body)
    got = load_config(p)
    for sec in ("grid", "neuron", "plasticity", "apoptosis"):
        a, b = dataclasses.asdict(getattr(got, sec)), dataclasses.asdict(getattr(cfg, sec))
        diff = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
        print(name, sec, "identico" if not diff else f"DIFFERENZE {diff}")
    a, b = dataclasses.asdict(got.init), dataclasses.asdict(cfg.init)
    print(name, "init", {k: (a[k], b[k]) for k in a if a[k] != b[k]} or "identico")


for k, (nome, g, d) in RICETTE.items(): write(k, nome, g, d)
