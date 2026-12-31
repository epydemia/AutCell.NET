"""Configurazione della simulazione: dataclass validate, caricate da TOML.

Vedi docs/model.md §8 per il significato dei parametri e la corrispondenza con
le variabili dell'originale QuickBASIC.
"""

from __future__ import annotations

import dataclasses
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Configurazione non valida."""


@dataclass
class GridConfig:
    shape: tuple[int, int, int] = (32, 32, 32)
    levels: int = 1
    boundary: str = "periodic"
    # Ritardi assonali (docs/model.md §2): "level" = un ciclo per livello (l'originale);
    # "unit" = un ciclo per tutte le sinapsi, per confrontare a parità di intorno.
    delays: str = "level"
    # Connessioni lontane (docs/model.md §1.1): ``long_range`` sinapsi in più per neurone,
    # da presinaptici a distanza di Chebyshev ``long_min``–``long_max``, con gli stessi
    # offset per tutti i neuroni (scelti a caso con ``long_seed``). Ritardo = distanza
    # ("distance") oppure 1 ("unit", controllo). 0 = nessuna, come l'originale.
    long_range: int = 0
    long_min: int = 4
    long_max: int = 7
    long_delays: str = "distance"
    long_seed: int = 0
    # "shared": gli stessi offset lontani per tutti i neuroni (l'originale delle prove 26–37);
    # "per_neuron": ogni neurone ha i suoi, estratti con probabilità ∝ exp(−distanza / long_lambda)
    # (long_lambda = 0: uniforme nell'intervallo di distanze). docs/model.md §1.1.
    long_mode: str = "shared"
    long_lambda: float = 0.0
    # Ritardi eterogenei (docs/model.md §2): ogni sinapsi di ogni neurone ha ritardo
    # = ritardo di base + un intero a caso in [0, delay_jitter] (fisso, da ``delay_seed``).
    # 0 = nessuna variazione, come l'originale.
    delay_jitter: int = 0
    delay_seed: int = 0

    def validate(self) -> None:
        if len(self.shape) != 3 or any(int(n) < 1 for n in self.shape):
            raise ConfigError("grid.shape deve essere una lista di 3 interi >= 1")
        self.shape = tuple(int(n) for n in self.shape)
        if self.levels < 1:
            raise ConfigError("grid.levels deve essere >= 1")
        if self.boundary not in ("periodic", "open"):
            raise ConfigError("grid.boundary deve essere 'periodic' o 'open'")
        if self.delays not in ("level", "unit"):
            raise ConfigError("grid.delays deve essere 'level' o 'unit'")
        if self.delay_jitter < 0:
            raise ConfigError("grid.delay_jitter deve essere >= 0")
        if self.long_range < 0:
            raise ConfigError("grid.long_range deve essere >= 0")
        if self.long_range > 0:
            if not self.levels < self.long_min <= self.long_max:
                raise ConfigError("grid.long_min deve essere > grid.levels e <= grid.long_max")
            lim = min(self.shape) / 2 if self.boundary == "periodic" else min(self.shape)
            if self.long_max >= lim:
                raise ConfigError(f"grid.long_max deve essere < {lim:g} (metà del lato con bordi periodici)")
            if self.long_delays not in ("distance", "unit"):
                raise ConfigError("grid.long_delays deve essere 'distance' o 'unit'")
        if self.long_mode not in ("shared", "per_neuron"):
            raise ConfigError("grid.long_mode deve essere 'shared' o 'per_neuron'")
        if self.long_lambda < 0:
            raise ConfigError("grid.long_lambda deve essere >= 0 (0 = uniforme)")


@dataclass
class InitConfig:
    seed: int = 0
    weight_mean: float = 0.5
    weight_spread: float = 0.5
    inhibitory_fraction: float = 6 / 13
    excitatory_inhibitory: tuple[float, float] | None = None
    sign_mode: str = "neuron"
    theta0: float = 0.1

    def validate(self) -> None:
        if self.excitatory_inhibitory is not None:
            ec, inh = (float(v) for v in self.excitatory_inhibitory)
            if ec < 0 or inh < 0 or ec + inh <= 0:
                raise ConfigError("init.excitatory_inhibitory deve contenere due valori >= 0 non entrambi nulli")
            self.excitatory_inhibitory = (ec, inh)
            self.inhibitory_fraction = inh / (ec + inh)
        if not 0.0 <= self.inhibitory_fraction <= 1.0:
            raise ConfigError("init.inhibitory_fraction deve essere in [0, 1]")
        if not 0.0 <= self.weight_mean <= 1.0:
            raise ConfigError("init.weight_mean deve essere in [0, 1]")
        if not 0.0 <= self.weight_spread <= 1.0:
            raise ConfigError("init.weight_spread deve essere in [0, 1]")
        if self.sign_mode not in ("neuron", "synapse"):
            raise ConfigError("init.sign_mode deve essere 'neuron' o 'synapse'")
        if self.theta0 < 0:
            raise ConfigError("init.theta0 deve essere >= 0")


@dataclass
class NeuronConfig:
    mode: str = "amplitude"
    gain: float = 6.0
    slope: float = 2.5
    refractory: float = 3.0
    threshold_rule: str = "multiplicative"
    spike_level: float = 0.9
    theta_min: float = 1e-3
    threshold_step: float = 0.1
    # Soglia moltiplicativa: velocità η dell'integratore (1 = originale) e perdita λ verso
    # init.theta0 in scala logaritmica (0 = nessuna perdita; la soglia dimentica in ~1/λ cicli).
    threshold_rate: float = 1.0
    threshold_leak: float = 0.0
    fm_active_level: float = 0.1
    membrane_alpha: float = 1.0
    # α eterogeneo: se 0 < membrane_alpha_min < membrane_alpha, ogni neurone ha un suo α
    # estratto log-uniforme in [membrane_alpha_min, membrane_alpha] (costanti di tempo
    # 1/α distribuite su più scale). 0 = tutti i neuroni con membrane_alpha.
    membrane_alpha_min: float = 0.0
    # Rumore di fondo intrinseco (docs/model.md §3.6): un termine σ_n · ξ(i, t) indipendente per
    # neurone e per ciclo, sommato a net. "gauss": ξ gaussiano standard; "poisson": impulsi di
    # ampiezza noise_sigma con probabilità noise_rate per ciclo. noise_sigma = 0 (default) = spento.
    # Generatore a contatore (hash di init.seed, t, i): stessi numeri su tutti i backend.
    noise: str = "gauss"
    noise_sigma: float = 0.0
    noise_rate: float = 0.0

    @property
    def has_noise(self) -> bool:
        return self.noise_sigma > 0.0 and (self.noise == "gauss" or self.noise_rate > 0.0)

    @property
    def heterogeneous_alpha(self) -> bool:
        return 0.0 < self.membrane_alpha_min < self.membrane_alpha

    @property
    def has_membrane(self) -> bool:
        """Vero se almeno un neurone ha α < 1 (serve il potenziale V nello stato)."""
        return self.membrane_alpha < 1.0 or self.heterogeneous_alpha

    def validate(self) -> None:
        if self.mode not in ("amplitude", "frequency"):
            raise ConfigError("neuron.mode deve essere 'amplitude' o 'frequency'")
        if self.slope <= 0:
            raise ConfigError("neuron.slope deve essere > 0")
        if self.refractory < 1:
            raise ConfigError("neuron.refractory deve essere >= 1")
        if self.threshold_rule not in ("multiplicative", "additive"):
            raise ConfigError("neuron.threshold_rule deve essere 'multiplicative' o 'additive'")
        if self.spike_level <= 0:
            raise ConfigError("neuron.spike_level deve essere > 0")
        if self.theta_min < 0:
            raise ConfigError("neuron.theta_min deve essere >= 0")
        if self.threshold_rate <= 0:
            raise ConfigError("neuron.threshold_rate deve essere > 0")
        if not 0 <= self.threshold_leak < 1:
            raise ConfigError("neuron.threshold_leak deve essere in [0, 1)")
        if self.threshold_rule != "multiplicative" and (self.threshold_rate != 1.0 or self.threshold_leak != 0.0):
            raise ConfigError("neuron.threshold_rate e threshold_leak valgono solo con threshold_rule = 'multiplicative'")
        if not 0 < self.membrane_alpha <= 1:
            raise ConfigError("neuron.membrane_alpha deve essere in (0, 1] (1 = membrana senza memoria)")
        if not 0 <= self.membrane_alpha_min <= self.membrane_alpha:
            raise ConfigError("neuron.membrane_alpha_min deve essere in [0, membrane_alpha] (0 = α uguale per tutti)")
        if self.noise not in ("gauss", "poisson"):
            raise ConfigError("neuron.noise deve essere 'gauss' o 'poisson'")
        if self.noise_sigma < 0:
            raise ConfigError("neuron.noise_sigma deve essere >= 0 (0 = nessun rumore)")
        if not 0 <= self.noise_rate <= 1:
            raise ConfigError("neuron.noise_rate deve essere in [0, 1] (probabilità per ciclo)")


@dataclass
class ApoptosisConfig:
    cycles: int = 50
    net_level: float = 1.0
    theta_level: float = 0.02

    def validate(self) -> None:
        if self.cycles < 0:
            raise ConfigError("apoptosis.cycles deve essere >= 0 (0 = disattivata)")


@dataclass
class HebbConfig:
    enabled: bool = True
    rate: float = 0.01
    forget: float = 0.5
    every: int = 1


@dataclass
class KandelConfig:
    enabled: bool = False
    rate: float = 0.01
    every: int = 1


@dataclass
class RetroConfig:
    enabled: bool = False
    decay: float = 1.2
    rate: float = 0.001
    every: int = 1


@dataclass
class ThreeFactorConfig:
    """Hebb a tre fattori (docs/model.md §4.6): traccia per sinapsi × neuromodulatore globale."""
    enabled: bool = False
    rate: float = 0.01
    tau_e: float = 20.0
    tau_y: float = 50.0
    trace: str = "cubic"


@dataclass
class TemporalConfig:
    """Hebb temporale, asimmetrico nel tempo (docs/model.md §4.7)."""
    enabled: bool = False
    rate: float = 0.01


@dataclass
class NormalizeConfig:
    """Normalizzazione omeostatica delle afferenze (docs/model.md §4.5); target 0 = automatico."""
    enabled: bool = False
    every: int = 1
    target_e: float = 0.0
    target_i: float = 0.0


@dataclass
class SynapseConfig:
    """Plasticità a breve termine di Tsodyks e Markram (docs/model.md §4.4).

    Per neurone presinaptico: facilitazione u (calcio residuo) e risorse x (depressione). Il
    segnale trasmesso è y·u·x/U, quindi a riposo (u = U, x = 1) vale y come senza STP. Tempi
    in cicli. stp = false (default): nessun effetto, simulazione identica bit per bit.
    """
    stp: bool = False
    U: float = 0.2
    tau_f: float = 150.0
    tau_d: float = 20.0
    # sinapsi lente "NMDA" (docs/model.md §3.7): componente lenta dell'ingresso eccitatorio,
    # aperta dal potenziale del postsinaptico. nmda = false (default): nessun effetto.
    nmda: bool = False
    nmda_fraction: float = 0.2
    nmda_alpha: float = 0.05
    # Rall semplificato (docs/model.md §3.8, idea di Francesco Biancheri): ogni sinapsi sta su un
    # ramo dendritico di generazione g = 1…rall_generations, estratta a caso con probabilità ∝ 2^g
    # (i rami raddoppiano a ogni generazione); peso efficace w · rall_base^(−g), riscalato perché
    # la media attesa dei fattori sia 1. rall_base = 1 (default): nessun effetto, bit per bit.
    rall_base: float = 1.0
    rall_generations: int = 3
    rall_seed: int = 0

    def validate(self) -> None:
        if self.rall_base < 1 or self.rall_generations < 1:
            raise ConfigError("synapse.rall_base deve essere >= 1 e synapse.rall_generations >= 1")
        if self.nmda_fraction < 0 or not 0 < self.nmda_alpha <= 1:
            raise ConfigError("synapse.nmda_fraction deve essere >= 0 e synapse.nmda_alpha in (0, 1]")
        if not 0 < self.U <= 1:
            raise ConfigError("synapse.U deve essere in (0, 1]")
        if self.tau_f < 1 or self.tau_d < 1:
            raise ConfigError("synapse.tau_f e synapse.tau_d devono essere >= 1 (cicli)")


@dataclass
class PlasticityConfig:
    w_max: float = 1.0
    preserve_sign: bool = True
    hebb: HebbConfig = field(default_factory=HebbConfig)
    kandel: KandelConfig = field(default_factory=KandelConfig)
    retro: RetroConfig = field(default_factory=RetroConfig)
    normalize: NormalizeConfig = field(default_factory=NormalizeConfig)
    three_factor: ThreeFactorConfig = field(default_factory=ThreeFactorConfig)
    temporal: TemporalConfig = field(default_factory=TemporalConfig)

    def validate(self) -> None:
        if self.temporal.rate < 0:
            raise ConfigError("plasticity.temporal.rate deve essere >= 0")
        tf = self.three_factor
        if tf.rate < 0 or tf.tau_e < 1 or tf.tau_y < 1:
            raise ConfigError("plasticity.three_factor: rate >= 0, tau_e e tau_y >= 1")
        if tf.trace not in ("cubic", "linear", "noise"):
            raise ConfigError("plasticity.three_factor.trace deve essere 'cubic', 'linear' o 'noise'")
        if self.normalize.every < 1:
            raise ConfigError("plasticity.normalize.every deve essere >= 1")
        if self.normalize.target_e < 0 or self.normalize.target_i < 0:
            raise ConfigError("plasticity.normalize.target_e e target_i devono essere >= 0 (0 = automatico)")
        if self.w_max <= 0:
            raise ConfigError("plasticity.w_max deve essere > 0")
        for name in ("hebb", "kandel", "retro"):
            rule = getattr(self, name)
            if rule.every < 1:
                raise ConfigError(f"plasticity.{name}.every deve essere >= 1")
            if rule.rate < 0:
                raise ConfigError(f"plasticity.{name}.rate deve essere >= 0")
        if self.hebb.forget < 0:
            raise ConfigError("plasticity.hebb.forget deve essere >= 0")
        if self.retro.decay <= 1:
            raise ConfigError("plasticity.retro.decay deve essere > 1")


@dataclass
class PopulationConfig:
    """Un tipo di neurone (docs/model.md §5.1): una regione del cubo con parametri propri.

    I parametri lasciati a None ereditano quelli di [neuron], [init] e [grid]; i neuroni fuori
    da tutte le popolazioni sono la popolazione "di base" della configurazione.
    """
    name: str = ""
    # "slab": piani [start, stop) (frazioni del lato) lungo ``axis``; "random": ``fraction`` dei
    # neuroni a caso (disgiunti dalle popolazioni casuali precedenti); "gradient": tutti i
    # neuroni, con i parametri che vanno da quelli di base (coordinata 0) a questi (ultima
    # coordinata) lungo ``axis``.
    region: str = "slab"
    axis: int = 0
    start: float = 0.0
    stop: float = 0.5
    fraction: float = 0.5
    # "mixed": segni a caso con inhibitory_fraction; "excitatory" / "inhibitory": tutto il tipo
    sign: str = "mixed"
    gain: float | None = None
    threshold_rate: float | None = None
    membrane_alpha: float | None = None
    membrane_alpha_min: float | None = None
    inhibitory_fraction: float | None = None
    long_range: int | None = None
    # plasticità a breve termine delle sinapsi in uscita da questi neuroni (§4.4)
    stp_U: float | None = None
    stp_tau_f: float | None = None
    stp_tau_d: float | None = None
    # ampiezza della corrente esterna (Simulation.ext) su questi neuroni: un numero, oppure
    # "gain" = gain / neuron.gain (corrente proporzionale al guadagno, come nelle prove 31–37)
    input_scale: float | str | None = None

    def validate(self, grid: "GridConfig", i: int) -> None:
        w = f"populations[{i}]"
        if self.region not in ("slab", "random", "gradient"):
            raise ConfigError(f"{w}.region deve essere 'slab', 'random' o 'gradient'")
        if self.axis not in (0, 1, 2):
            raise ConfigError(f"{w}.axis deve essere 0, 1 o 2")
        if self.region == "slab" and not 0.0 <= self.start < self.stop <= 1.0:
            raise ConfigError(f"{w}: serve 0 <= start < stop <= 1")
        if self.region == "random" and not 0.0 < self.fraction <= 1.0:
            raise ConfigError(f"{w}.fraction deve essere in (0, 1]")
        if self.sign not in ("mixed", "excitatory", "inhibitory"):
            raise ConfigError(f"{w}.sign deve essere 'mixed', 'excitatory' o 'inhibitory'")
        if self.sign != "mixed" and self.inhibitory_fraction is not None:
            raise ConfigError(f"{w}: inhibitory_fraction vale solo con sign = 'mixed'")
        if self.stp_U is not None and not 0 < self.stp_U <= 1:
            raise ConfigError(f"{w}.stp_U deve essere in (0, 1]")
        for k in ("stp_tau_f", "stp_tau_d"):
            if getattr(self, k) is not None and getattr(self, k) < 1:
                raise ConfigError(f"{w}.{k} deve essere >= 1")
        for k in ("gain", "threshold_rate", "membrane_alpha", "membrane_alpha_min", "inhibitory_fraction",
                  "stp_U", "stp_tau_f", "stp_tau_d"):
            v = getattr(self, k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
                raise ConfigError(f"{w}.{k} deve essere un numero")
        if self.gain is not None and self.gain <= 0:
            raise ConfigError(f"{w}.gain deve essere > 0")
        if self.threshold_rate is not None and self.threshold_rate <= 0:
            raise ConfigError(f"{w}.threshold_rate deve essere > 0")
        if self.membrane_alpha is not None and not 0 < self.membrane_alpha <= 1:
            raise ConfigError(f"{w}.membrane_alpha deve essere in (0, 1]")
        if self.membrane_alpha_min is not None:
            if self.membrane_alpha is None:
                raise ConfigError(f"{w}.membrane_alpha_min richiede membrane_alpha")
            if not 0 <= self.membrane_alpha_min <= self.membrane_alpha:
                raise ConfigError(f"{w}.membrane_alpha_min deve essere in [0, membrane_alpha]")
        if self.inhibitory_fraction is not None and not 0 <= self.inhibitory_fraction <= 1:
            raise ConfigError(f"{w}.inhibitory_fraction deve essere in [0, 1]")
        if self.long_range is not None:
            if isinstance(self.long_range, bool) or not isinstance(self.long_range, int):
                raise ConfigError(f"{w}.long_range deve essere un intero")
            if not 0 <= self.long_range <= grid.long_range:
                raise ConfigError(f"{w}.long_range deve essere in [0, grid.long_range]")
        s = self.input_scale
        if s is not None and s != "gain" and (isinstance(s, bool) or not isinstance(s, (int, float)) or s < 0):
            raise ConfigError(f"{w}.input_scale deve essere un numero >= 0 o 'gain'")


@dataclass
class RunConfig:
    steps: int = 1000
    histogram_every: int = 100
    checkpoint_every_s: float = 600.0
    electrodes: list[tuple[int, int, int]] = field(default_factory=list)
    record_electrode_weights: bool = False
    weight_stats_every: int = 1
    backend: str = "numpy"

    def validate(self, shape: tuple[int, int, int]) -> None:
        if self.steps < 0:
            raise ConfigError("run.steps deve essere >= 0")
        if self.histogram_every < 0:
            raise ConfigError("run.histogram_every deve essere >= 0 (0 = mai)")
        if self.weight_stats_every < 1:
            raise ConfigError("run.weight_stats_every deve essere >= 1")
        if self.backend not in ("numpy", "numba", "mlx"):
            raise ConfigError("run.backend deve essere 'numpy', 'numba' o 'mlx'")
        electrodes = []
        for e in self.electrodes:
            if len(e) != 3:
                raise ConfigError("ogni elettrodo deve essere [i, j, k]")
            e = tuple(int(v) for v in e)
            if any(not 0 <= v < n for v, n in zip(e, shape)):
                raise ConfigError(f"elettrodo {list(e)} fuori dalla griglia {list(shape)}")
            electrodes.append(e)
        self.electrodes = electrodes


@dataclass
class Config:
    grid: GridConfig = field(default_factory=GridConfig)
    init: InitConfig = field(default_factory=InitConfig)
    neuron: NeuronConfig = field(default_factory=NeuronConfig)
    apoptosis: ApoptosisConfig = field(default_factory=ApoptosisConfig)
    plasticity: PlasticityConfig = field(default_factory=PlasticityConfig)
    synapse: SynapseConfig = field(default_factory=SynapseConfig)
    run: RunConfig = field(default_factory=RunConfig)
    # tipi di neurone (docs/model.md §5.1); lista vuota = una sola popolazione, come sempre
    populations: list[PopulationConfig] = field(default_factory=list)

    def validate(self) -> "Config":
        self.grid.validate()
        self.init.validate()
        self.neuron.validate()
        if self.neuron.threshold_leak > 0 and self.init.theta0 <= 0:
            raise ConfigError("neuron.threshold_leak > 0 richiede init.theta0 > 0 (la perdita tira log θ verso log θ0)")
        self.apoptosis.validate()
        self.plasticity.validate()
        self.synapse.validate()
        if self.grid.long_range > 0 and self.plasticity.kandel.enabled:
            raise ConfigError("grid.long_range non è compatibile con la legge di Kandel (usa le sinapsi opposte)")
        if self.plasticity.three_factor.enabled and self.plasticity.three_factor.trace == "noise" \
                and not self.neuron.has_noise:
            raise ConfigError("plasticity.three_factor.trace = 'noise' richiede il rumore intrinseco (neuron.noise_sigma > 0)")
        self.run.validate(self.grid.shape)
        self.populations = [p if isinstance(p, PopulationConfig) else _build(PopulationConfig, p, f"populations[{i}]")
                            for i, p in enumerate(self.populations)]
        for i, p in enumerate(self.populations):
            p.validate(self.grid, i)
            if not self.synapse.stp and any(x is not None for x in (p.stp_U, p.stp_tau_f, p.stp_tau_d)):
                raise ConfigError(f"populations[{i}].stp_* richiede synapse.stp = true")
            if p.threshold_rate is not None and self.neuron.threshold_rule != "multiplicative":
                raise ConfigError(f"populations[{i}].threshold_rate vale solo con threshold_rule = 'multiplicative'")
        if self.populations and self.init.sign_mode != "neuron":
            raise ConfigError("le popolazioni richiedono init.sign_mode = 'neuron' (segno per neurone, Dale)")
        if sum(p.region == "gradient" for p in self.populations) > 1:
            raise ConfigError("al massimo una popolazione 'gradient'")
        return self

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Config":
        return _build(cls, data, "").validate()

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        with open(path, "rb") as f:
            return cls.from_dict(tomllib.load(f))


def _build(cls, data: dict[str, Any], prefix: str):
    """Costruisce ricorsivamente una dataclass, rifiutando chiavi sconosciute."""
    if not isinstance(data, dict):
        raise ConfigError(f"la sezione '{prefix or 'radice'}' deve essere una tabella")
    fields = {f.name: f for f in dataclasses.fields(cls)}
    unknown = set(data) - set(fields)
    if unknown:
        where = prefix or "radice"
        raise ConfigError(f"parametri sconosciuti in '{where}': {', '.join(sorted(unknown))}")
    kwargs = {}
    for name, value in data.items():
        f = fields[name]
        default = f.default_factory() if f.default_factory is not dataclasses.MISSING else f.default
        if name == "populations":
            if not isinstance(value, list):
                raise ConfigError("populations deve essere una lista di tabelle ([[populations]])")
            kwargs[name] = [_build(PopulationConfig, p, f"populations[{i}]") for i, p in enumerate(value)]
        elif dataclasses.is_dataclass(default):
            kwargs[name] = _build(type(default), value, f"{prefix}.{name}".lstrip("."))
        elif isinstance(default, bool):
            if not isinstance(value, bool):
                raise ConfigError(f"{prefix}.{name} deve essere true o false")
            kwargs[name] = value
        elif isinstance(default, int) and not isinstance(default, bool):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ConfigError(f"{prefix}.{name} deve essere un intero")
            kwargs[name] = value
        elif isinstance(default, float):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ConfigError(f"{prefix}.{name} deve essere un numero")
            kwargs[name] = float(value)
        else:
            kwargs[name] = value
    return cls(**kwargs)
