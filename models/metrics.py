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
class DailyBehaviorMetrics:
    """Track daily behavior patterns across the population"""
    day: int = 0
    total_agents: int = 0
    agents_went_out: int = 0
    agents_stayed_home: int = 0
    agents_wearing_masks: int = 0
    agents_self_isolating: int = 0
    agents_infected_went_out: int = 0
    agents_healthy_went_out: int = 0
    go_out_rate: float = 0.0
    mask_wearing_rate: float = 0.0
    self_isolation_rate: float = 0.0
    
    def calculate_rates(self):
        """Calculate behavior rates as percentages"""
        if self.total_agents > 0:
            self.go_out_rate = (self.agents_went_out / self.total_agents) * 100
            self.mask_wearing_rate = (self.agents_wearing_masks / max(1, self.agents_went_out)) * 100
            self.self_isolation_rate = (self.agents_self_isolating / self.total_agents) * 100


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
    
    # Transmission events
    transmission_events: List[TransmissionEvent] = field(default_factory=list)
    daily_new_cases: List[int] = field(default_factory=list)
    
    # Daily behavior tracking
    daily_behavior_metrics: List[DailyBehaviorMetrics] = field(default_factory=list)
    
    def update_from_agents(self, agents: List['Agent']) -> None:
        """Update epidemic metrics from current agent states"""
        from models.enums import HealthState  # Avoid circular import
        
        # Store previous counts for detecting changes
        prev_infected = self.infected
        prev_recovered = self.recovered
        prev_dead = self.dead
        
        # Reset current counts
        self.susceptible = sum(1 for a in agents if a.health_state == HealthState.SUSCEPTIBLE)
        self.exposed = sum(1 for a in agents if a.health_state == HealthState.EXPOSED)
        self.infected = sum(1 for a in agents if a.health_state == HealthState.INFECTED)
        self.recovered = sum(1 for a in agents if a.health_state == HealthState.RECOVERED)
        self.dead = sum(1 for a in agents if a.health_state == HealthState.DEAD)

        # Update cumulative totals - properly track total infections including reinfections
        # Count total number of infections across all agents (handles reinfections)
        self.total_infections = sum(getattr(a, 'infection_count', 0) for a in agents)

        # Update recoveries and deaths based on changes
        new_recoveries = max(0, self.recovered - prev_recovered)
        new_deaths = max(0, self.dead - prev_dead)

        self.total_recoveries += new_recoveries
        self.total_deaths += new_deaths
    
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
