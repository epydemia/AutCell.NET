"""Showcase: monta il video dalle scene generate da ``dati.py``.

Uso: python video.py CARTELLA_DATI GA_GENERAZIONI.jsonl OUT.mp4

Il cubo è disegnato come 4.096 punti luminosi in prospettiva isometrica che ruota piano. La
luminosità di un neurone è quanto è cambiata la sua attività dal ciclo prima, su scala
logaritmica (da 0,01 a 0,4): una rete ferma resta buia, una caotica sfarfalla tutta, una
al bordo del caos risponde agli stimoli. I neuroni che ricevono un ingresso si colorano del
colore del loro canale mentre lo ricevono. Il suono (metronomo) è sintetizzato a parte e
unito con ffmpeg.
"""
import os, sys, json, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 30                            # coordinate logiche
S = float(os.environ.get("SCALA", "1.5"))           # 1,5 → 1920×1080
PW, PH = int(W * S), int(H * S)
CRF = os.environ.get("CRF", "18")
sc = lambda v: int(round(v * S))
SR = 22050                                           # come la voce di Piper
PIPER = os.path.expanduser("~/.local/piper-venv/bin/piper")
VOICE = os.path.expanduser("~/.local/piper-voices/it_IT-paola-medium.onnx")
AUDIO = []                                           # (istante in s, chiave del suono o della frase)
CLIPS = {}
VOCE = {
    "intro": "Questo è Àut-cèll: quattromilanovantasei neuroni artificiali, disposti in un cubo, che girano su un Ràsberri Pài. "
             "È un automa cellulare nato nel duemila, e ripreso quest'anno con un esperimento al giorno.",
    "regimi": "Tre reti ricevono lo stesso ingresso. La prima è spenta: lo stimolo non si propaga. "
              "La seconda è caotica: si accende tutta, e dimentica subito. La terza sta al bordo del caos: risponde, e ricorda.",
    "mem_intro": "Il gioco della memoria. Un colore lampeggia nel cubo per un istante. "
                 "Poi, per centinaia di cicli, solo rumore, per confondere la rete. Alla fine chiediamo: quale colore era?",
    "mem_loop": "Le barre mostrano cosa legge il decodificatore nell'attività della rete, ciclo dopo ciclo.",
    "mem_fine": "Su tutta la prova, la rete risponde giusto nel novantotto per cento dei casi; tirando a indovinare si farebbe il venticinque. "
                "La memoria sta nella soglia di ogni singolo neurone: una regola scritta nel duemila, che si comporta come un integratore.",
    "met_intro": "Il metronomo. La rete ascolta cinque battiti regolari: il suono grave. Poi, silenzio. "
                 "Il suono acuto è il battito che la rete continua a tenere da sola.",
    "met_fine": "Nel silenzio, la rete resta a tempo. Nessuno le ha insegnato il ritmo: un lettore lineare legge la fase dall'attività dei neuroni.",
    "evo": "Un algoritmo genetico sceglie le reti migliori, generazione dopo generazione. Ogni punto è una rete. "
           "La rete tipica migliora; la migliore è già vicina al massimo, con questi parametri.",
    "fine": "Ecco cosa sa fare, finora. Le risposte le legge un decodificatore, su tratti mai visti; con gli stati rimescolati si torna al caso. "
            "I prossimi passi: i ritardi di conduzione, e poi imparare a stare in piedi, e a cantare.",
}


def clip(key):
    if key not in CLIPS:
        path = f"/tmp/claude-1000/voce_{key}.wav"
        subprocess.run([PIPER, "-m", VOICE, "-f", path, "--length-scale", "1.08", "--sentence-silence", "0.35"],
                       input=VOCE[key].encode(), check=True, capture_output=True)
        with wave.open(path) as w:
            assert w.getframerate() == SR
            CLIPS[key] = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return CLIPS[key]


def say(out, key, delay=0.4):
    """Mette la frase ``key`` a partire da adesso (+ ``delay``); restituisce la durata in secondi."""
    if not os.path.exists(VOICE):
        return 0.0
    AUDIO.append((out.n / FPS + delay, key))
    return len(clip(key)) / SR + delay
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = np.array([9, 12, 22], np.float32)
INK = (236, 238, 245)
DIM = (150, 158, 178)
CUE = [(255, 92, 92), (255, 196, 64), (90, 210, 120), (90, 160, 255)]   # i 4 simboli
CUE_N = ["rosso", "giallo", "verde", "blu"]
F = {s: ImageFont.truetype(FONT, sc(s)) for s in (20, 24, 28, 34)}
FB = {s: ImageFont.truetype(FONTB, sc(s)) for s in (24, 30, 40, 56)}
N = 16
g = np.stack(np.meshgrid(*[np.arange(N)] * 3, indexing="ij"), -1).reshape(-1, 3) - (N - 1) / 2
_c = (N - 1) / 2 + 0.6; _l = np.linspace(-_c, _c, 120)
def _edges():
    out = []
    for ax in range(3):
        for a in (-_c, _c):
            for b in (-_c, _c):
                e = np.empty((120, 3)); o = [k for k in range(3) if k != ax]
                e[:, ax] = _l; e[:, o[0]] = a; e[:, o[1]] = b; out.append(e)
    return np.concatenate(out)


EDGES = _edges()


def lumin(prev, cur):
    d = np.abs(cur.astype(np.float32) - prev.astype(np.float32))
    return np.clip((np.log10(np.maximum(d, 1e-2)) + 2.0) / 1.6, 0, 1)


def cube(size, lum, ang, tint=None):
    """Immagine RGB del cubo, lato ``size`` in coordinate logiche: luminosità ``lum`` (4096), colori ``tint`` (4096×3)."""
    size = sc(size)
    ca, sa = np.cos(ang), np.sin(ang)
    P = np.concatenate([g, EDGES]); ne = len(EDGES)
    lum = np.concatenate([lum, np.zeros(ne)])
    if tint is not None: tint = np.concatenate([tint, np.zeros((ne, 3), np.float32)])
    x = P[:, 0] * ca - P[:, 1] * sa; y = P[:, 0] * sa + P[:, 1] * ca; z = P[:, 2]
    tilt = 0.42
    py = -z * np.cos(tilt) + y * np.sin(tilt); depth = y * np.cos(tilt) + z * np.sin(tilt)
    persp = 1.0 / (1.0 - depth / 60.0)                                 # un filo di prospettiva
    px = x * persp; py = py * persp
    s = size * 0.036
    u = (px * s + size / 2).astype(int); v = (py * s + size / 2).astype(int)
    fade = 0.55 + 0.45 * (depth - depth.min()) / np.ptp(depth)       # lontano più scuro
    base = np.array([60, 110, 200], np.float32); hot = np.array([215, 245, 255], np.float32)
    col = base[None] * 0.10 + (hot[None] - base[None] * 0.10) * (lum[:, None] ** 0.8)
    col[-ne:] = (34, 52, 90)                                           # spigoli del cubo
    if tint is not None:
        m = tint.sum(1) > 0; col[m] = tint[m]
    col *= fade[:, None]
    img = np.zeros((size, size, 3), np.float32)
    ok = (u >= 1) & (u < size - 1) & (v >= 1) & (v < size - 1)
    for du, dv, w in ((0, 0, 1.0), (1, 0, .45), (-1, 0, .45), (0, 1, .45), (0, -1, .45)):
        np.add.at(img, (v[ok] + dv, u[ok] + du), col[ok] * w)
    glow = img.copy()
    k = np.exp(-np.linspace(-2.5, 2.5, 13) ** 2); k /= k.sum()
    for ax in (0, 1):
        glow = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), ax, glow)
    return np.clip(img * 0.9 + glow * 2.2, 0, 255)


def canvas():
    return np.broadcast_to(BG, (PH, PW, 3)).copy()


def paste(cv, im, x, y):
    x, y = sc(x), sc(y); h, w = im.shape[:2]; cv[y:y + h, x:x + w] = np.maximum(cv[y:y + h, x:x + w], im)


def line(cv, x0, y0, x1, y1, col, w=4):
    """Segmento spesso in coordinate logiche."""
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * S) + 1
    for t in np.linspace(0, 1, n):
        x, y = sc(x0 + (x1 - x0) * t), sc(y0 + (y1 - y0) * t); r = max(1, sc(w / 2))
        cv[y - r:y + r, x - r:x + r] = col


def halo(cv, cx, cy, R, col, amp):
    """Alone luminoso circolare (coordinate logiche), sommato all'immagine."""
    if amp <= 0.01: return
    r = sc(R); X, Y = np.meshgrid(np.arange(-r, r), np.arange(-r, r))
    m = np.exp(-((np.hypot(X, Y) / r - 0.78) / 0.12) ** 2) * amp
    x, y = sc(cx), sc(cy)
    sub = cv[y - r:y + r, x - r:x + r]; sub += m[..., None] * np.asarray(col, np.float32); np.clip(sub, 0, 255, out=sub)


def rect(cv, x0, y0, x1, y1, col):
    """Rettangolo pieno in coordinate logiche."""
    cv[sc(y0):sc(y1), sc(x0):sc(x1)] = col


def text(img, items):
    d = ImageDraw.Draw(img)
    for (x, y, s, font, col, *anchor) in items:
        d.text((x * S, y * S), s, font=font, fill=col, anchor=anchor[0] if anchor else "la")
    return img


class Out:
    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{PW}x{PH}",
                                   "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", CRF,
                                   "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
        self.n = 0

    def put(self, cv, items=()):
        img = Image.fromarray(cv.astype(np.uint8)); text(img, items)
        self.p.stdin.write(img.tobytes()); self.n += 1

    def close(self):
        self.p.stdin.close(); self.p.wait()


def fade_items(items, a):
    return [(x, y, s, f, tuple(int(c * a + b * (1 - a)) for c, b in zip(col, BG)), *r) for (x, y, s, f, col, *r) in items]


def title_card(out, lines, secs, cubelum=None, ang0=0.0, voce=None):
    if voce: secs = max(secs, say(out, voce) + 1.0)
    n = int(secs * FPS)
    for i in range(n):
        a = min(1, i / 12, (n - i) / 12)
        cv = canvas()
        if cubelum is not None:
            paste(cv, cube(560, cubelum(i), ang0 + i * 0.004) * a * 0.9, W - 620, 80)
        out.put(cv, fade_items(lines, a))


# ------------------------------------------------------------------ scene

def scena_regimi(out, D, ang):
    fr = {k: np.load(os.path.join(D, f"regime_{k}.npz"))["frames"] for k in ("spenta", "caotica", "bordo")}
    lab = {"spenta": ("Spenta", "l'ingresso non si propaga"), "caotica": ("Caotica", "tutto sfarfalla: dimentica subito"),
           "bordo": ("Al bordo del caos", "risponde e ricorda")}
    T = 399
    rep = max(1, int(np.ceil((say(out, "regimi") + 0.8) * FPS / T)))   # fotogrammi per ciclo
    for f_ in range(T * rep):
        i = f_ // rep
        a = min(1, f_ / 10, (T * rep - f_) / 10)
        cv = canvas()
        for j, k in enumerate(("spenta", "caotica", "bordo")):
            paste(cv, cube(400, lumin(fr[k][i], fr[k][i + 1]), ang + f_ * 0.006 / rep) * a, 25 + j * 415, 150)
        items = [(W / 2, 40, "Tre reti, lo stesso ingresso", FB[40], INK, "ma"),
                 (W / 2, 96, "luminosità = quanto cambia ogni neurone, ciclo per ciclo", F[24], DIM, "ma")]
        for j, k in enumerate(("spenta", "caotica", "bordo")):
            cx = 225 + j * 415
            items += [(cx, 575, lab[k][0], FB[30], INK if k != "bordo" else (130, 220, 255), "ma"), (cx, 618, lab[k][1], F[24], DIM, "ma")]
        out.put(cv, fade_items(items, a))


def scena_memoria(out, D, ang):
    z = np.load(os.path.join(D, "memoria.npz")); fr, u, lab, since, pred, M = z["frames"], z["u"], z["label"], z["since"], z["pred"], z["masks"]
    T = len(fr) - 1; step = 2                         # 2 cicli per fotogramma: 60 cicli al secondo
    chan = np.argmax(np.abs(M), 0); inch = (np.abs(M).sum(0) > 0)
    cues = np.flatnonzero(since == 0)
    title_card(out, [(70, 250, "Il gioco della memoria", FB[56], INK),
                     (70, 340, "Un colore lampeggia nel cubo per 5 cicli.", F[34], INK),
                     (70, 390, "Poi centinaia di cicli di rumore, per confondere.", F[34], INK),
                     (70, 440, "Alla fine: quale colore era?", F[34], (130, 220, 255))], 5.0, voce="mem_intro")
    say(out, "mem_loop", 1.0)
    sched = []                                         # (ciclo, fotogramma interno)
    i = 0
    while i < T:
        if 0 <= since[i] < 12:                        # rallentatore sul lampo: 6 fotogrammi per ciclo
            sched += [(i, k) for k in range(6)]; i += 1
        else:
            sched.append((i, 0)); i += step
    for f_, (i, k) in enumerate(sched):
        cv = canvas()
        tint = np.zeros((4096, 3), np.float32)
        s_ = int(since[i]); L = int(lab[i])
        if L >= 0 and s_ >= 0:                        # i neuroni del simbolo: pieni durante il lampo, poi sfumano
            fade = 1.0 if s_ < 5 else max(0.0, 1 - (s_ - 5) / 120)
            if fade > 0:
                tint[(chan == 1 + L) & inch] = np.asarray(CUE[L], np.float32) * (0.35 + 0.65 * fade)
        paste(cv, cube(620, lumin(fr[i], fr[i + 1]), ang + f_ * 0.002, tint), 40, 70)
        items = [(70, 30, "Il gioco della memoria", FB[30], INK)]
        if 0 <= s_ < 5:
            items.append((70, 660, "Il lampo: 5 cicli, al rallentatore", F[24], CUE[L]))
        s = s_
        if s >= 0 and L >= 0:
            p = pred[i]; guess = int(np.argmax(p))
            on = s < 5; a = 1.0 if on else max(0.25, 1 - (s - 5) / 60)
            rect(cv, 1080, 112, 1170, 202, tuple(int(c * a + b * (1 - a)) for c, b in zip(CUE[L], (28, 34, 52))))
            items += [(730, 120, "Simbolo mostrato", F[24], DIM), (730, 152, CUE_N[L], FB[40], CUE[L]),
                      (730, 230, "Cicli passati", F[24], DIM), (730, 262, f"{s}", FB[56], INK),
                      (730, 360, "La rete risponde", F[24], DIM)]
            if s < 5:
                items.append((730, 392, "…", FB[40], DIM))
            else:
                items.append((730, 392, CUE_N[guess], FB[40], CUE[guess]))
            pp = np.clip(p, 0, None); pp = pp / max(pp.sum(), 1e-9)
            for c in range(4):
                y0 = 470 + c * 42
                rect(cv, 730, y0, 730 + 440 * pp[c], y0 + 26, CUE[c])
                rect(cv, 730 + 440 * pp[c], y0, 1170, y0 + 26, (28, 34, 52))
            items.append((730, 645, "Rumore continuo come distrattore", F[20], DIM))
        out.put(cv, items)
    acc = json.load(open(os.path.join(D, "riassunto.json")))["memoria"]["acc"]
    title_card(out, [(70, 260, f"Su tutta la prova: {acc * 100:.0f}% di risposte giuste", FB[40], INK),
                     (70, 330, "Tirando a indovinare: 25%.", F[34], DIM),
                     (70, 380, "Fino a 700 cicli dopo il colore, nonostante il rumore.", F[34], DIM),
                     (70, 470, "La memoria sta nelle soglie dei singoli neuroni,", F[28], (130, 220, 255)),
                     (70, 510, "una regola scritta nel 2000 che si comporta da integratore.", F[28], (130, 220, 255))], 6.0, voce="mem_fine")


def beat_times_net(ph_hat, part):
    """Battiti 'immaginati' dalla rete: quando la fase stimata passa da ~2π a ~0."""
    d = np.diff(ph_hat)
    t = np.flatnonzero(d < -np.pi) + 1
    keep = [x for x in t if part[x] > 0]
    out = []
    for x in keep:                                    # niente battiti doppi a meno di metà periodo
        if not out or x - out[-1] > 30: out.append(x)
    return np.array(out, int)


def scena_metronomo(out, D, ang, audio):
    z = np.load(os.path.join(D, "metronomo.npz")); fr, u, part, ph_hat, mask = z["frames"], z["u"], z["part"], z["ph_hat"], z["mask"]
    T = len(fr) - 1; cps = 30                         # 30 cicli al secondo: un battito ogni 2 s
    real = np.flatnonzero((u[1:] > 0) & (u[:-1] == 0)) + 1
    part = part.copy(); part[:real[0]] = 0             # la coda del blocco precedente conta come pausa
    net = beat_times_net(ph_hat, part)
    title_card(out, [(70, 250, "Il metronomo", FB[56], INK),
                     (70, 340, "La rete ascolta 5 battiti regolari (suono grave).", F[34], INK),
                     (70, 390, "Poi silenzio. Nessun ingresso.", F[34], INK),
                     (70, 440, "Il suono acuto è il battito che la rete continua a tenere.", F[34], (130, 220, 255))], 5.0, voce="met_intro")
    t_start = out.n / FPS
    inp = mask > 0
    for i in range(0, T):
        if i % (cps // FPS if cps >= FPS else 1): continue
        cv = canvas()
        tint = np.zeros((4096, 3), np.float32)
        if u[i] > 0: tint[inp] = (255, 170, 60)
        paste(cv, cube(540, lumin(fr[i], fr[i + 1]), ang + i * 0.004, tint), 620, 40)
        # alone azzurro a ogni battito della rete nel silenzio (arancio sui battiti veri)
        db = [i - b for b in net if 0 <= i - b < 12 and part[b] == 2]
        if db: halo(cv, 890, 310, 280, (110, 210, 255), 0.9 * (1 - db[0] / 12))
        dr = [i - b for b in real if 0 <= i - b < 12]
        if dr: halo(cv, 890, 310, 280, (255, 170, 60), 0.6 * (1 - dr[0] / 12))
        # pendolo da metronomo: azzurro = fase letta dalla rete, arancio tenue = fase vera
        px, py, Lp = 300, 520, 330
        if part[i] > 0:
            av = 0.5 * np.sin(z["phase"][i]); xa, ya = px + Lp * np.sin(av), py - Lp * np.cos(av)
            line(cv, px, py, xa, ya, (120, 85, 40), 4)
        ah = 0.5 * np.sin(ph_hat[i]); xh, yh = px + Lp * np.sin(ah), py - Lp * np.cos(ah)
        line(cv, px, py, xh, yh, (110, 210, 255), 7); rect(cv, xh - 14, yh - 14, xh + 14, yh + 14, (110, 210, 255))
        rect(cv, px - 60, py, px + 60, py + 14, (60, 66, 90))
        # striscia del tempo: battiti veri (arancio) e della rete (azzurro)
        x0, x1, yb = 80, 1200, 640
        rect(cv, x0, yb - 1, x1, yb + 1, (60, 66, 90))
        for b in real:
            if b <= i:
                x = x0 + int((x1 - x0) * b / T); rect(cv, x - 3, yb - 34, x + 3, yb - 4, (255, 170, 60))
        for b in net:
            if b <= i:
                x = x0 + int((x1 - x0) * b / T); rect(cv, x - 3, yb + 4, x + 3, yb + 34, (110, 210, 255))
        xc = x0 + int((x1 - x0) * i / T); rect(cv, xc, yb - 40, xc + 2, yb + 40, (236, 238, 245))
        sil = part[i] == 2
        items = [(70, 30, "Il metronomo", FB[30], INK),
                 (70, 80, "silenzio: batte la rete" if sil else ("battiti veri" if part[i] == 1 else "pausa"), FB[24], (110, 210, 255) if sil else (255, 170, 60)),
                 (x0, yb - 66, "ingresso", F[20], (255, 170, 60)), (x0, yb + 40, "rete", F[20], (110, 210, 255)),
                 (px, py + 26, "il pendolo della rete", F[20], (110, 210, 255), "ma")]
        out.put(cv, items)
    for b in real: audio.append((t_start + b / cps, "grave"))
    for b in net:
        if part[b] == 2: audio.append((t_start + b / cps, "acuto"))
    R = json.load(open(os.path.join(D, "riassunto.json")))["metronomo"]
    title_card(out, [(70, 260, "Nel silenzio la rete resta a tempo", FB[40], INK),
                     (70, 330, f"Aggancio di fase {R['R_off']:.2f} su tutta la prova (1 = perfetto, 0 = a caso).", F[28], DIM),
                     (70, 380, "Nessuno le ha insegnato il ritmo: un lettore lineare", F[28], DIM),
                     (70, 420, "legge la fase dall'attività dei neuroni che non ricevono ingresso.", F[28], DIM)], 5.0, voce="met_fine")


def scena_evoluzione(out, gens_path):
    G = [json.loads(l) for l in open(gens_path)]
    allf = [[x["fitness"] for x in g["pop"]] for g in G]
    n = len(G); secs = max(9.0, say(out, "evo") + 1.0); frames = int(secs * FPS)
    x0, x1, y0, y1 = 160, 1180, 600, 170                # y: fitness 0 → y0, 1 → y1
    X = lambda k: S * (x0 + (x1 - x0) * k / max(n - 1, 1)); Y = lambda f: S * (y0 + (y1 - y0) * f)
    for i in range(frames):
        a = min(1, i / 10, (frames - i) / 10)
        upto = min(n - 1, i / (frames * 0.7) * (n - 1))
        img = Image.fromarray(canvas().astype(np.uint8)); d = ImageDraw.Draw(img)
        for f in (0, .25, .5, .75, 1):
            d.line([(x0 * S, Y(f)), (x1 * S, Y(f))], fill=(34, 40, 60), width=sc(1)); d.text(((x0 - 16) * S, Y(f)), f"{f:.2f}".replace(".", ","), font=F[20], fill=DIM, anchor="rm")
        for k in range(n):
            if k > upto: break
            for f in allf[k]:
                r = 6 * S; j = (hash((k, f)) % 21 - 10) * S
                d.ellipse([X(k) - r + j, Y(max(f, 0)) - r, X(k) + r + j, Y(max(f, 0)) + r], fill=(70, 100, 160))
            d.text((X(k), (y0 + 20) * S), f"gen. {k}", font=F[20], fill=DIM, anchor="ma")
        best = [max(f) for f in allf]; med = [float(np.median(f)) for f in allf]
        kk = int(upto)
        if kk >= 1:
            d.line([(X(k), Y(best[k])) for k in range(kk + 1)], fill=(130, 220, 255), width=sc(4))
            d.line([(X(k), Y(med[k])) for k in range(kk + 1)], fill=(255, 196, 64), width=sc(4))
        d.text((W / 2 * S, 40 * S), "L'evoluzione: un algoritmo genetico sceglie le reti", font=FB[40], fill=INK, anchor="ma")
        d.text((W / 2 * S, 96 * S), "ogni punto è una rete, punteggio = compiti brevi + compiti lunghi", font=F[24], fill=DIM, anchor="ma")
        d.text((x1 * S, Y(best[kk]) - 30 * S), "la migliore", font=F[24], fill=(130, 220, 255), anchor="rs")
        d.text((x1 * S, Y(med[kk]) + 30 * S), "la rete tipica", font=F[24], fill=(255, 196, 64), anchor="rt")
        arr = np.asarray(img).astype(np.float32); arr = BG + (arr - BG) * a
        out.put(arr)


def write_audio(path, events, total):
    x = np.zeros(int(total * SR) + SR, np.float32)
    t = np.arange(int(0.12 * SR)) / SR
    snd = {"grave": np.sin(2 * np.pi * 440 * t) * np.exp(-t * 40) * 0.6 + np.sin(2 * np.pi * 220 * t) * np.exp(-t * 30) * 0.4,
           "acuto": np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 30) * 0.5 + np.sin(2 * np.pi * 2640 * t) * np.exp(-t * 45) * 0.2}
    for tt, k in events:
        i = int(tt * SR); s = snd[k] if k in snd else clip(k) * 0.9; x[i:i + len(s)] += s[:len(x) - i]
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32000).astype(np.int16).tobytes())


if __name__ == "__main__":
    D, GENS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
    tmp = OUT + ".muto.mp4"; out = Out(tmp); audio = AUDIO
    bordo = np.load(os.path.join(D, "regime_bordo.npz"))["frames"]
    lum = lambda i: lumin(bordo[i % 399], bordo[i % 399 + 1])
    title_card(out, [(70, 230, "AutCell", FB[56], INK),
                     (70, 310, "4.096 neuroni artificiali in un cubo 16 × 16 × 16,", F[34], INK),
                     (70, 355, "su un Raspberry Pi.", F[34], INK),
                     (70, 440, "Un automa cellulare nato nel 2000,", F[28], DIM),
                     (70, 478, "ripreso nel 2026 con un esperimento al giorno.", F[28], DIM)], 6.0, lum, voce="intro")
    scena_regimi(out, D, 0.6)
    scena_memoria(out, D, 0.3)
    scena_metronomo(out, D, 0.9, audio)
    scena_evoluzione(out, GENS)
    title_card(out, [(70, 200, "Cosa sa fare, finora", FB[40], INK),
                     (70, 270, "Ricordare un colore per 700 cicli in mezzo al rumore.", F[28], INK),
                     (70, 310, "Tenere un ritmo nel silenzio.", F[28], INK),
                     (70, 350, "Accumulare indizi su 800 cicli.", F[28], INK),
                     (70, 420, "Le risposte le legge un decodificatore lineare, su tratti mai visti;", F[24], DIM),
                     (70, 452, "con gli stati rimescolati si torna al caso (25%).", F[24], DIM),
                     (70, 530, "Prossimi passi: ritardi di conduzione (bRain),", F[28], (130, 220, 255)),
                     (70, 570, "imparare a stare in piedi e a cantare.", F[28], (130, 220, 255))], 8.0, lum, 1.5, voce="fine")
    out.close()
    total = out.n / FPS
    wav = OUT + ".wav"; write_audio(wav, audio, total)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", OUT], check=True)
    os.remove(tmp); os.remove(wav)
    print(f"{OUT}: {total:.1f} s, {out.n} fotogrammi", flush=True)
