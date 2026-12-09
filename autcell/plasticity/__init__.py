"""Leggi di plasticità sinaptica (docs/model.md §4)."""

from . import hebb, kandel, normalize, retro, temporal, three_factor
from .apply import apply_delta

__all__ = ["hebb", "kandel", "normalize", "retro", "temporal", "three_factor", "apply_delta"]
