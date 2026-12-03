import pytest

from autcell import Config, ConfigError


def test_defaults_are_valid():
    Config().validate()


def test_ratio_sets_inhibitory_fraction():
    c = Config.from_dict({"init": {"excitatory_inhibitory": [7, 6]}})
    assert c.init.inhibitory_fraction == pytest.approx(6 / 13)


@pytest.mark.parametrize(
    "data",
    [
        {"grid": {"shape": [4, 4]}},
        {"grid": {"levels": 0}},
        {"grid": {"boundary": "mirror"}},
        {"grid": {"unknown": 1}},
        {"neuron": {"mode": "x"}},
        {"neuron": {"refractory": 0.5}},
        {"neuron": {"membrane_alpha": 0.0}},
        {"neuron": {"membrane_alpha": 1.5}},
        {"plasticity": {"retro": {"decay": 1.0}}},
        {"plasticity": {"hebb": {"enabled": 1}}},
        {"run": {"steps": "10"}},
        {"run": {"electrodes": [[99, 0, 0]]}},
    ],
)
def test_invalid_configs(data):
    with pytest.raises(ConfigError):
        Config.from_dict(data)


def test_round_trip_dict():
    c = Config.from_dict({"grid": {"shape": [3, 4, 5]}, "run": {"electrodes": [[1, 2, 3]]}})
    c2 = Config.from_dict(c.to_dict())
    assert c2 == c
