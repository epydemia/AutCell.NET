"""AutCell: automa cellulare 3D di neuroni con sinapsi plastiche.

Implementazione di riferimento in NumPy del modello descritto in docs/model.md.
"""

from .config import Config, ConfigError
from .simulation import Simulation
from .topology import Topology

__version__ = "0.1.0"
__all__ = ["Config", "ConfigError", "Simulation", "Topology", "__version__"]
