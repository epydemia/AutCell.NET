import json

from autcell import io
from autcell.cli import main

CONFIG = """
[grid]
shape = [4, 4, 4]
[run]
steps = 15
histogram_every = 5
"""


def test_run_resume_summary(tmp_path, capsys):
    cfg = tmp_path / "c.toml"
    cfg.write_text(CONFIG)
    out = tmp_path / "run"
    assert main(["run", str(cfg), "-o", str(out), "--set", "init.seed=4"]) == 0
    r = io.load_results(out)
    assert len(r["global_activity"]) == 15
    assert json.loads((out / "config.json").read_text())["init"]["seed"] == 4
    assert main(["run", str(cfg), "-o", str(out)]) == 2  # run esistente
    assert main(["resume", str(out), "--steps", "25"]) == 0
    assert len(io.load_results(out)["global_activity"]) == 25
    capsys.readouterr()
    assert main(["summary", str(out)]) == 0
    assert json.loads(capsys.readouterr().out)["cicli"] == 25


def test_info_and_bad_override(tmp_path, capsys):
    cfg = tmp_path / "c.toml"
    cfg.write_text(CONFIG)
    assert main(["info", str(cfg), "--set", "grid.levels=2"]) == 0
    assert "K = 124" in capsys.readouterr().out
    assert main(["info", str(cfg), "--set", "grid.levels=0"]) == 2
