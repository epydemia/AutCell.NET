"""Esperimento 21, conferma: le migliori reti del GA sulla batteria completa della prova 20
(4 semi, run lunghi: memoria 50.000 cicli, ritmo a P 20, 60 e 200, contesto).

Uso: python conferma.py CARTELLA_OUT [processi]   (riprende da sola)

Il GA ha usato 2 semi e run accorciati; qui le reti nuove sono misurate esattamente come le
cinque della prova 20 (stessa funzione ``lunghi.evaluate``), così i numeri sono
confrontabili con ``../2026-12-05-compiti-lunghi/lunghi/lunghi.jsonl``.
"""
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1")
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-05-compiti-lunghi"))
import lunghi
from lunghi import versione, hardware, TASKS, SEEDS, length

NUOVE = {
    "GA8 migliore": dict(gain=8.167209339163858, inh=0.5946371827003588, alpha=1.0, ratio=0.07400828044922853),
    "prestazioni α 0,91": dict(gain=3.8820829500620544, inh=0.6190713964137047, alpha=0.9140346096534968, ratio=1.0),
}
lunghi.NETS.update(NUOVE)

if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(OUT, "tracce"), exist_ok=True)
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    meta = dict(versione=versione(), hardware=hardware(nproc), backend="numba", fitness_fn="eegscore4.py (solo misura)")
    path = os.path.join(OUT, "lunghi.jsonl")
    done = {json.loads(l)["key"] for l in open(path)} if os.path.exists(path) else set()
    jobs = [j for j in lunghi.jobs_all(OUT) if j["nome"] in NUOVE and j["key"] not in done]
    jobs.sort(key=lambda j: -length(j["task"]))
    print("META", json.dumps(meta, ensure_ascii=False), f"| da fare {len(jobs)}, già fatti {len(done)}", flush=True)
    t_start = time.time()
    with Pool(nproc) as pool, open(path, "a") as f:
        for i, r in enumerate(pool.imap_unordered(lunghi.evaluate, jobs), 1):
            r.update(meta); f.write(json.dumps(r, default=str, ensure_ascii=False) + "\n"); f.flush()
            print(f"[{i}/{len(jobs)} {(time.time() - t_start) / 60:.0f} min] {r['nome']} {r['task']} s{r['seed']} EEG={r['eeg']:.2f}", flush=True)
    print("FINE", flush=True)
