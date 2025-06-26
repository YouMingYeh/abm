"""
Data collection and metrics for the ABM simulation.
"""

from dataclasses import dataclass, field
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime

from models.position import Position

if TYPE_CHECKING:
    from models.agent import Agent


@dataclass
class Interaction:
    """Record of agent interactions"""
    timestamp: str
    hour: int
    day: int
    position: Position
    agent_ids: List[int]
    interaction_type: str  # "home_gathering", "outside_meeting"


@dataclass
class TransmissionEvent:
    """Record of disease transmission events"""
    timestamp: str
    hour: int
    day: int
    position: Position
    source_agent_id: int
    target_agent_id: int
    transmission_probability: float
    successful: bool


@dataclass
class EpidemicMetrics:
    """Epidemic-specific statistics"""
    susceptible: int = 0
    exposed: int = 0
    infected: int = 0
    recovered: int = 0
    dead: int = 0
    
    # Cumulative counts
    total_infections: int = 0
    total_recoveries: int = 0
    total_deaths: int = 0
    
    # Behavioral metrics
    mask_wearing_rate: float = 0.0
    agents_with_masks: int = 0
    
    # Transmission events
    transmission_events: List[TransmissionEvent] = field(default_factory=list)
    daily_new_cases: List[int] = field(default_factory=list)
    
    def update_from_agents(self, agents: List['Agent']) -> None:
        """Update epidemic metrics from current agent states"""
        from models.enums import HealthState, MaskBehavior  # Avoid circular import
        
        # Reset counts
        self.susceptible = sum(1 for a in agents if a.health_state == HealthState.SUSCEPTIBLE)
        self.exposed = sum(1 for a in agents if a.health_state == HealthState.EXPOSED)
        self.infected = sum(1 for a in agents if a.health_state == HealthState.INFECTED)
        self.recovered = sum(1 for a in agents if a.health_state == HealthState.RECOVERED)
        self.dead = sum(1 for a in agents if a.health_state == HealthState.DEAD)
        
        # Mask wearing
        self.agents_with_masks = sum(1 for a in agents if a.mask_behavior == MaskBehavior.WEARING_MASK)
        self.mask_wearing_rate = (self.agents_with_masks / len(agents) * 100) if agents else 0.0
    
    @property
    def total_active_population(self) -> int:
        """Total population excluding dead agents"""
        return self.susceptible + self.exposed + self.infected + self.recovered
    
    @property
    def infection_rate(self) -> float:
        """Current infection rate as percentage of active population"""
        active_pop = self.total_active_population
        return (self.infected / active_pop * 100) if active_pop > 0 else 0.0


@dataclass
class SimulationMetrics:
    """Comprehensive simulation statistics including epidemic data"""
    total_agents: int = 0
    agents_at_home: int = 0
    agents_outside: int = 0
    current_hour: int = 0
    current_day: int = 0
    activity_percentage: float = 0.0
    peak_activity: float = 0.0
    total_trips: int = 0
    total_interactions: int = 0
    interaction_history: List[Interaction] = field(default_factory=list)
    
    # Epidemic metrics
    epidemic_metrics: Optional[EpidemicMetrics] = None

    def __post_init__(self):
        if self.epidemic_metrics is None:
            self.epidemic_metrics = EpidemicMetrics()

    @property
    def time_display(self) -> str:
        """Format time for display"""
        return f"Day {self.current_day}, {self.current_hour:02d}:00"

    def update(self, agents: List['Agent'], hour: int, day: int) -> None:
        """Update metrics from current agent states"""
        from models.enums import AgentState  # Avoid circular import
        
        self.total_agents = len(agents)
        self.agents_at_home = sum(1 for agent in agents if agent.state == AgentState.AT_HOME)
        self.agents_outside = self.total_agents - self.agents_at_home
        self.current_hour = hour
        self.current_day = day
        self.activity_percentage = (self.agents_outside / self.total_agents * 100) if self.total_agents > 0 else 0
        self.peak_activity = max(self.peak_activity, self.activity_percentage)
        self.total_trips = sum(agent.trip_count for agent in agents)
