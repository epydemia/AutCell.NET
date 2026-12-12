"""Strato d'uscita plastico che impara da un premio (docs/model.md §4.8, passo M6b).

Un piccolo gruppo di unità d'uscita **fuori dal cubo** legge l'attività di tutti i neuroni e la
traduce in una risposta. I suoi pesi cambiano con la regola a tre fattori nella forma della
perturbazione dei nodi (Williams 1992; Fiete e Seung 2006; Legenstein e colleghi 2010; Hoerzer e
colleghi 2014), e il cubo resta com'è (con i suoi Hebb, soglia e ritardi).

A ogni ciclo, con y l'attività del cubo:

    x  = y − ȳ                         ingresso centrato (ȳ media mobile lenta per neurone, τ_x)
    a  = W · x + ξ                     ξ ~ N(0, σ_c²) per unità se l'esplorazione è accesa, sennò 0;
                                       σ_c = σ · scala (scala data da chi chiama, default 1);
                                       lo stesso ξ resta per `hold` cicli (1: nuovo a ogni ciclo)
    e  ← (1 − 1/τ_e) · e + (ξ / σ_c²) ⊗ x   traccia di eleggibilità (stessa forma di W)

Quando arriva il neuromodulatore M (premio meno la sua media):

    W ← (1 − λ) · W + η · M · e / s      s = media mobile di |x|² nei cicli con esplorazione, così η
                                       non dipende da n e da σ; λ = `decay` (default 0)

La traccia è divisa per σ_c² ciclo per ciclo, così il passo resta quello della perturbazione dei
nodi anche quando l'esplorazione cambia ampiezza (con σ_c fisso è identico a dividere W per σ²).

**Contro la rigidità (prova 45).** Nella prova 44, dopo un'inversione della regola, una rete con
un margine grande sbaglia sempre: il premio non dipende più da ξ, il premio meno la sua media va a
0 e la regola si ferma. Due rimedi, spenti per default:
- `scala` in `step`: chi chiama può alzare l'esplorazione quando le cose vanno male ("frustrazione",
  per esempio scala = 1 + κ · max(0, −R̄)), così ξ torna confrontabile con il margine;
- `decay` λ: a ogni premio W si accorcia un poco; quando la rete ha imparato (M ≈ 0) il margine
  scende finché tornano errori rari, quindi resta dell'ordine dell'esplorazione e un cambio di
  regola viene notato. `reward(M, gate)` scala il decadimento di quel premio: la prova 46 lo
  accende solo quando il premio è prevedibile (|R̄| alto), cioè quando la regola non impara più.

**Due scale di tempo (prova 47).** Un decadimento abbastanza rapido da sbloccare un'inversione
distrugge anche i pesi grandi, costruiti in centinaia di prove, che servono a leggere una traccia
debole (prova 46). Per questo i pesi possono essere la somma di due parti, W_tot = W + W_lento
(Hinton e Plaut 1987; Benna e Fusi 2016):
- W, la parte **rapida**: impara con η e decade con λ · gate, come prima;
- W_lento, la parte **lenta**: impara con η_lento = `rate_lento` (default 0, parte spenta) e decade
  solo con λ · `gate_lento` (default 0, mai);
- `consolida` c in `reward`: sposta una frazione c della parte rapida nella lenta,
  W_lento += c·W, W −= c·W. W_tot non cambia: quello che era rapido diventa stabile.
Con i default (rate_lento 0, gate_lento 0, consolida 0) W_lento resta 0 e tutto è come prima.

**Ingresso normalizzato per neurone (prova 52, `normalizza`).** Con due stimoli in fila (prova 50)
gli stati del cubo nella decisione sono dominati dallo stimolo presente: i neuroni che lo ricevono
cambiano molto, quelli che portano la traccia del primo stimolo poco. Le correzioni di W sono
proporzionali a x, quindi quasi tutte vanno lungo la direzione dominante e le direzioni deboli
(il primo stimolo, l'interazione dei due) vengono trovate troppo lentamente. Con `normalizza`
ogni componente di x è divisa per la sua deviazione standard mobile:

    v  ← v + (x² − v) / τ_x            varianza mobile per neurone (stessa τ_x della media)
    x  ← x / √(v + ε)                  ε = 10⁻⁴

così ogni neurone pesa per quanto varia rispetto a sé stesso, non in assoluto (un adattamento
locale, come il guadagno dei neuroni sensoriali). Spento per default: tutto identico a prima.

Non c'è un termine costante: l'ingresso è centrato, e un termine costante imparato con passi grandi
quanto quelli di W va alla deriva più in fretta di W e decide da solo (provato il 10 dicembre).
`hold` serve quando la decisione è la somma di più cicli: con ξ nuovo a ogni ciclo l'esplorazione
sulla decisione si riduce di √hold e, se la rete sbaglia sempre allo stesso modo, il premio meno la
sua media va a 0 e l'apprendimento si ferma.

Perché fuori dal cubo e perché così (prova 40): dentro il cubo la regola ha poca leva, Hebb con
l'oblio cancella quello che scrive, e i passi casuali portano i pesi allo zero assorbente. Qui i
pesi possono avere qualunque segno, nessun'altra legge li tocca, e la varianza della perturbazione
dei nodi cresce con il numero di unità perturbate (2–10), non con quello delle sinapsi.
"""

from __future__ import annotations

import numpy as np


class RewardOutput:
    """Unità d'uscita lineari con pesi plastici a tre fattori (perturbazione dei nodi)."""

    def __init__(self, n_in: int, n_out: int, *, rate: float = 0.05, sigma: float = 0.5,
                 tau_e: float = 10.0, tau_x: float = 1000.0, hold: int = 1, decay: float = 0.0,
                 rate_lento: float = 0.0, normalizza: bool = False, seed: int = 0):
        if n_in <= 0 or n_out <= 0:
            raise ValueError("n_in e n_out devono essere positivi")
        if sigma <= 0 or tau_e < 1 or tau_x < 1 or hold < 1:
            raise ValueError("sigma > 0, tau_e ≥ 1, tau_x ≥ 1, hold ≥ 1")
        if not 0.0 <= decay < 1.0:
            raise ValueError("0 ≤ decay < 1")
        if rate_lento < 0:
            raise ValueError("rate_lento ≥ 0")
        self.decay = float(decay)
        self.normalizza = bool(normalizza)
        self.v: np.ndarray | None = None   # varianza mobile per neurone (solo con normalizza)
        self.rate_lento = float(rate_lento)
        self._sc = 1.0                     # σ_c / σ del ξ in uso
        self.hold = int(hold)
        self._k = 0                        # cicli con esplorazione dall'ultimo reset_trace
        self._xi = np.zeros(n_out)
        self.n_in, self.n_out = n_in, n_out
        self.rate, self.sigma, self.tau_e, self.tau_x = float(rate), float(sigma), float(tau_e), float(tau_x)
        self.W = np.zeros((n_out, n_in))            # parte rapida (l'unica, se W_lento resta 0)
        self.W_lento = np.zeros((n_out, n_in))      # parte lenta (prova 47)
        self.e = np.zeros((n_out, n_in))
        self.xbar: np.ndarray | None = None
        self.s = None                      # media mobile di |x|²
        self.rng = np.random.default_rng(seed)
        self.a = np.zeros(n_out)

    def step(self, y: np.ndarray, explore: bool = True, scala: float = 1.0) -> np.ndarray:
        """Legge l'attività del cubo (qualunque forma, n_in valori) e restituisce le uscite a.

        `scala` moltiplica σ per il ξ estratto a questo ciclo (vale fino al prossimo ξ nuovo)."""
        y = np.asarray(y, dtype=float).reshape(-1)
        if self.xbar is None:
            self.xbar = y.copy()
        x = y - self.xbar
        self.xbar += (y - self.xbar) / self.tau_x
        if self.normalizza:
            self.v = x * x if self.v is None else self.v + (x * x - self.v) / self.tau_x
            x = x / np.sqrt(self.v + 1e-4)
        if explore:                        # |x|² solo nei cicli che scrivono nella traccia
            q = float(x @ x)
            self.s = q if self.s is None else self.s + (q - self.s) / self.tau_x
        if explore:
            if self._k % self.hold == 0:
                if scala <= 0:
                    raise ValueError("scala > 0")
                self._sc = float(scala)
                self._xi = self.rng.normal(0.0, self.sigma * self._sc, self.n_out)
            self._k += 1
            xi = self._xi
        else:
            xi = np.zeros(self.n_out)
        self.a = (self.W + self.W_lento) @ x + xi if self.W_lento.any() else self.W @ x + xi
        self.e *= 1.0 - 1.0 / self.tau_e
        if explore:
            self.e += np.outer(xi / (self.sigma * self._sc) ** 2, x)
        return self.a

    def reward(self, M: float, gate: float = 1.0, gate_lento: float = 0.0, consolida: float = 0.0) -> None:
        """Applica il neuromodulatore M ai pesi (una volta per premio).

        `gate` (0–1) moltiplica il decadimento della parte rapida in questo premio: chi chiama può
        decadere solo quando il premio è prevedibile (prova 46), default 1 = sempre. `gate_lento`
        fa lo stesso per la parte lenta (default 0 = mai). `consolida` (0–1) sposta quella frazione
        della parte rapida nella lenta prima del decadimento (prova 47)."""
        if not 0.0 <= consolida <= 1.0:
            raise ValueError("0 ≤ consolida ≤ 1")
        if consolida:
            d = consolida * self.W
            self.W_lento += d; self.W -= d
        if self.decay and gate:
            self.W *= 1.0 - self.decay * float(gate)
        if self.decay and gate_lento:
            self.W_lento *= 1.0 - self.decay * float(gate_lento)
        if M == 0.0:
            return
        g = M * self.e / max(self.s or 0.0, 1e-12)
        self.W += self.rate * g
        if self.rate_lento:
            self.W_lento += self.rate_lento * g

    def reset_trace(self) -> None:
        self.e[:] = 0.0
        self._k = 0


class Espansione:
    """Strato di espansione fisso fra il cubo e lo strato d'uscita (prova 53, model.md §4.8).

    Una lettura lineare degli stati del cubo non trova lo XOR di due stimoli (prova 52): nella
    media l'interazione non ha una direzione propria, e un iperpiano separa al più 3 sequenze su 4.
    Qui, come le cellule dei granuli del cervelletto (Marr 1969; Albus 1971; Litwin-Kumar e
    colleghi 2017), ogni unità di espansione somma pochi neuroni del cubo presi a caso, con segni
    casuali, e si accende solo sopra una soglia: un'unità che pesa sia la traccia del primo stimolo
    sia lo stimolo presente supera la soglia solo quando ci sono tutti e due, e diventa una
    direzione propria per la loro combinazione.

    A ogni ciclo, con y l'attività del cubo (n_in valori):

        z  = (y − ȳ) / √(v + ε)            ingresso centrato e normalizzato per neurone (τ, ε 10⁻⁴)
        u  = P · z                          P fissa, n_exp × n_in, `fan_in` ingressi per riga,
                                            pesi ±1/√fan_in con segno casuale
        h  = max(u − θ, 0)                  uscita rettificata
        θ ← θ + η_θ · (1[u > θ] − f)        soglia per unità: resta accesa una frazione f dei cicli

    La soglia è omeostatica e locale (come la soglia adattiva dei neuroni del cubo, §4.2): ogni
    unità conosce solo la sua attività. Non impara nient'altro: P resta fissa.
    """

    def __init__(self, n_in: int, n_exp: int, *, fan_in: int = 32, frazione: float = 0.1,
                 tau: float = 1000.0, eta_soglia: float = 0.01, seed: int = 0):
        if n_in <= 0 or n_exp <= 0 or not 1 <= fan_in <= n_in:
            raise ValueError("n_in, n_exp > 0 e 1 ≤ fan_in ≤ n_in")
        if not 0.0 < frazione < 1.0 or tau < 1 or eta_soglia <= 0:
            raise ValueError("0 < frazione < 1, tau ≥ 1, eta_soglia > 0")
        from scipy import sparse
        rng = np.random.default_rng(seed)
        cols = np.stack([rng.choice(n_in, fan_in, replace=False) for _ in range(n_exp)]).reshape(-1)
        vals = rng.choice((-1.0, 1.0), n_exp * fan_in) / np.sqrt(fan_in)
        rows = np.repeat(np.arange(n_exp), fan_in)
        self.P = sparse.csr_matrix((vals, (rows, cols)), shape=(n_exp, n_in))
        self.n_in, self.n_exp, self.fan_in = n_in, n_exp, fan_in
        self.frazione, self.tau, self.eta = float(frazione), float(tau), float(eta_soglia)
        from statistics import NormalDist
        self.theta = np.full(n_exp, NormalDist().inv_cdf(1.0 - frazione))   # giusta se u ~ N(0, 1)
        self.ybar: np.ndarray | None = None
        self.v: np.ndarray | None = None

    def step(self, y: np.ndarray) -> np.ndarray:
        y = np.asarray(y, dtype=float).reshape(-1)
        if self.ybar is None:
            self.ybar = y.copy(); self.v = np.full(self.n_in, 0.01)
        x = y - self.ybar
        self.ybar += x / self.tau
        self.v += (x * x - self.v) / self.tau
        u = self.P @ (x / np.sqrt(self.v + 1e-4))
        on = u > self.theta
        h = np.where(on, u - self.theta, 0.0)
        self.theta += self.eta * (on - self.frazione)
        return h
