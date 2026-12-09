"""Compiti di tempi lunghi: centinaia di cicli invece delle poche decine di MC e NARMA-10.

I compiti di :mod:`.memory` e :mod:`.tasks` guardano indietro al massimo ~50 cicli. Se il
ritmo proprio della rete (~0,1–0,2 cicli⁻¹) corrisponde al gamma del cervello, 1 ciclo vale
circa 3–5 ms e quei compiti durano ~0,1–0,2 s, mentre il cervello lavora di continuo su
0,5–10 s. Qui quattro compiti su 100–1.000 cicli, con lo stesso schema degli altri
(correnti esterne su gruppi di neuroni, lettore lineare ridge sugli stati di neuroni che non
ricevono ingressi, allenamento sul primo 70% del tempo e prova sul restante 30%):

- **accumulo di evidenze** (:func:`clicks`, :func:`score_accumulation`): clic casuali a
  sinistra e a destra; per ogni finestra W il lettore stima D_W(t), la differenza tra clic
  a destra e a sinistra negli ultimi W cicli. Misure: r² (la principale) e accuratezza
  bilanciata del segno (0,5 = caso);
- **memoria di lavoro con distrattori** (:func:`cues`, :func:`score_working_memory`): ogni
  300–700 cicli uno fra 4 simboli per pochi cicli, in mezzo rumore; il lettore deve dire
  qual è l'ultimo simbolo. Accuratezza bilanciata per tempo trascorso dal simbolo (0,25 =
  caso);
- **ritmo con continuazione** (:func:`rhythm`, :func:`score_rhythm`): blocchi con un
  battito di periodo P per alcuni periodi, poi silenzio; il lettore stima la fase del
  ritmo (seno e coseno) anche nel silenzio. Misura: aggancio di fase
  R = |media(exp(i·Δφ))| (1 = perfetto, 0 = nessuna informazione), con e senza battito.
  **Usare** :func:`score_rhythm_v2`: la v1 si aggira con un orologio (esperimento 36);
- **contesto nascosto** (:func:`context`, :func:`score_context`): clic con frequenza
  bassa o alta che cambia ogni 200–800 cicli; il lettore deve dire in quale regime si è.
  Accuratezza bilanciata per tempo trascorso dal cambio (0,5 = caso).

E due compiti di **sequenze** (esperimento 25, bRain):

- **ordine** (:func:`sequence_order`, :func:`score_sequence_order`): i 4 simboli arrivano
  ogni volta tutti, in un ordine casuale, a passo fisso; dopo la sequenza il lettore deve
  dire quale simbolo era in ogni posizione. Poiché i simboli sono sempre gli stessi, sapere
  quali sono arrivati non serve: conta solo l'ordine. Accuratezza bilanciata per posizione
  (0,25 = caso);
- **secondo ordine** (:func:`second_order`, :func:`score_second_order`): la sequenza
  A B A C ripetuta con intervalli irregolari; il lettore deve prevedere il simbolo
  successivo. Dopo una A il successivo dipende da che cosa c'era prima della A: per
  quei cicli l'accuratezza bilanciata (0,5 = caso) misura la memoria dell'ordine oltre
  l'ultimo simbolo.

Le funzioni generano gli ingressi come matrici ``U`` (T × canali) e valutano gli stati;
:func:`channel_masks` e :func:`drive_channels` collegano i canali alla rete.
"""

from __future__ import annotations

import numpy as np

from .memory import ridge_r2

TRAIN_FRAC = 0.7


# --- collegamento alla rete ------------------------------------------------------------------------

def channel_masks(shape, fractions, seed: int, signed=None) -> list[np.ndarray]:
    """Maschere d'ingresso su gruppi **disgiunti** di neuroni scelti a caso.

    ``fractions[c]`` è la frazione dei neuroni del canale c. Con ``signed[c]`` vero il
    segno è ±1 casuale (come :func:`.memory.input_weights`), altrimenti +1 (eventi
    eccitatori: clic, simboli, battiti).
    """
    n = int(np.prod(shape))
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    out, start = [], 0
    for c, f in enumerate(fractions):
        k = int(round(f * n))
        if start + k > n:
            raise ValueError("frazioni d'ingresso oltre il 100% dei neuroni")
        m = np.zeros(n, np.float32)
        sel = perm[start:start + k]
        m[sel] = np.where(rng.random(k) < 0.5, -1.0, 1.0) if (signed and signed[c]) else 1.0
        out.append(m.reshape(shape))
        start += k
    return out


def drive_channels(sim, U: np.ndarray, masks, amps, pick: np.ndarray, quiet: np.ndarray):
    """Simula con la corrente ``Σ_c amps[c] · U[t, c] · masks[c]`` a ogni ciclo.

    Restituisce (stati T × len(pick) dei neuroni ``pick``, attività media T dei neuroni
    ``quiet``, cioè senza ingresso: il segnale "a elettrodo" su cui si misura l'EEG).
    """
    shape = sim.topo.shape
    M = np.stack([np.asarray(m, np.float32).reshape(-1) for m in masks])   # C × N
    a = np.asarray(amps, np.float32)
    states = np.empty((len(U), len(pick)), np.float32)
    mean_q = np.empty(len(U), np.float32)
    for t in range(len(U)):
        sim.ext = ((U[t].astype(np.float32) * a) @ M).reshape(shape)
        sim.step()
        act = sim.state.last_activity.reshape(-1)
        states[t] = act[pick]
        mean_q[t] = act[quiet].mean()
    sim.ext = None
    return states, mean_q


def _test_index(T: int, t0: int, train_frac: float = TRAIN_FRAC) -> np.ndarray:
    idx = np.arange(t0, T)
    return idx[int(len(idx) * train_frac):]


def balanced_acc(pred_lab: np.ndarray, true_lab: np.ndarray, mask=None) -> float:
    """Accuratezza bilanciata: media dei richiami delle classi presenti. Il livello del caso
    è 1/numero di classi anche con poche prove e classi sbilanciate (una stima costante
    indovina una classe sola)."""
    if mask is not None:
        pred_lab, true_lab = pred_lab[mask], true_lab[mask]
    cls = np.unique(true_lab)
    return float(np.mean([(pred_lab[true_lab == c] == c).mean() for c in cls])) if len(cls) else float("nan")


def _bin_acc(pred_lab, true_lab, since: np.ndarray, bins) -> dict:
    return {f"{lo}-{hi}": balanced_acc(pred_lab, true_lab, (since >= lo) & (since < hi)) for lo, hi in bins}


# --- 1. accumulo di evidenze -------------------------------------------------------------------------

def clicks(T: int, rng, p: float = 0.04) -> np.ndarray:
    """Clic indipendenti a sinistra (colonna 0) e a destra (colonna 1), probabilità ``p`` per ciclo."""
    return (rng.random((T, 2)) < p).astype(np.float32)


def window_sum(x: np.ndarray, W: int) -> np.ndarray:
    """Somma di x sugli ultimi W cicli, ciclo corrente compreso."""
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
    t = np.arange(len(x))
    return c[t + 1] - c[np.maximum(t + 1 - W, 0)]


def score_accumulation(states: np.ndarray, U: np.ndarray, t0: int,
                       windows=(25, 50, 100, 200, 400, 800), ridge: float = 1e-4) -> dict:
    d = U[:, 1].astype(np.float64) - U[:, 0]
    t0 = max(t0, max(windows))
    Y = np.stack([window_sum(d, W) for W in windows], axis=1)
    r2, pred, Yte = ridge_r2(states, Y, t0, TRAIN_FRAC, ridge)
    acc = {W: balanced_acc(np.sign(pred[:, k]), np.sign(Yte[:, k]), Yte[:, k] != 0) for k, W in enumerate(windows)}
    return {"acc_r2": {W: float(r2[k]) for k, W in enumerate(windows)}, "acc_sign": acc}


# --- 2. memoria di lavoro con distrattori ----------------------------------------------------------

def cues(T: int, rng, n_cues: int = 4, gap=(300, 700), dur: int = 5):
    """Simboli (un canale per simbolo) di ``dur`` cicli a intervalli casuali in ``gap``.

    Restituisce (U T × n_cues, etichetta dell'ultimo simbolo per ciclo, −1 prima del
    primo; cicli trascorsi dall'inizio dell'ultimo simbolo).
    """
    U = np.zeros((T, n_cues), np.float32)
    label = np.full(T, -1, np.int64)
    since = np.full(T, -1, np.int64)
    t = int(rng.integers(gap[0] // 2, gap[1] // 2))
    while t < T:
        c = int(rng.integers(n_cues))
        U[t:t + dur, c] = 1.0
        nxt = t + int(rng.integers(gap[0], gap[1] + 1))
        label[t:nxt] = c
        since[t:nxt] = np.arange(min(nxt, T) - t)
        t = nxt
    return U, label, since


def score_working_memory(states: np.ndarray, label: np.ndarray, since: np.ndarray, t0: int,
                         n_cues: int = 4, bins=((5, 50), (50, 100), (100, 200), (200, 400), (400, 700)),
                         ridge: float = 1e-4) -> dict:
    first = int(np.argmax(label >= 0))
    t0 = max(t0, first)
    Y = np.eye(n_cues)[np.maximum(label, 0)]
    _, pred, Yte = ridge_r2(states, Y, t0, TRAIN_FRAC, ridge)
    pl, tl = pred.argmax(axis=1), Yte.argmax(axis=1)
    s = since[_test_index(len(label), t0)]
    return {"wm_acc": balanced_acc(pl, tl, s >= 5), "wm_acc_bins": _bin_acc(pl, tl, s, bins)}


# --- 3. ritmo con continuazione ----------------------------------------------------------------------

def rhythm(T: int, P: int, rng, on: int = 5, off: int = 3, dur: int = 2):
    """Blocchi: ``on`` battiti di periodo ``P`` (``dur`` cicli ciascuno), poi ``off`` periodi
    di silenzio e una pausa casuale di 0–P cicli; ogni blocco ha una fase nuova.

    Restituisce (U T × 1, fase del ritmo per ciclo, stato per ciclo: 1 = battiti presenti
    (dal primo battito a un periodo dopo l'ultimo), 2 = silenzio di continuazione, 0 = pausa
    tra i blocchi, esclusa dalle misure perché la fase del blocco nuovo non si può sapere).
    """
    U = np.zeros((T, 1), np.float32)
    phase = np.zeros(T)
    part = np.zeros(T, np.int8)
    t = 0
    while t < T:
        start = t + int(rng.integers(0, P))
        end = start + (on + off) * P
        for k in range(on):
            U[start + k * P:start + k * P + dur, 0] = 1.0
        seg = np.arange(start, min(end, T))
        phase[seg] = 2 * np.pi * (seg - start) / P
        part[start:min(start + on * P, T)] = 1
        part[min(start + on * P, T):min(end, T)] = 2
        t = end
    return U, phase, part


def score_rhythm(states: np.ndarray, phase: np.ndarray, part: np.ndarray, t0: int,
                 ridge: float = 1e-4) -> dict:
    """Lettore allenato sui soli cicli con fase definita (battiti e silenzio, non le pause)."""
    keep = np.flatnonzero(part[t0:] > 0) + t0
    Y = np.stack([np.sin(phase[keep]), np.cos(phase[keep])], axis=1)
    _, pred, Yte = ridge_r2(states[keep], Y, 0, TRAIN_FRAC, ridge)
    dphi = np.arctan2(pred[:, 0], pred[:, 1]) - np.arctan2(Yte[:, 0], Yte[:, 1])
    z = np.exp(1j * dphi)
    p = part[keep][_test_index(len(keep), 0)]
    R = lambda sel: float(np.abs(z[sel].mean())) if sel.any() else float("nan")
    return {"rhythm_R_on": R(p == 1), "rhythm_R_off": R(p == 2)}


def score_rhythm_v2(states: np.ndarray, phase: np.ndarray, part: np.ndarray, t0: int, ridge: float = 1e-4,
                    noise: float = 3e-3, fakes=(1.37, 0.73), seed: int = 0) -> dict:
    """Ritmo con continuazione, versione 2 (esperimento 36, docs/esperimenti/2026-12-09-ritmo-orologio).

    La v1 (:func:`score_rhythm`) si aggira con un **orologio**: nel silenzio la rete si ferma
    lentamente e il lettore, che normalizza ogni neurone, ricava da variazioni di 10⁻⁵ il tempo
    trascorso dall'ultimo battito e da quello la fase di qualunque periodo. Due correzioni:

    1. **rumore di lettura** assoluto ``noise`` (deviazione standard, attività in [0, 1])
       aggiunto agli stati prima del lettore: sotto quella risoluzione non c'è informazione;
    2. **periodi finti**: lo stesso lettore deve stimare la fase di un ritmo di periodo
       ``P · f`` per ogni ``f`` in ``fakes``, che nell'ingresso non c'è. Un oscillatore vero
       non ci riesce, un orologio sì.

    ``rhythm_R_off_v2 = max(0, R_off − max R_finto)`` (entrambi con il rumore). Calibrazione
    sui sintetici: oscillatori 0,90–0,93, orologi (anche grandi) e rumore 0.
    """
    X = np.asarray(states, np.float32)
    if noise > 0:
        X = X + np.random.default_rng(seed).normal(0.0, noise, X.shape).astype(np.float32)
    keep = np.flatnonzero(part[t0:] > 0) + t0
    p = part[keep][_test_index(len(keep), 0)]

    def lock(ph):
        Y = np.stack([np.sin(ph[keep]), np.cos(ph[keep])], axis=1)
        _, pred, Yte = ridge_r2(X[keep], Y, 0, TRAIN_FRAC, ridge)
        z = np.exp(1j * (np.arctan2(pred[:, 0], pred[:, 1]) - np.arctan2(Yte[:, 0], Yte[:, 1])))
        return {k: (float(np.abs(z[p == k].mean())) if (p == k).any() else float("nan")) for k in (1, 2)}

    true = lock(phase)
    fake = max(lock(phase / f)[2] for f in fakes)
    return {"rhythm_R_on_v2": true[1], "rhythm_R_off_noisy": true[2], "rhythm_R_off_fake": fake,
            "rhythm_R_off_v2": max(0.0, true[2] - fake)}


# --- 4. contesto nascosto ----------------------------------------------------------------------------

def context(T: int, rng, rates=(0.01, 0.03), seg=(200, 800)):
    """Clic su un canale con frequenza ``rates[0]`` o ``rates[1]`` a seconda del regime, che
    cambia ogni ``seg`` cicli (casuale). Restituisce (U T × 1, regime 0/1, cicli dal cambio)."""
    regime = np.zeros(T, np.int64)
    since = np.zeros(T, np.int64)
    t, r = 0, int(rng.integers(2))
    while t < T:
        n = int(rng.integers(seg[0], seg[1] + 1))
        e = min(t + n, T)
        regime[t:e] = r
        since[t:e] = np.arange(e - t)
        t, r = t + n, 1 - r
    U = (rng.random(T) < np.asarray(rates)[regime]).astype(np.float32)[:, None]
    return U, regime, since


def score_context(states: np.ndarray, regime: np.ndarray, since: np.ndarray, t0: int,
                  bins=((0, 50), (50, 150), (150, 300), (300, 800)), ridge: float = 1e-4) -> dict:
    _, pred, Yte = ridge_r2(states, regime.astype(float), t0, TRAIN_FRAC, ridge)
    pl, tl = (pred[:, 0] > 0.5).astype(int), (Yte[:, 0] > 0.5).astype(int)
    s = since[_test_index(len(regime), t0)]
    return {"ctx_acc": balanced_acc(pl, tl), "ctx_acc_bins": _bin_acc(pl, tl, s, bins)}


# --- 5. sequenze: ordine ----------------------------------------------------------------------------

def sequence_order(T: int, rng, n_sym: int = 4, step: int = 10, dur: int = 5, pause=(150, 300)):
    """Ogni prova: i ``n_sym`` simboli in un ordine casuale, uno ogni ``step`` cicli (``dur``
    cicli ciascuno), poi una pausa casuale in ``pause`` prima della prova successiva.

    Restituisce (U T × n_sym; ordine dell'ultima sequenza completa per ciclo, T × n_sym;
    parte valida per ciclo, 1 dalla fine dell'ultimo simbolo all'inizio della prova dopo;
    cicli trascorsi dalla fine della sequenza).
    """
    U = np.zeros((T, n_sym), np.float32)
    order = np.full((T, n_sym), -1, np.int64)
    part = np.zeros(T, np.int8)
    since = np.full(T, -1, np.int64)
    t = int(rng.integers(pause[0] // 2, pause[1] // 2))
    while t < T:
        perm = rng.permutation(n_sym)
        for k, c in enumerate(perm):
            U[t + k * step:t + k * step + dur, c] = 1.0
        end = t + (n_sym - 1) * step + dur
        nxt = end + int(rng.integers(pause[0], pause[1] + 1))
        if end < T:
            e = min(nxt, T)
            order[end:e] = perm
            part[end:e] = 1
            since[end:e] = np.arange(e - end)
        t = nxt
    return U, order, part, since


def score_sequence_order(states: np.ndarray, order: np.ndarray, part: np.ndarray, since: np.ndarray, t0: int,
                         bins=((0, 50), (50, 150), (150, 300)), ridge: float = 1e-4) -> dict:
    """Un lettore (one-hot) per posizione, allenato sui soli cicli validi dopo le sequenze."""
    n = order.shape[1]
    keep = np.flatnonzero(part[t0:] > 0) + t0
    Y = np.concatenate([np.eye(n)[order[keep, k]] for k in range(n)], axis=1)
    _, pred, _ = ridge_r2(states[keep], Y, 0, TRAIN_FRAC, ridge)
    te = keep[_test_index(len(keep), 0)]
    s = since[te]
    pos, pos_bins = [], []
    for k in range(n):
        pl, tl = pred[:, k * n:(k + 1) * n].argmax(axis=1), order[te, k]
        pos.append(balanced_acc(pl, tl))
        pos_bins.append(_bin_acc(pl, tl, s, bins))
    return {"ord_acc": float(np.mean(pos)), "ord_acc_pos": pos,
            "ord_acc_bins": {b: float(np.nanmean([pb[b] for pb in pos_bins])) for b in pos_bins[0]}}


# --- 6. sequenze: secondo ordine --------------------------------------------------------------------

def second_order(T: int, rng, pattern=(0, 1, 0, 2), step: int = 30, jitter: int = 10, dur: int = 5):
    """La sequenza ``pattern`` ripetuta, un simbolo ogni ``step`` ± ``jitter`` cicli (casuale,
    così il successivo non si ricava contando i cicli).

    Restituisce (U T × simboli; simbolo successivo per ciclo; simbolo corrente; cicli dal
    suo inizio; ambiguo per ciclo: vero se dopo il simbolo corrente ``pattern`` prevede più
    di un successivo, cioè se per prevedere serve ricordare anche il simbolo prima).
    """
    n_sym = max(pattern) + 1
    succ = {}
    for i, c in enumerate(pattern):
        succ.setdefault(c, set()).add(pattern[(i + 1) % len(pattern)])
    U = np.zeros((T, n_sym), np.float32)
    nxt_sym = np.zeros(T, np.int64)
    cur = np.zeros(T, np.int64)
    since = np.zeros(T, np.int64)
    t, i = 0, int(rng.integers(len(pattern)))
    while t < T:
        c = pattern[i]
        U[t:t + dur, c] = 1.0
        e = min(t + step + int(rng.integers(-jitter, jitter + 1)), T)
        nxt_sym[t:e] = pattern[(i + 1) % len(pattern)]
        cur[t:e] = c
        since[t:e] = np.arange(e - t)
        t, i = e, (i + 1) % len(pattern)
    amb = np.array([len(succ[c]) > 1 for c in cur])
    return U, nxt_sym, cur, since, amb


def score_second_order(states: np.ndarray, nxt_sym: np.ndarray, since: np.ndarray, amb: np.ndarray, t0: int,
                       dur: int = 5, ridge: float = 1e-4) -> dict:
    """Lettore del simbolo successivo, sui cicli dopo la fine del simbolo corrente.
    ``seq2_acc``: solo i cicli ambigui (0,5 = caso con due successivi possibili);
    ``seq_next_acc``: tutti i cicli (1/numero di simboli = caso)."""
    n = int(nxt_sym.max()) + 1
    keep = np.flatnonzero(since[t0:] >= dur) + t0
    _, pred, _ = ridge_r2(states[keep], np.eye(n)[nxt_sym[keep]], 0, TRAIN_FRAC, ridge)
    te = keep[_test_index(len(keep), 0)]
    pl, tl = pred.argmax(axis=1), nxt_sym[te]
    # nei cicli ambigui la scelta è fra i soli successivi possibili (B o C): così il caso è
    # 0,5 anche per un lettore che non sa nulla e direbbe sempre "A" (il più frequente)
    a = amb[te]
    cand = np.unique(nxt_sym[keep][amb[keep]])
    pa = cand[pred[a][:, cand].argmax(axis=1)] if a.any() else pl[a]
    return {"seq2_acc": balanced_acc(pa, tl[a]), "seq_next_acc": balanced_acc(pl, tl)}
