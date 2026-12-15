"""Esperimento 62: controlli del decodificatore (cubo 0).

1. Etichette mescolate fra le prove (non più funzione della sequenza): l'accuratezza deve tornare ~0,5.
2. Quanto sono separate le 8 sequenze negli stati: distanza fra i centri delle sequenze rispetto
   alla dispersione delle prove attorno al proprio centro.
3. Accuratezza del decodificatore in funzione del numero di prove di allenamento (50…1.000).
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from decodifica import feature, valuta, ridge, LAMBDA
from difficolta import COMPITI, SEQ

ST = sys.argv[1]; cubo = 0
F = feature(ST, cubo).astype(np.float64)[:, :4096]
qs = np.array([str(q) for q in np.load(os.path.join(ST, f"seq_s{cubo}.npy"))])
rng = np.random.default_rng(0); out = {}
y = np.array([1.0 if COMPITI["parità"](q) == "X" else -1.0 for q in qs])
out["mescolate"] = valuta(F, rng.permutation(y))[0]
Z = (F - F.mean(0)) / (F.std(0) + 1e-6)
cen = {q: Z[qs == q].mean(0) for q in SEQ}
disp = np.mean([np.sqrt(((Z[qs == q] - cen[q]) ** 2).sum(1)).mean() for q in SEQ])
dist = [np.linalg.norm(cen[a] - cen[b]) for i, a in enumerate(SEQ) for b in SEQ[i + 1:]]
out["dispersione_media"] = float(disp); out["distanza_centri_min"] = float(min(dist)); out["distanza_centri_media"] = float(np.mean(dist))
acc = lambda p, t: float(np.mean(np.sign(p) == t))
out["per_n_prove"] = {}
for cp in ("terzo", "XOR 1-2", "parità"):
    yy = np.array([1.0 if COMPITI[cp](q) == "X" else -1.0 for q in qs])
    out["per_n_prove"][cp] = {n: max(acc(ridge(F[:n], yy[:n], F[1000:], l), yy[1000:]) for l in LAMBDA) for n in (8, 16, 32, 64, 128, 256, 1000)}
json.dump(out, open(os.path.join(HERE, "difficolta/controllo_decodifica.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
