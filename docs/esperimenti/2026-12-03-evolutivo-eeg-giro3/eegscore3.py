"""Punteggio di "somiglianza a un EEG" per una serie di attività globale.

Caratteristiche di un EEG reale a riposo usate come riferimento:
- fondo aperiodico 1/f^β con β tipicamente 1–2 (stile FOOOF);
- uno o più picchi oscillatori sopra il fondo, ma moderati (circa 0,3–1 unità log10);
- ampiezza del ritmo che va e viene ("burst"), non sinusoidale costante;
- spettro largo (entropia spettrale alta), nessuna attività piatta.
"""
import numpy as np

BAND = (0.004, 0.3)  # cicli^-1 usati per il fit


def _hilbert_env(x):
    n = len(x); X = np.fft.fft(x); h = np.zeros(n)
    h[0] = 1
    if n % 2 == 0: h[n // 2] = 1; h[1:n // 2] = 2
    else: h[1:(n + 1) // 2] = 2
    return np.abs(np.fft.ifft(X * h))


def features(x):
    x = np.asarray(x, float)
    tt = np.arange(len(x)); d = x - np.polyval(np.polyfit(tt, x, 1), tt)   # toglie il trend lineare
    if d.std() < 1e-9:
        return None
    # stazionarietà: quanto si spostano le medie dei 4 quarti rispetto alla variabilità
    q = len(x) // 4; qm = [x[i * q:(i + 1) * q].mean() for i in range(4)]
    drift = float((max(qm) - min(qm)) / max(d.std(), 1e-12))
    # spettro di Welch semplice: segmenti di 512 con sovrapposizione 50%, finestra di Hann
    L = 512; step = 256; w = np.hanning(L)
    segs = [d[i:i + L] * w for i in range(0, len(d) - L + 1, step)]
    P = np.mean([np.abs(np.fft.rfft(s)) ** 2 for s in segs], axis=0)
    f = np.fft.rfftfreq(L)
    m = (f >= BAND[0]) & (f <= BAND[1])
    lf, lp = np.log10(f[m]), np.log10(P[m] + 1e-30)
    # fit aperiodico robusto: due passate, scartando i punti molto sopra la retta (picchi)
    c = np.polyfit(lf, lp, 1)
    for _ in range(2):
        res = lp - np.polyval(c, lf)
        keep = res < np.percentile(res, 60)
        c = np.polyfit(lf[keep], lp[keep], 1)
    beta = -c[0]
    res = lp - np.polyval(c, lf)
    mm = f >= BAND[0]                                   # tutta la banda fino a Nyquist
    res_all = np.log10(P[mm] + 1e-30) - np.polyval(c, np.log10(f[mm]))
    peak = float(res_all.max()); fpk = float(f[mm][res_all.argmax()])
    hf = float(P[f > 0.3].sum() / P[1:].sum())          # potenza sopra 0,3 cicli^-1 (alternanze rapide)
    pn = P[m] / P[m].sum(); H = float(-(pn * np.log(pn + 1e-30)).sum() / np.log(len(pn)))
    # burst: inviluppo del ritmo dominante (banda ±30% attorno al picco)
    X = np.fft.rfft(d); fr = np.fft.rfftfreq(len(d))
    X[(fr < fpk * 0.7) | (fr > fpk * 1.3)] = 0
    nb = np.fft.irfft(X, len(d)); env = _hilbert_env(nb)[50:-50]
    burst = float(env.std() / max(env.mean(), 1e-12))
    return dict(beta=float(beta), peak=peak, fpeak=fpk, entropy=H, burst=burst, drift=drift, hf=hf,
                cv=float(x.std() / max(x.mean(), 1e-12)))


def _bump(v, lo, hi, soft):
    """1 dentro [lo, hi], cala come una gaussiana fuori (larghezza soft)."""
    if v < lo: return float(np.exp(-((lo - v) / soft) ** 2))
    if v > hi: return float(np.exp(-((v - hi) / soft) ** 2))
    return 1.0


def score(x):
    """Restituisce (punteggio 0–1, dettagli). 0 se la rete è piatta/congelata."""
    x = np.asarray(x, float)
    ft = features(x)
    if ft is None: return 0.0, {"motivo": "piatta"}
    tail = x[-300:]
    if ft["cv"] < 0.005 or tail.std() / max(tail.mean(), 1e-12) < 0.002:
        ft["motivo"] = "congelata o quasi"; return 0.0, ft
    # obiettivi calibrati su segnali sintetici "da EEG": rumore 1/f^β (β 1–2) più un
    # ritmo con inviluppo variabile (vedi README del giro 2). Il rumore bianco ottiene circa 0,3.
    s = dict(
        aperiodico=_bump(ft["beta"], 1.0, 2.0, 0.5),
        picco=_bump(ft["peak"], 1.2, 3.0, 0.8),
        entropia=_bump(ft["entropy"], 0.45, 0.85, 0.1),
        burst=_bump(ft["burst"], 0.55, 0.8, 0.15),
    )
    wts = dict(aperiodico=0.45, picco=0.25, entropia=0.15, burst=0.15)
    tot = sum(wts[k] * s[k] for k in s)
    # penalità: alternanze ciclo per ciclo (potenza vicino a Nyquist), assenti in un EEG.
    # La deriva delle medie NON si penalizza: un vero 1/f ha per natura medie che vagano
    # (sui segnali sintetici con β = 2 vale fino a 2,6); il trend lineare è già tolto.
    pen = _bump(ft["hf"], 0.0, 0.15, 0.1)
    ft["penalita"] = round(pen, 3); tot *= pen
    ft.update({"s_" + k: round(v, 3) for k, v in s.items()})
    return float(tot), ft


def chaos_gate(lam):
    """1 se 0,02 <= λ <= 0,2 (caos debole); sotto cala in fretta (larghezza 0,02), sopra più piano (0,1)."""
    if lam != lam: return 0.0
    if lam < 0.02: return float(np.exp(-((0.02 - lam) / 0.02) ** 2))   # λ ≈ 0: ciclo limite, non caos
    return _bump(lam, 0.02, 0.2, 0.1)
