"""Visualizzatore 3D in tempo reale: la simulazione gira qui, la pagina la mostra nel browser.

Uso: ``autcell view configs/ga7-migliore.toml [--port 8765]``, poi aprire
``http://<indirizzo del computer>:8765`` (anche da un altro dispositivo nella rete locale).

Solo libreria standard: un ``ThreadingHTTPServer`` che serve la pagina, le informazioni
statiche della rete (``/api/info``), i fotogrammi in streaming con Server-Sent Events
(``/api/stream``), i dettagli di un neurone (``/api/neuron?i=``) e i comandi
(``POST /api/control``). La simulazione gira in un thread a parte.

Ogni fotogramma contiene il campo scelto (attività, soglia o membrana) quantizzato a 8 bit
e codificato in base64, più l'attività media dei neuroni senza ingresso del compito
(l'"elettrodo") per ogni ciclo eseguito dal fotogramma precedente.

Ingresso esterno opzionale, come negli esperimenti 17–18: il compito (u bianco uniforme
in [−1, 1] sul 20% dei neuroni, segno ±1, ampiezza c · guadagno) e il talamo (rumore di
Ornstein-Uhlenbeck di memoria τ cicli sul 50% dei neuroni, ampiezza k · guadagno).
"""

from __future__ import annotations

import base64
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from ..analysis.memory import input_weights
from ..config import Config
from ..simulation import Simulation

STATIC = Path(__file__).with_name("index.html")
FIELDS = ("activity", "theta", "v")
MAX_FPS = 25.0


def neuron_sign(sim: Simulation) -> np.ndarray:
    """Segno (+1 eccitatorio, −1 inibitorio, 0 senza sinapsi in uscita) di ogni neurone.

    ``w[a, i]`` è il peso dal neurone ``i + d_a``: il segno del neurone ``j`` si legge
    spostando indietro ``sign(w[a])`` di ``d_a`` e sommando su tutte le sinapsi.
    """
    topo, w = sim.topo, sim.state.w
    acc = np.zeros(topo.shape, np.float32)
    for a, d in enumerate(topo.offsets[: topo.n_local]):     # basta il vicinato locale
        acc += topo.shift(np.sign(w[a]), tuple(-int(x) for x in d))
    return np.sign(acc).astype(np.int8)


class Engine:
    """La simulazione con il suo ingresso, in un thread; produce fotogrammi."""

    def __init__(self, config: Config, task_amp: float = 0.3, thal_k: float = 0.05, thal_tau: float = 20.0,
                 task_frac: float = 0.2, thal_frac: float = 0.5, input_seed: int = 0):
        self.config = config
        self.sim = Simulation(config)
        shape = self.sim.topo.shape
        n = int(np.prod(shape))
        self.win = input_weights(shape, task_frac, input_seed)
        self.quiet = (self.win.reshape(-1) == 0)
        m = np.zeros(n, np.float32)
        m[np.random.default_rng(input_seed + 5000).permutation(n)[:int(thal_frac * n)]] = 1
        self.thal_mask = m.reshape(shape)
        self.sign = neuron_sign(self.sim)
        self.rng = np.random.default_rng(input_seed + 1000)
        self.s = 0.0
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.ctrl = dict(paused=False, speed=1, field="activity", task=True, thal=True,
                         task_amp=task_amp, thal_k=thal_k, thal_tau=thal_tau)
        self.frame: dict | None = None
        self.seq = 0
        self._pending: list[float] = []
        self._stop = threading.Event()
        self._rate = 0.0
        self.thread = threading.Thread(target=self._loop, daemon=True)

    # --- informazioni statiche ---------------------------------------------------------------
    def info(self) -> dict:
        c = self.config
        return dict(shape=list(self.sim.topo.shape), sign=self.sign.reshape(-1).tolist(),
                    task=(self.win.reshape(-1) != 0).astype(int).tolist(),
                    thal=self.thal_mask.reshape(-1).astype(int).tolist(),
                    params=dict(gain=c.neuron.gain, inh=self._inh(),
                                alpha=c.neuron.membrane_alpha, alpha_min=c.neuron.membrane_alpha_min,
                                slope=c.neuron.slope, refractory=c.neuron.refractory,
                                backend=c.run.backend, levels=c.grid.levels),
                    ctrl=self.ctrl)

    def _inh(self) -> float:
        ei = self.config.init.excitatory_inhibitory
        return float(ei[1] / (ei[0] + ei[1])) if ei else float(self.config.init.inhibitory_fraction)

    def neuron(self, i: int) -> dict:
        shape = self.sim.topo.shape
        idx = np.unravel_index(i, shape)
        with self.lock:
            st = self.sim.state
            w = st.w[(slice(None),) + idx]
            d = dict(i=i, xyz=[int(x) for x in idx], sign=int(self.sign[idx]), alive=bool(st.alive[idx]),
                     activity=float(st.last_activity[idx]), theta=float(st.theta[idx]), v=float(st.v[idx]),
                     w_exc=float(w[w > 0].sum()), w_inh=float(w[w < 0].sum()), n_syn=int((w != 0).sum()),
                     task=float(self.win[idx]), thal=bool(self.thal_mask[idx]))
        return d

    # --- controllo ---------------------------------------------------------------------------
    def control(self, upd: dict) -> dict:
        with self.lock:
            for k, v in upd.items():
                if k not in self.ctrl:
                    continue
                if k == "field" and v not in FIELDS:
                    continue
                if k == "speed":
                    v = int(min(max(int(v), 1), 1000))
                self.ctrl[k] = type(self.ctrl[k])(v)
        return self.ctrl

    # --- ciclo della simulazione -------------------------------------------------------------
    def _ext(self) -> np.ndarray | None:
        c, g = self.ctrl, self.config.neuron.gain
        a = np.exp(-1.0 / max(c["thal_tau"], 1e-3))
        self.s = a * self.s + np.sqrt(1 - a * a) * self.rng.standard_normal()
        u = self.rng.uniform(-1, 1)
        if not (c["task"] or c["thal"]):
            return None
        ext = np.zeros(self.sim.topo.shape, np.float32)
        if c["task"]:
            ext += np.float32(c["task_amp"] * g * u) * self.win
        if c["thal"]:
            ext += np.float32(c["thal_k"] * g * self.s) * self.thal_mask
        return ext

    def _field(self) -> tuple[np.ndarray, float, float]:
        st, f = self.sim.state, self.ctrl["field"]
        x = st.last_activity if f == "activity" else (st.theta if f == "theta" else st.v)
        x = np.asarray(x, np.float32).reshape(-1)
        if f == "activity":
            lo, hi = 0.0, 1.0
        else:
            lo, hi = float(x.min()), float(x.max())
        q = np.clip((x - lo) / max(hi - lo, 1e-12) * 255, 0, 255).astype(np.uint8)
        return q, lo, hi

    def step_once(self) -> None:
        self.sim.ext = self._ext()
        self.sim.step()
        a = self.sim.state.last_activity.reshape(-1)
        self._pending.append(float(a[self.quiet].mean()))

    def make_frame(self) -> dict:
        q, lo, hi = self._field()
        a = self.sim.state.last_activity
        fr = dict(seq=self.seq, t=int(self.sim.state.t), field=self.ctrl["field"], lo=lo, hi=hi,
                  data=base64.b64encode(q.tobytes()).decode(), trace=self._pending,
                  mean=float(a.mean()), alive=float(self.sim.state.alive.mean()), rate=self._rate,
                  ctrl=dict(self.ctrl))
        self._pending = []
        return fr

    def _loop(self) -> None:
        last_t, last_n = time.monotonic(), 0
        while not self._stop.is_set():
            t0 = time.monotonic()
            with self.lock:
                paused, speed = self.ctrl["paused"], self.ctrl["speed"]
                if not paused:
                    for _ in range(speed):
                        self.step_once()
                    last_n += speed
                fr = self.make_frame()
            now = time.monotonic()
            if now - last_t >= 1.0:
                self._rate, last_t, last_n = last_n / (now - last_t), now, 0
            with self.cond:
                self.seq += 1
                fr["seq"] = self.seq
                self.frame = fr
                self.cond.notify_all()
            dt = time.monotonic() - t0
            time.sleep(max(0.0, 1.0 / MAX_FPS - dt) if not paused else 0.1)

    def start(self) -> "Engine":
        self.thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()


def make_handler(engine: Engine):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):  # silenzioso
            pass

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code: int = 200) -> None:
            self._send(code, json.dumps(obj).encode(), "application/json")

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/index.html"):
                return self._send(200, STATIC.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/info":
                return self._json(engine.info())
            if u.path == "/api/neuron":
                try:
                    i = int(parse_qs(u.query)["i"][0])
                    return self._json(engine.neuron(i))
                except (KeyError, ValueError, IndexError):
                    return self._json({"errore": "parametro i non valido"}, 400)
            if u.path == "/api/stream":
                return self._stream()
            self._send(404, b"non trovato", "text/plain; charset=utf-8")

        def do_POST(self):
            if urlparse(self.path).path != "/api/control":
                return self._send(404, b"non trovato", "text/plain; charset=utf-8")
            n = int(self.headers.get("Content-Length", 0))
            try:
                upd = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return self._json({"errore": "JSON non valido"}, 400)
            self._json(engine.control(upd))

        def _stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            seen = 0
            try:
                while not engine._stop.is_set():
                    with engine.cond:
                        engine.cond.wait_for(lambda: engine.seq > seen or engine._stop.is_set(), timeout=5)
                        fr = engine.frame
                    if fr is None or fr["seq"] == seen:
                        self.wfile.write(b": ping\n\n"); self.wfile.flush()
                        continue
                    seen = fr["seq"]
                    self.wfile.write(b"data: " + json.dumps(fr).encode() + b"\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            self.close_connection = True

    return Handler


def serve(config: Config, host: str = "0.0.0.0", port: int = 8765, **kw) -> None:
    engine = Engine(config, **kw).start()
    srv = ThreadingHTTPServer((host, port), make_handler(engine))
    srv.daemon_threads = True
    print(f"visualizzatore su http://{host}:{port}  (Ctrl-C per fermare)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop()
        srv.server_close()
