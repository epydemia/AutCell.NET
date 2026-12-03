import pytest

from autcell import Config


@pytest.fixture
def small_config():
    """Rete piccola e veloce per i test."""
    return Config.from_dict(
        {
            "grid": {"shape": [5, 6, 7], "levels": 1},
            "init": {"seed": 3},
            "run": {"steps": 20, "histogram_every": 5, "electrodes": [[0, 0, 0], [2, 3, 4]],
                    "record_electrode_weights": True},
        }
    )
