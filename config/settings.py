"""
Configuration and default settings for the ABM simulation.
"""

from dataclasses import dataclass
from typing import Dict


@dataclass
class SimulationConfig:
    """Core simulation parameters"""
    grid_size: int = 50
    num_agents: int = 100
    num_homes: int = 20
    max_hours: int = 72
    delay: float = 0.5


@dataclass
class EpidemicConfig:
    """Epidemic-specific parameters"""
    enabled: bool = True
    initial_infected: int = 3
    base_transmission_rate: float = 0.20
    mask_effectiveness: Dict[int, float] = None
    incubation_period: int = 48  # hours
    infectious_period: int = 168  # 7 days in hours
    mortality_rate: float = 0.02
    
    def __post_init__(self):
        if self.mask_effectiveness is None:
            self.mask_effectiveness = {
                0: 1.0,    # No masks: full transmission rate
                1: 0.5,    # One person wearing mask: 50% reduction
                2: 0.25    # Both wearing masks: 75% reduction
            }


@dataclass
class VisualizationConfig:
    """Display and rendering parameters"""
    use_colors: bool = True
    legend_style: str = "detailed"  # "simple" or "detailed"
    show_progress: bool = True
    

# Default configurations
DEFAULT_SIMULATION = SimulationConfig()
DEFAULT_EPIDEMIC = EpidemicConfig()
DEFAULT_VISUALIZATION = VisualizationConfig()
