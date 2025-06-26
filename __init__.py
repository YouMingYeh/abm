"""
ABM Epidemic Simulation Package

A modular agent-based model demonstrating epidemic transmission 
with clean architecture and separation of concerns.
"""

__version__ = "2.0.0"
__author__ = "ABM Research Team"

from .simulation.simulation import ABMSimulation
from .config.settings import SimulationConfig, EpidemicConfig, VisualizationConfig

__all__ = [
    'ABMSimulation',
    'SimulationConfig', 
    'EpidemicConfig',
    'VisualizationConfig'
]
