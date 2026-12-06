"""Esperimento 22: grafici e tabelle. Uso: python grafici.py > risultati.txt"""
import os, json, glob, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "soglia/soglia.jsonl"))]
NETS = ["prestazioni", "GA8 migliore"]
CONDS = ["orig", "λ1/2000", "λ1/500", "λ1/100", "λ1/20", "η0.5", "η2"]


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


D = collections.defaultdict(lambda: collections.defaultdict(list))
for r in R:
    d = D[(r["nome"], r["cond"])]
    if r["task"] == "base":
        d["S"].append(perf(r)); d["MC"].append(r["mc"]); d["λLyap"].append(r["lyap_carico"])
        d["att"].append(r["act"]); d["EEG"].append(r["eeg"])
    elif r["task"] == "memoria":
        for k, src in (("att", "attivita"), ("θ", "soglia")):
            d[f"wm{k}200"].append(r[src]["wm_acc_bins"]["200-400"]); d[f"wm{k}400"].append(r[src]["wm_acc_bins"]["400-700"])
        d["caso"].append(r["controllo"]["wm_acc"]); d["congel"].append(r["frozen"])
        d["θmedia"].append(r["theta_media"]); d["θcv"].append(r["theta_cv"])
    else:
        for w in ("25", "100", "400", "800"): d["acc" + w].append(r["acc_r2"][w])

KEYS = ["S", "MC", "λLyap", "att", "EEG", "wmatt200", "wmatt400", "wmθ200", "wmθ400", "caso", "congel", "θmedia", "θcv",
        "acc25", "acc100", "acc400", "acc800"]
print("Esperimento 22, 4 semi per condizione. wm = memoria di lavoro (caso 0,25), da attività o da sola log θ;")
print("caso = lettore sull'attività con gli stati spostati; acc = accumulo r² su W cicli.")
print("rete / condizione".ljust(26), " ".join(k.rjust(8) for k in KEYS))
for n in NETS:
    for c in CONDS:
        d = D[(n, c)]
        print(f"{n} {c}".ljust(26), " ".join(f"{np.mean(d[k]):8.3f}" for k in KEYS))
print("\nmemoria di lavoro 400–700 dall'attività, per seme:")
for n in NETS:
    for c in CONDS:
        print(f"  {n} {c}:", [round(v, 2) for v in D[(n, c)]["wmatt400"]], " MC", [round(v, 1) for v in D[(n, c)]["MC"]])

# ---------------------------------------------------------------- sintesi
x = np.arange(len(CONDS)); col = {"prestazioni": "#2a6fdb", "GA8 migliore": "#d9730d"}
fig, ax = plt.subplots(1, 4, figsize=(18, 4.4))
for n in NETS:
    m = lambda k: [np.mean(D[(n, c)][k]) for c in CONDS]
    s = lambda k: [np.std(D[(n, c)][k]) for c in CONDS]
    ax[0].errorbar(x, m("wmatt400"), s("wmatt400"), color=col[n], marker="o", lw=2, capsize=3, label=f"{n}: dall'attività")
    ax[0].plot(x, m("wmθ400"), color=col[n], marker="s", lw=1.2, ls="--", label=f"{n}: dalla sola θ")
    ax[1].errorbar(x, m("MC"), s("MC"), color=col[n], marker="o", lw=2, capsize=3, label=n)
    ax[2].errorbar(x, m("λLyap"), s("λLyap"), color=col[n], marker="o", lw=2, capsize=3, label=n)
    ax[3].errorbar(x, m("acc400"), s("acc400"), color=col[n], marker="o", lw=2, capsize=3, label=n)
ax[0].axhline(0.25, color="0.5", lw=1, ls=":"); ax[0].text(0, 0.26, "caso", color="0.4", fontsize=8)
ax[0].set(title="memoria di lavoro a 400–700 cicli", ylim=(0, 1.02)); ax[0].legend(fontsize=7, loc="lower left")
ax[1].set(title="memoria breve MC"); ax[2].set(title="λ di Lyapunov sotto carico"); ax[2].axhline(0, color="0.5", lw=1, ls=":")
ax[3].set(title="accumulo, r² su 400 cicli", ylim=(0, 1))
for a in ax:
    a.set_xticks(x, CONDS, fontsize=8); a.grid(axis="y", color="0.9"); a.spines[["top", "right"]].set_visible(False)
ax[1].legend(fontsize=8)
fig.suptitle("λ: perdita della soglia (dimentica in ~1/λ cicli); η: velocità dell'integratore (1 = originale). 4 semi, media ± dev. std.", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "soglia_sintesi.png"), dpi=110)

# ---------------------------------------------------------------- tracce (seme 0)
F = sorted(glob.glob(os.path.join(HERE, "tracce", "*.npz")))
if F:
    print("\n== Tracce, seme 0: dove sta la memoria")
    fig, ax = plt.subplots(len(F), 2, figsize=(15, 2.6 * len(F)), squeeze=False)
    for i, f in enumerate(F):
        z = np.load(f); Y, TH, lab, since = z["Y"], np.log(np.maximum(z["TH"], 1e-6)), z["label"], z["since"]
        name = os.path.basename(f)[:-4].replace("_", " ")
        ok = (lab >= 0) & (np.arange(len(lab)) >= 2000)
        # quanto il profilo dei 500 neuroni, a distanza s dal simbolo, somiglia al profilo medio della sua classe
        # rispetto alle altre: separazione = corr(con la propria classe) − media corr(con le altre)
        for j, (X, nm) in enumerate(((Y, "attività"), (TH, "log θ"))):
            mu = X[ok].mean(0); Xc = X - mu
            cent = np.stack([Xc[ok & (lab == c) & (since >= 50)].mean(0) for c in range(4)])
            cn = cent / np.linalg.norm(cent, axis=1, keepdims=True)
            bins = np.arange(0, 700, 25); sep = []
            for b in bins:
                sel = ok & (since >= b) & (since < b + 25)
                v = Xc[sel] / np.maximum(np.linalg.norm(Xc[sel], axis=1, keepdims=True), 1e-9)
                c = v @ cn.T; own = c[np.arange(len(c)), lab[sel]]
                sep.append(float((own - (c.sum(1) - own) / 3).mean()))
            ax[i, j].plot(bins + 12, sep, "o-", ms=3, color="#2a6fdb" if j == 0 else "#d9730d")
            ax[i, j].axhline(0, color="0.5", lw=1, ls=":"); ax[i, j].set_ylabel(name, fontsize=8)
            ax[i, j].set_title(f"{nm}: somiglianza al profilo del simbolo giusto meno agli altri", fontsize=9)
            print(f"  {name} {nm}: separazione a 0–25 {sep[0]:.3f}, 100–125 {sep[4]:.3f}, 400–425 {sep[16]:.3f}, 650–675 {sep[26]:.3f}")
        print(f"  {name}: memoria di lavoro 400–700 (seme 0) {float(z['wm']):.2f}; varianza dei neuroni: att {Y[2000:].std(0).mean():.4f}")
    for a in ax[-1]: a.set_xlabel("cicli dal simbolo")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "soglia_tracce.png"), dpi=110)

# ---------------------------------------------------------------- controllo Hebb
P = os.path.join(HERE, "controllo_hebb.jsonl")
if os.path.exists(P):
    C = [json.loads(l) for l in open(P)]
    print("\n== Controllo: soglia (orig / λ 1/20) × pesi (Hebb acceso / fermi da 0 / fermi dopo 5000), semi 0 e 1")
    print("memoria di lavoro 400–700 dall'attività | dalla sola θ   (caso 0,25)")
    for n in NETS:
        for c in ("orig", "λ1/20"):
            row = []
            for m in ("hebb", "fermi0", "fermi5000"):
                rr = sorted([r for r in C if r["nome"] == n and r["cond"] == c and r["modo"] == m], key=lambda r: r["seed"])
                row.append(f"{m}: " + "/".join(f"{r['att']['400-700']:.2f}" for r in rr) + " | " + "/".join(f"{r['soglia']['400-700']:.2f}" for r in rr))
            print(f"  {n} {c}".ljust(26), "   ".join(row))
    print("variazione massima dei pesi con Hebb spento:", max(r["dw_max"] for r in C if r["modo"] != "hebb"))
