"""Visualizzatore 3D: segno dei neuroni, fotogrammi, comandi e server HTTP."""
import base64
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import numpy as np

from autcell.config import Config
from autcell.viewer.server import Engine, make_handler, neuron_sign


def small_config(**kw):
    cfg = Config.from_dict({"grid": {"shape": [6, 6, 6]}, "run": {"electrodes": []}, **kw})
    return cfg


def test_neuron_sign_matches_init():
    cfg = small_config(init={"seed": 3, "inhibitory_fraction": 0.4})
    eng = Engine(cfg)
    sign = neuron_sign(eng.sim)
    # ricostruzione indipendente: stesso generatore di init_state
    from autcell.state import init_state
    st = init_state(cfg, eng.sim.topo)
    rng = np.random.default_rng(3)
    shape = eng.sim.topo.shape
    rng.random((eng.sim.topo.levels + 1, *shape), dtype=np.float32)
    rng.uniform(-1.0, 1.0, size=(eng.sim.topo.K, *shape))
    expected = np.where(rng.random(shape) < cfg.init.inhibitory_fraction, -1, 1)
    assert np.array_equal(sign, expected)
    assert np.array_equal(st.w, eng.sim.state.w)


def test_frames_and_control():
    eng = Engine(small_config())
    for _ in range(5):
        eng.step_once()
    fr = eng.make_frame()
    q = np.frombuffer(base64.b64decode(fr["data"]), np.uint8)
    assert q.size == 216 and fr["t"] == 5 and len(fr["trace"]) == 5
    assert eng.make_frame()["trace"] == []
    c = eng.control({"speed": 5000, "field": "nonesiste", "paused": True, "ignoto": 1})
    assert c["speed"] == 1000 and c["field"] == "activity" and c["paused"] is True and "ignoto" not in c
    eng.control({"field": "theta"})
    fr = eng.make_frame()
    assert fr["field"] == "theta" and fr["hi"] >= fr["lo"]
    d = eng.neuron(7)
    assert d["xyz"] == [0, 1, 1] and d["sign"] in (-1, 0, 1) and d["n_syn"] <= 26


def test_external_input_off_and_on():
    eng = Engine(small_config())
    eng.control({"task": False, "thal": False})
    assert eng._ext() is None
    eng.control({"task": True, "thal": False})
    ext = eng._ext()
    assert ext.shape == (6, 6, 6) and np.all(ext[eng.win == 0] == 0)


def test_http_server():
    eng = Engine(small_config()).start()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(eng))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        page = urllib.request.urlopen(base + "/", timeout=5).read().decode()
        assert "AutCell" in page
        info = json.load(urllib.request.urlopen(base + "/api/info", timeout=5))
        assert info["shape"] == [6, 6, 6] and len(info["sign"]) == 216 and len(info["task"]) == 216
        req = urllib.request.Request(base + "/api/control", data=json.dumps({"speed": 3}).encode(), method="POST")
        assert json.load(urllib.request.urlopen(req, timeout=5))["speed"] == 3
        with urllib.request.urlopen(base + "/api/stream", timeout=5) as r:
            line = b""
            while not line.startswith(b"data: "):
                line = r.readline()
        fr = json.loads(line[6:])
        assert fr["t"] >= 0 and len(base64.b64decode(fr["data"])) == 216
        n = json.load(urllib.request.urlopen(base + "/api/neuron?i=0", timeout=5))
        assert n["xyz"] == [0, 0, 0]
    finally:
        eng.stop()
        srv.shutdown()
        srv.server_close()
