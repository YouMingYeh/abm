#!/usr/bin/env python3
"""
Agent-Based Model (ABM) Terminal Simulation
A clean, colorful terminal-based visualization system for agent behavior modeling
with integrated SEIRD epidemic transmission layer
"""

import random
import time
import os
import sys
from typing import List, Tuple, Dict, Optional, TYPE_CHECKING
from dataclasses import dataclass, field
from enum import Enum
import argparse

if TYPE_CHECKING:
    from config.settings import EpidemicConfig


class AgentState(Enum):
    """Agent activity states"""
    AT_HOME = "home"
    OUTSIDE = "outside"


class HealthState(Enum):
    """SEIRD epidemic health states"""
    SUSCEPTIBLE = "S"
    EXPOSED = "E" 
    INFECTED = "I"
    RECOVERED = "R"
    DEAD = "D"


class MaskBehavior(Enum):
    """Mask wearing behavior"""
    NO_MASK = "no_mask"
    WEARING_MASK = "wearing_mask"


class TimeOfDay(Enum):
    """Time periods with activity characteristics"""
    NIGHT = (0, 5, "Night", "🌌", 0.05)
    DAWN = (6, 8, "Dawn", "🌅", 0.25)
    MORNING = (9, 11, "Morning", "☀️", 0.65)
    NOON = (12, 14, "Noon", "🌞", 0.60)
    AFTERNOON = (15, 17, "Afternoon", "☀️", 0.55)
    EVENING = (18, 20, "Evening", "🌇", 0.40)
    LATE_NIGHT = (21, 23, "Late Night", "🌙", 0.15)

    def __init__(self, start_hour: int, end_hour: int, display_name: str, emoji: str, activity_rate: float):
        self.start_hour = start_hour
        self.end_hour = end_hour
        self.display_name = display_name
        self.emoji = emoji
        self.activity_rate = activity_rate

    @classmethod
    def get_current_period(cls, hour: int) -> 'TimeOfDay':
        """Get the time period for a given hour"""
        for period in cls:
            if period.start_hour <= hour <= period.end_hour:
                return period
        return cls.NIGHT


@dataclass(frozen=True)
class Position:
    """2D position with utility methods"""
    x: int
    y: int

    def get_neighbors(self, grid_size: int) -> List['Position']:
        """Get all valid neighboring positions (8-directional movement)"""
        neighbors = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:  # Skip current position
                    continue
                new_x, new_y = self.x + dx, self.y + dy
                if 0 <= new_x < grid_size and 0 <= new_y < grid_size:
                    neighbors.append(Position(new_x, new_y))
        return neighbors

    def distance_to(self, other: 'Position') -> float:
        """Calculate Euclidean distance to another position"""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5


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
    total_interactions: int = 0  # 新增：總互動次數
    interaction_history: List['Interaction'] = None  # 新增：互動歷史
    
    # Epidemic metrics
    epidemic_metrics: EpidemicMetrics = None

    def __post_init__(self):
        if self.interaction_history is None:
            self.interaction_history = []
        if self.epidemic_metrics is None:
            self.epidemic_metrics = EpidemicMetrics()

    @property
    def time_display(self) -> str:
        """Format time for display"""
        return f"Day {self.current_day}, {self.current_hour:02d}:00"

    def update(self, agents: List['Agent'], hour: int, day: int) -> None:
        """Update metrics from current agent states"""
        self.total_agents = len(agents)
        self.agents_at_home = sum(1 for agent in agents if agent.state == AgentState.AT_HOME)
        self.agents_outside = self.total_agents - self.agents_at_home
        self.current_hour = hour
        self.current_day = day
        self.activity_percentage = (self.agents_outside / self.total_agents * 100) if self.total_agents > 0 else 0
        self.peak_activity = max(self.peak_activity, self.activity_percentage)
        self.total_trips = sum(agent.trip_count for agent in agents)


class TransmissionEngine:
    """Handles all epidemic transmission logic separately from agent behavior"""
    
    def __init__(self, 
                 base_transmission_rate: float = 0.20,
                 mask_effectiveness: Dict[int, float] = None,
                 incubation_period: int = 120,  # 5 days (more like COVID)
                 infectious_period: int = 240,  # 10 days infectious period
                 mortality_rate: float = 0.02,
                 immunity_duration: int = 1440):  # 60 days immunity (60 * 24 hours)
        
        self.base_transmission_rate = base_transmission_rate
        self.mask_effectiveness = mask_effectiveness or {
            0: 1.0,    # No masks: full transmission rate
            1: 0.5,    # One person wearing mask: 50% reduction
            2: 0.25    # Both wearing masks: 75% reduction
        }
        
        # Disease progression parameters
        self.incubation_period = incubation_period
        self.infectious_period = infectious_period
        self.mortality_rate = mortality_rate
        self.immunity_duration = immunity_duration  # New: immunity waning period
    
    def calculate_transmission_probability(self, 
                                         source_agent: 'Agent', 
                                         target_agent: 'Agent') -> float:
        """Calculate transmission probability between two agents"""
        # Only infected and exposed agents can transmit (exposed at lower rate)
        if source_agent.health_state == HealthState.INFECTED:
            base_rate = self.base_transmission_rate
        elif source_agent.health_state == HealthState.EXPOSED:
            # Exposed agents can transmit but at 30% of the normal rate (pre-symptomatic)
            base_rate = self.base_transmission_rate * 0.3
        else:
            return 0.0
            
        # Only susceptible agents can be infected
        if target_agent.health_state != HealthState.SUSCEPTIBLE:
            return 0.0
        
        # Reduce transmission rate if both agents are at home (isolated)
        if (source_agent.state == AgentState.AT_HOME and 
            target_agent.state == AgentState.AT_HOME):
            base_rate *= 0.5  # 50% reduction for home isolation
        
        # Count masks
        masks_present = 0
        if source_agent.mask_behavior == MaskBehavior.WEARING_MASK:
            masks_present += 1
        if target_agent.mask_behavior == MaskBehavior.WEARING_MASK:
            masks_present += 1
        
        # Calculate effective transmission rate
        effective_rate = base_rate * self.mask_effectiveness[masks_present]
        
        return effective_rate
    
    def attempt_transmission(self, 
                           source_agent: 'Agent', 
                           target_agent: 'Agent',
                           current_hour: int,
                           current_day: int) -> Optional[TransmissionEvent]:
        """Attempt disease transmission between two agents"""
        probability = self.calculate_transmission_probability(source_agent, target_agent)
        
        if probability <= 0:
            return None
        
        # Attempt transmission
        successful = random.random() < probability
        
        # Create transmission event record
        event = TransmissionEvent(
            timestamp=f"Day {current_day}, {current_hour:02d}:00",
            hour=current_hour,
            day=current_day,
            position=source_agent.current_position,
            source_agent_id=source_agent.agent_id,
            target_agent_id=target_agent.agent_id,
            transmission_probability=probability,
            successful=successful
        )
        
        # If successful, infect the target agent
        if successful:
            target_agent.health_state = HealthState.EXPOSED
            target_agent.incubation_timer = self.incubation_period
        
        return event
    
    def process_disease_progression(self, agents: List['Agent']) -> List[str]:
        """Process SEIRD state transitions for all agents with waning immunity"""
        events = []
        
        for agent in agents:
            # Skip if dead
            if agent.health_state == HealthState.DEAD:
                continue
            
            # Exposed -> Infected (after incubation period)
            if agent.health_state == HealthState.EXPOSED:
                agent.incubation_timer -= 1
                if agent.incubation_timer <= 0:
                    agent.health_state = HealthState.INFECTED
                    agent.infectious_timer = self.infectious_period
                    events.append(f"Agent {agent.agent_id} became infectious")
            
            # Infected -> Recovered or Dead (after infectious period)
            elif agent.health_state == HealthState.INFECTED:
                agent.infectious_timer -= 1
                if agent.infectious_timer <= 0:
                    # Determine outcome: death or recovery
                    if random.random() < self.mortality_rate:
                        agent.health_state = HealthState.DEAD
                        events.append(f"Agent {agent.agent_id} died from infection")
                    else:
                        agent.health_state = HealthState.RECOVERED
                        agent.immunity_timer = self.immunity_duration  # Start immunity countdown
                        events.append(f"Agent {agent.agent_id} recovered")
            
            # Recovered -> Susceptible (after immunity wanes)
            elif agent.health_state == HealthState.RECOVERED:
                agent.immunity_timer -= 1
                if agent.immunity_timer <= 0:
                    agent.health_state = HealthState.SUSCEPTIBLE
                    events.append(f"Agent {agent.agent_id} lost immunity, became susceptible again")
        
        return events
    
    def seed_infection(self, agents: List['Agent'], num_initial_infected: int = 3) -> None:
        """Seed initial infections in the population"""
        if num_initial_infected > len(agents):
            num_initial_infected = len(agents)
        
        initial_infected = random.sample(agents, num_initial_infected)
        for agent in initial_infected:
            agent.health_state = HealthState.INFECTED
            agent.infectious_timer = self.infectious_period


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

class Agent:
    """Individual agent with realistic behavior patterns and health states"""
    
    def __init__(self, agent_id: int, home_position: Position, personality: Optional[Dict] = None):
        self.agent_id = agent_id
        self.home_position = home_position
        self.current_position = home_position
        self.state = AgentState.AT_HOME
        
        # Health and epidemic states
        self.health_state = HealthState.SUSCEPTIBLE
        self.mask_behavior = MaskBehavior.NO_MASK
        self.incubation_timer = 0
        self.infectious_timer = 0
        self.immunity_timer = 0  # New: tracks immunity duration
        
        # Behavioral parameters
        self.personality = personality or self._generate_personality()
        
        # Activity tracking
        self.hours_at_home = 0
        self.hours_outside = 0
        self.trip_count = 0
        self.last_home_day = 0  # 新增：記錄最後回家的日子
        
        # Health parameters
        self.health_state = HealthState.SUSCEPTIBLE  # 初始為易感狀態
        self.mask_behavior = MaskBehavior.NO_MASK  # 初始不戴口罩
    
    def _generate_personality(self) -> Dict[str, float]:
        """Generate realistic personality traits"""
        return {
            'sociability': random.uniform(0.1, 1.0),          # How social the agent is
            'routine_strength': random.uniform(0.3, 1.0),     # How much they stick to routines
            'exploration_tendency': random.uniform(0.1, 0.8), # How much they explore
            'home_preference': random.uniform(0.2, 0.9),      # How much they prefer staying home
            'energy_level': random.uniform(0.5, 1.0),         # Overall activity level
            'risk_aversion': random.uniform(0.1, 1.0),        # How risk-averse they are (affects mask wearing)
            'health_consciousness': random.uniform(0.2, 1.0)  # How health-conscious they are
        }
    
    def decide_mask_behavior(self, current_infections: int, total_population: int) -> None:
        """Decide whether to wear a mask based on current epidemic situation and personality"""
        # Dead agents don't make decisions
        if self.health_state == HealthState.DEAD:
            return
        
        # Calculate infection rate
        infection_rate = current_infections / total_population if total_population > 0 else 0
        
        # Base probability of wearing mask increases with infection rate
        base_mask_probability = min(infection_rate * 3, 0.8)  # Cap at 80%
        
        # Personality adjustments
        personality_factor = (
            self.personality['risk_aversion'] * 0.4 +
            self.personality['health_consciousness'] * 0.4 +
            (1 - self.personality['sociability']) * 0.2  # Less social = more likely to wear mask
        )
        
        # Final probability
        mask_probability = base_mask_probability * personality_factor
        
        # Special cases
        if self.health_state == HealthState.INFECTED:
            # Infected agents are more likely to wear masks (if they know they're infected)
            mask_probability = max(mask_probability, 0.7)
        elif self.health_state in [HealthState.RECOVERED, HealthState.DEAD]:
            # Recovered agents might be less concerned
            mask_probability *= 0.6
        
        # Make decision
        if random.random() < mask_probability:
            self.mask_behavior = MaskBehavior.WEARING_MASK
        else:
            self.mask_behavior = MaskBehavior.NO_MASK
    
    def should_isolate(self) -> bool:
        """Determine if agent should self-isolate based on health state"""
        # Mandatory isolation for infected agents (they know they're sick)
        if self.health_state == HealthState.INFECTED:
            return True  # 100% isolation for infected agents
        
        # Dead agents cannot move
        if self.health_state == HealthState.DEAD:
            return True
        
        return False
    
    def should_leave_home(self, time_period: TimeOfDay) -> bool:
        """Determine if agent should leave home based on time, personality, and health"""
        # Dead agents cannot leave home
        if self.health_state == HealthState.DEAD:
            return False
        
        # Infected agents should isolate (with some probability of non-compliance)
        if self.should_isolate():
            return False
        
        if self.hours_at_home < 2:  # 減少最少休息時間 (從4小時改為2小時)
            return False
            
        # 增加基礎出門機率
        base_probability = time_period.activity_rate * 1.5  # 提高 50% 基礎活動率
        
        # 調整個性權重，讓更容易出門
        personality_modifier = (
            self.personality['sociability'] * 0.4 +        # 增加社交影響力
            self.personality['exploration_tendency'] * 0.4 + # 增加探索影響力
            self.personality['energy_level'] * 0.3 +        # 增加活力影響力
            (1 - self.personality['home_preference']) * 0.3  # 增加反居家偏好影響力
        )
        
        # Health state adjustments
        if self.health_state == HealthState.EXPOSED:
            # Exposed agents might feel slightly unwell
            personality_modifier *= 0.8
        elif self.health_state == HealthState.RECOVERED:
            # Recovered agents might be more confident
            personality_modifier *= 1.1
        
        # 確保最低出門機率
        final_probability = max(0.2, base_probability * personality_modifier)  # 至少20%機率
        return random.random() < final_probability
    
    def should_return_home(self, time_period: TimeOfDay, current_hour: int, current_day: int) -> bool:
        """Determine if agent should return home"""
        # Mandatory return conditions
        
        # -1. Must stay outside for at least 2 hours after leaving (防止剛出門就回家)
        if self.hours_outside < 2:
            return False
        
        # 0. Must return home at least once per day (每天至少回家一次)
        if current_day > self.last_home_day and self.state == AgentState.OUTSIDE:
            # If we haven't been home today, force return after 10pm (延後到22點)
            if current_hour >= 22:
                return True
        
        # 1. Must return during deep night (強制夜晚回家)
        if time_period == TimeOfDay.NIGHT:
            return True
            
        # 2. Must return if been outside too long (超過 20 小時強制回家)
        if self.hours_outside > 20:  # 增加外出時間限制 (從16改為20)
            return True
            
        # 3. Daily mandatory return at late night (每晚 23:00 強制回家)
        if current_hour == 23:
            return True
            
        # 4. Distance-based return (距離太遠要回家)
        distance_to_home = self.current_position.distance_to(self.home_position)
        max_distance = 40  # 增加最大允許距離 (從20改為40)
        if distance_to_home > max_distance:
            return True
            
        # 5. High chance to return during late night
        if time_period == TimeOfDay.LATE_NIGHT:
            return random.random() < 0.9  # 90% 機率回家
            
        # Calculate normal return probability based on personality and tiredness
        return_probability = (
            self.personality['home_preference'] * 0.2 +  # 減少居家偏好影響 (從0.4改為0.2)
            self.personality['routine_strength'] * 0.2 +  # 減少規律性影響 (從0.3改為0.2)
            min(self.hours_outside / 30, 0.2)  # 減少疲勞影響 (從20改為30，從0.3改為0.2)
        )
        
        return random.random() < return_probability
    
    def move_randomly(self, grid_size: int, all_home_positions: List[Position] = None) -> None:
        """Move to a random neighboring position, with bias towards home if too far"""
        if self.state == AgentState.OUTSIDE:
            # Multiple moves per hour to make agents more mobile
            moves_per_hour = random.randint(1, 3)  # 每小時移動 1-3 步
            
            for _ in range(moves_per_hour):
                neighbors = self.current_position.get_neighbors(grid_size)
                if not neighbors:
                    continue
                
                # Filter out neighbors that are other agents' homes
                if all_home_positions:
                    valid_neighbors = [n for n in neighbors if self.can_move_to_position(n, all_home_positions)]
                    if not valid_neighbors:
                        continue  # No valid moves available
                    neighbors = valid_neighbors
                    
                # Check if we're too far from home
                distance_to_home = self.current_position.distance_to(self.home_position)
                
                # If far from home, bias movement towards home
                if distance_to_home > 25:  # 增加距離門檻 (從15改為25)
                    # Find neighbors that are closer to home
                    closer_neighbors = []
                    for neighbor in neighbors:
                        if neighbor.distance_to(self.home_position) < distance_to_home:
                            closer_neighbors.append(neighbor)
                    
                    # 減少回家傾向 (從70%改為40%)
                    if closer_neighbors and random.random() < 0.4:
                        self.current_position = random.choice(closer_neighbors)
                    else:
                        self.current_position = random.choice(neighbors)
                else:
                    # Normal random movement when close to home
                    self.current_position = random.choice(neighbors)
    
    def go_home(self, current_day: int = None) -> None:
        """Return to home position"""
        self.current_position = self.home_position
        self.state = AgentState.AT_HOME
        self.hours_outside = 0
        if current_day is not None:
            self.last_home_day = current_day  # 更新最後回家的日子
    
    def leave_home(self, grid_size: int) -> None:
        """Leave home and move to a nearby position"""
        self.state = AgentState.OUTSIDE
        self.hours_at_home = 0
        self.trip_count += 1
        
        # Move to a random position at least 2-3 steps away from home initially
        # This prevents immediate return to home
        attempts = 0
        max_attempts = 20
        
        while attempts < max_attempts:
            # Try to find a position that's at least 2 steps away
            target_x = self.home_position.x + random.randint(-3, 3)
            target_y = self.home_position.y + random.randint(-3, 3)
            
            # Ensure position is within grid
            target_x = max(0, min(grid_size - 1, target_x))
            target_y = max(0, min(grid_size - 1, target_y))
            
            target_position = Position(target_x, target_y)
            
            # Check if it's at least 2 steps away from home
            if target_position.distance_to(self.home_position) >= 2.0:
                self.current_position = target_position
                return
                
            attempts += 1
        
        # Fallback: if we can't find a good position, just move to a neighbor
        neighbors = self.home_position.get_neighbors(grid_size)
        if neighbors:
            self.current_position = random.choice(neighbors)
        else:
            # If no neighbors, stay at home position initially
            self.current_position = self.home_position
    
    def update_time_tracking(self) -> None:
        """Update time spent in current state"""
        if self.state == AgentState.AT_HOME:
            self.hours_at_home += 1
        else:
            self.hours_outside += 1
    
    def daily_reset(self) -> None:
        """Reset daily statistics (called at midnight)"""
        # Optional: Reset some daily stats but keep cumulative ones
        # For now, we'll just ensure agent is aware of the new day
        pass
    
    def can_move_to_position(self, position: Position, all_home_positions: List[Position]) -> bool:
        """Check if agent can move to a position (not another agent's home)"""
        # Agent can always move to their own home
        if position == self.home_position:
            return True
            
        # Agent cannot move to other agents' homes
        if position in all_home_positions:
            return False
            
        return True

class ColorfulTerminalRenderer:
    """Advanced terminal renderer with color support"""
    
    def __init__(self, grid_size: int):
        self.grid_size = grid_size
        self.display_size = grid_size
        self.colors = {
            'reset': '\033[0m',
            'bold': '\033[1m',
            'dim': '\033[2m',
            'red': '\033[31m',
            'green': '\033[32m',
            'yellow': '\033[33m',
            'blue': '\033[34m',
            'magenta': '\033[35m',
            'cyan': '\033[36m',
            'white': '\033[37m',
            'bright_red': '\033[91m',
            'bright_green': '\033[92m',
            'bright_yellow': '\033[93m',
            'bright_blue': '\033[94m',
            'bright_magenta': '\033[95m',
            'bright_cyan': '\033[96m',
        }
        
    @staticmethod
    def clear_screen() -> None:
        """Clear the terminal screen"""
        os.system('clear' if os.name == 'posix' else 'cls')
    
    def colorize(self, text: str, color: str) -> str:
        """Apply color to text"""
        return f"{self.colors.get(color, '')}{text}{self.colors['reset']}"
    
    def create_progress_bar(self, percentage: float, width: int = 20, color: str = 'green') -> str:
        """Create a colored progress bar"""
        filled = int(percentage / 100 * width)
        empty = width - filled
        
        if percentage < 30:
            bar_color = 'blue'
        elif percentage < 60:
            bar_color = 'yellow'
        else:
            bar_color = 'red'
            
        filled_bar = self.colorize('█' * filled, bar_color)
        empty_bar = self.colorize('░' * empty, 'dim')
        
        return f"[{filled_bar}{empty_bar}] {percentage:.1f}%"
    
    def _get_agent_symbol(self, agent: 'Agent') -> str:
        """Get display symbol for a single agent based on health state and location"""
        # Dead agents
        if agent.health_state == HealthState.DEAD:
            return '✗'
        
        # Health state symbols
        if agent.health_state == HealthState.INFECTED:
            symbol = 'I' if agent.state == AgentState.OUTSIDE else '⚠'
        elif agent.health_state == HealthState.EXPOSED:
            symbol = 'E' if agent.state == AgentState.OUTSIDE else '?'
        elif agent.health_state == HealthState.RECOVERED:
            symbol = 'R' if agent.state == AgentState.OUTSIDE else '◆'
        else:  # Susceptible
            if agent.state == AgentState.AT_HOME:
                symbol = '█'
            else:
                symbol = 'M' if agent.mask_behavior == MaskBehavior.WEARING_MASK else 'A'
        
        return symbol
    
    def _get_group_symbol(self, agents_at_pos: List['Agent']) -> str:
        """Get display symbol for multiple agents at same position"""
        count = min(9, len(agents_at_pos))
        
        # Check for infections in the group
        infected_count = sum(1 for a in agents_at_pos if a.health_state == HealthState.INFECTED)
        exposed_count = sum(1 for a in agents_at_pos if a.health_state == HealthState.EXPOSED)
        dead_count = sum(1 for a in agents_at_pos if a.health_state == HealthState.DEAD)
        
        # Determine group type
        home_count = sum(1 for a in agents_at_pos if a.state == AgentState.AT_HOME)
        
        if dead_count > 0:
            return f'✗{count}'
        elif infected_count > 0:
            return f'I{count}' if home_count == 0 else f'⚠{count}'
        elif exposed_count > 0:
            return f'E{count}' if home_count == 0 else f'?{count}'
        else:
            return f'G{count}' if home_count > 0 else f'O{count}'
    
    def render_grid(self, agents: List[Agent], use_colors: bool = True) -> List[str]:
        """Render the agent grid with colors and health states"""
        # Initialize grid
        grid = [['.' for _ in range(self.display_size)] for _ in range(self.display_size)]
        
        # Mark home positions first
        homes = {agent.home_position for agent in agents}
        for home in homes:
            if 0 <= home.x < self.display_size and 0 <= home.y < self.display_size:
                grid[home.y][home.x] = 'H'
        
        # Mark agent positions (this will override home markers if agent is home)
        agent_count = {}
        for agent in agents:
            pos = agent.current_position
            if 0 <= pos.x < self.display_size and 0 <= pos.y < self.display_size:
                key = (pos.x, pos.y)
                if key not in agent_count:
                    agent_count[key] = []
                agent_count[key].append(agent)
        
        # Place agents on grid with health state visualization
        for (x, y), agents_at_pos in agent_count.items():
            if len(agents_at_pos) == 1:
                agent = agents_at_pos[0]
                symbol = self._get_agent_symbol(agent)
                grid[y][x] = symbol
            else:
                # Multiple agents at same position - show count and predominant health state
                symbol = self._get_group_symbol(agents_at_pos)
                grid[y][x] = symbol
        
        # Convert to colored string representation
        lines = ["╔" + "═" * (self.display_size * 2 + 1) + "╗"]
        
        for row in grid:
            line = "║ "
            for cell in row:
                if use_colors:
                    colored_cell = self._colorize_cell(cell)
                    line += colored_cell + " "
                else:
                    line += f"{cell} "
            line += "║"
            lines.append(line)
        
        lines.append("╚" + "═" * (self.display_size * 2 + 1) + "╝")
        return lines
    
    def _colorize_cell(self, cell: str) -> str:
        """Apply appropriate colors to grid cells based on health states"""
        if cell == '.':
            return self.colorize(cell, 'dim')
        elif cell == 'H':
            return self.colorize(cell, 'bright_blue')  # Empty home
        elif cell == '█':
            return self.colorize(cell, 'bright_green')  # Healthy agent at home
        elif cell == 'A':
            return self.colorize(cell, 'bright_yellow')  # Healthy agent outside
        elif cell == 'M':
            return self.colorize(cell, 'bright_cyan')  # Masked agent outside
        elif cell == 'I':
            return self.colorize(cell, 'bright_red')  # Infected outside
        elif cell == '⚠':
            return self.colorize(cell, 'red')  # Infected at home
        elif cell == 'E':
            return self.colorize(cell, 'yellow')  # Exposed outside
        elif cell == '?':
            return self.colorize(cell, 'bright_yellow')  # Exposed at home
        elif cell == 'R':
            return self.colorize(cell, 'bright_magenta')  # Recovered outside
        elif cell == '◆':
            return self.colorize(cell, 'magenta')  # Recovered at home
        elif cell == '✗':
            return self.colorize(cell, 'white')  # Dead
        elif cell.startswith('I'):
            return self.colorize(cell, 'bright_red')  # Infected group
        elif cell.startswith('⚠'):
            return self.colorize(cell, 'red')  # Infected group at home
        elif cell.startswith('E'):
            return self.colorize(cell, 'yellow')  # Exposed group
        elif cell.startswith('?'):
            return self.colorize(cell, 'bright_yellow')  # Exposed group at home
        elif cell.startswith('✗'):
            return self.colorize(cell, 'white')  # Dead group
        elif cell.startswith('G'):
            return self.colorize(cell, 'bright_green')  # Healthy group at home
        elif cell.startswith('O'):
            return self.colorize(cell, 'bright_yellow')  # Healthy group outside
        else:
            return self.colorize(cell, 'dim')
    
    def render_statistics(self, metrics: SimulationMetrics, use_colors: bool = True) -> List[str]:
        """Render comprehensive statistics"""
        time_period = TimeOfDay.get_current_period(metrics.current_hour)
        
        lines = [""]
        
        # Legend
        if use_colors:
            legend = (f"Legend: {self.colorize('.', 'dim')} = Empty  "
                     f"{self.colorize('H', 'bright_blue')} = Home  "
                     f"{self.colorize('█', 'bright_green')} = Healthy@home  "
                     f"{self.colorize('A', 'bright_yellow')} = Healthy@outside  "
                     f"{self.colorize('M', 'bright_cyan')} = Masked  "
                     f"{self.colorize('I', 'bright_red')} = Infected  "
                     f"{self.colorize('E', 'yellow')} = Exposed  "
                     f"{self.colorize('R', 'bright_magenta')} = Recovered  "
                     f"{self.colorize('✗', 'white')} = Dead")
        else:
            legend = "Legend: . = Empty  H = Home  █ = Healthy@home  A = Healthy@outside  M = Masked  I = Infected  E = Exposed  R = Recovered  ✗ = Dead"
        
        lines.extend([legend, ""])
        
        # Time and basic stats
        if use_colors:
            lines.append(f"📅 {self.colorize(metrics.time_display, 'cyan')}")
            lines.append(f"👥 Total Agents: {self.colorize(str(metrics.total_agents), 'bold')}")
        else:
            lines.append(f"📅 {metrics.time_display}")
            lines.append(f"👥 Total Agents: {metrics.total_agents}")
        
        # Agent distribution
        if metrics.total_agents > 0:
            home_pct = metrics.agents_at_home / metrics.total_agents * 100
            outside_pct = metrics.agents_outside / metrics.total_agents * 100
            
            if use_colors:
                lines.append(f"🏠 At Home: {self.colorize(str(metrics.agents_at_home), 'green')} ({home_pct:.1f}%)")
                lines.append(f"🚶 Outside: {self.colorize(str(metrics.agents_outside), 'yellow')} ({outside_pct:.1f}%)")
            else:
                lines.append(f"🏠 At Home: {metrics.agents_at_home} ({home_pct:.1f}%)")
                lines.append(f"🚶 Outside: {metrics.agents_outside} ({outside_pct:.1f}%)")
        else:
            lines.extend(["🏠 At Home: 0 (0.0%)", "🚶 Outside: 0 (0.0%)"])
        
        # Time period and activity
        if use_colors:
            lines.append(f"⏰ Period: {self.colorize(time_period.display_name, 'cyan')} {time_period.emoji}")
            lines.append(f"📊 Activity Level: {self.create_progress_bar(metrics.activity_percentage)}")
        else:
            lines.append(f"⏰ Period: {time_period.display_name} {time_period.emoji}")
            lines.append(f"📊 Activity Level: [{'█' * int(metrics.activity_percentage / 5)}{'░' * (20 - int(metrics.activity_percentage / 5))}] {metrics.activity_percentage:.1f}%")
        
        # Additional metrics
        if metrics.peak_activity > 0:
            if use_colors:
                lines.append(f"🔥 Peak Activity: {self.colorize(f'{metrics.peak_activity:.1f}%', 'red')}")
            else:
                lines.append(f"🔥 Peak Activity: {metrics.peak_activity:.1f}%")
        
        if metrics.total_trips > 0:
            if use_colors:
                lines.append(f"🎯 Total Trips: {self.colorize(str(metrics.total_trips), 'magenta')}")
            else:
                lines.append(f"🎯 Total Trips: {metrics.total_trips}")
        
        # 新增：顯示互動統計
        if metrics.total_interactions > 0:
            if use_colors:
                lines.append(f"🤝 Total Interactions: {self.colorize(str(metrics.total_interactions), 'bright_cyan')}")
            else:
                lines.append(f"🤝 Total Interactions: {metrics.total_interactions}")
            
            # 顯示最近的互動
            if len(metrics.interaction_history) > 0:
                recent_interactions = metrics.interaction_history[-3:]  # 最近3次互動
                if use_colors:
                    lines.append(f"📋 Recent Interactions:")
                    for interaction in recent_interactions:
                        agent_count = len(interaction.agent_ids)
                        type_emoji = "🏠" if interaction.interaction_type == "home_gathering" else "🌍"
                        lines.append(f"   {type_emoji} {interaction.timestamp}: {agent_count} agents at ({interaction.position.x},{interaction.position.y})")
                else:
                    lines.append(f"📋 Recent Interactions:")
                    for interaction in recent_interactions:
                        agent_count = len(interaction.agent_ids)
                        type_desc = "Home" if interaction.interaction_type == "home_gathering" else "Outside"
                        lines.append(f"   {interaction.timestamp}: {agent_count} agents ({type_desc}) at ({interaction.position.x},{interaction.position.y})")
        
        # Epidemic statistics (if epidemic is enabled)
        if hasattr(metrics, 'epidemic_metrics') and metrics.epidemic_metrics:
            epidemic = metrics.epidemic_metrics
            lines.append("")  # Empty line separator
            
            if use_colors:
                lines.append(f"🦠 {self.colorize('EPIDEMIC STATUS', 'bright_red')}")
                lines.append(f"   {self.colorize('S', 'green')}:{epidemic.susceptible} "
                           f"{self.colorize('E', 'yellow')}:{epidemic.exposed} "
                           f"{self.colorize('I', 'red')}:{epidemic.infected} "
                           f"{self.colorize('R', 'magenta')}:{epidemic.recovered} "
                           f"{self.colorize('D', 'white')}:{epidemic.dead}")
                
                if epidemic.mask_wearing_rate > 0:
                    lines.append(f"😷 Mask Rate: {self.colorize(f'{epidemic.mask_wearing_rate:.1f}%', 'cyan')} "
                               f"({epidemic.agents_with_masks}/{epidemic.total_active_population})")
                
                if epidemic.infected > 0:
                    lines.append(f"📈 Infection Rate: {self.colorize(f'{epidemic.infection_rate:.1f}%', 'red')}")
                
                if len(epidemic.transmission_events) > 0:
                    recent_transmissions = [e for e in epidemic.transmission_events[-5:] if e.successful]
                    if recent_transmissions:
                        lines.append(f"🔗 Recent Transmissions: {len(recent_transmissions)}")
            else:
                lines.append(f"🦠 EPIDEMIC STATUS")
                lines.append(f"   S:{epidemic.susceptible} E:{epidemic.exposed} I:{epidemic.infected} R:{epidemic.recovered} D:{epidemic.dead}")
                
                if epidemic.mask_wearing_rate > 0:
                    lines.append(f"😷 Mask Rate: {epidemic.mask_wearing_rate:.1f}% ({epidemic.agents_with_masks}/{epidemic.total_active_population})")
                
                if epidemic.infected > 0:
                    lines.append(f"📈 Infection Rate: {epidemic.infection_rate:.1f}%")
                
                if len(epidemic.transmission_events) > 0:
                    recent_transmissions = [e for e in epidemic.transmission_events[-5:] if e.successful]
                    if recent_transmissions:
                        lines.append(f"🔗 Recent Transmissions: {len(recent_transmissions)}")
        
        return lines
    
    def display_simulation(self, agents: List[Agent], metrics: SimulationMetrics, use_colors: bool = True) -> None:
        """Display the complete simulation state"""
        self.clear_screen()
        
        # Display title
        if use_colors:
            title = self.colorize("🏠 Agent-Based Model Terminal Simulation", 'bright_cyan')
            separator = self.colorize("=" * 60, 'dim')
        else:
            title = "🏠 Agent-Based Model Terminal Simulation"
            separator = "=" * 60
        
        print(title)
        print(separator)
        
        # Display grid
        grid_lines = self.render_grid(agents, use_colors)
        for line in grid_lines:
            print(line)
        
        # Display statistics
        stats_lines = self.render_statistics(metrics, use_colors)
        for line in stats_lines:
            print(line)
        
        # Control hint
        if use_colors:
            print(f"\n⌨️  {self.colorize('Press Ctrl+C to stop simulation', 'dim')}")
        else:
            print("\n⌨️  Press Ctrl+C to stop simulation")


class ABMSimulation:
    """Main simulation controller with enhanced features and epidemic transmission"""
    
    def __init__(self, grid_size: int = 50, num_agents: int = 50, num_homes: int = 20, 
                 enable_epidemic: bool = True, initial_infected: int = 3,
                 epidemic_config: 'EpidemicConfig' = None):
        from config.settings import DEFAULT_EPIDEMIC
        
        self.grid_size = grid_size
        self.num_agents = num_agents
        self.num_homes = num_homes  # 新增：設定家的數量
        self.agents: List[Agent] = []
        self.home_positions: List[Position] = []  # 新增：儲存所有家的位置
        self.metrics = SimulationMetrics()
        self.renderer = ColorfulTerminalRenderer(grid_size)
        
        # Epidemic components
        self.enable_epidemic = enable_epidemic
        self.epidemic_config = epidemic_config or DEFAULT_EPIDEMIC
        
        # Create transmission engine with config parameters
        if enable_epidemic:
            self.transmission_engine = TransmissionEngine(
                base_transmission_rate=self.epidemic_config.base_transmission_rate,
                mask_effectiveness=self.epidemic_config.mask_effectiveness,
                incubation_period=self.epidemic_config.incubation_period,
                infectious_period=self.epidemic_config.infectious_period,
                mortality_rate=self.epidemic_config.mortality_rate,
                immunity_duration=self.epidemic_config.immunity_duration
            )
        else:
            self.transmission_engine = None
            
        self.initial_infected = initial_infected
        
        self.current_hour = 0
        self.current_day = 0
        
        self._initialize_homes()  # 先創建家
        self._initialize_agents()  # 再分配 agents
        
        # Seed initial infection if epidemic is enabled
        if self.enable_epidemic and self.transmission_engine:
            self.transmission_engine.seed_infection(self.agents, self.initial_infected)
    
    def _initialize_homes(self) -> None:
        """Create fixed number of home positions"""
        used_positions = set()
        
        for _ in range(self.num_homes):
            while True:
                x = random.randint(0, self.grid_size - 1)
                y = random.randint(0, self.grid_size - 1)
                pos_tuple = (x, y)
                
                if pos_tuple not in used_positions:
                    used_positions.add(pos_tuple)
                    self.home_positions.append(Position(x, y))
                    break
    
    def _initialize_agents(self) -> None:
        """Create agents and assign them to homes, ensuring each home has at least one agent"""
        # First, assign one agent to each home
        for i in range(min(self.num_homes, self.num_agents)):
            home_position = self.home_positions[i]
            agent = Agent(i, home_position)
            self.agents.append(agent)
        
        # Then, randomly assign remaining agents to any home
        for i in range(self.num_homes, self.num_agents):
            home_position = random.choice(self.home_positions)
            agent = Agent(i, home_position)
            self.agents.append(agent)
    
    def simulate_hour(self) -> None:
        """Simulate one hour of agent behavior with epidemic transmission"""
        current_period = TimeOfDay.get_current_period(self.current_hour % 24)
        
        # Update mask behavior decisions (if epidemic is enabled)
        if self.enable_epidemic:
            current_infected = sum(1 for a in self.agents if a.health_state == HealthState.INFECTED)
            for agent in self.agents:
                agent.decide_mask_behavior(current_infected, len(self.agents))
        
        for agent in self.agents:
            # Update time tracking
            agent.update_time_tracking()
            
            # Make behavioral decisions
            if agent.state == AgentState.AT_HOME:
                if agent.should_leave_home(current_period):
                    agent.leave_home(self.grid_size)
            else:
                # Move randomly
                agent.move_randomly(self.grid_size, self.home_positions)
                
                # Consider returning home
                if agent.should_return_home(current_period, self.current_hour % 24, self.current_day):
                    agent.go_home(self.current_day)
        
        # 檢測互動和傳染 (同一位置的多個 agents)
        self._detect_interactions_and_transmission()
        
        # Process disease progression (if epidemic is enabled)
        if self.enable_epidemic and self.transmission_engine:
            progression_events = self.transmission_engine.process_disease_progression(self.agents)
            # Could log these events if needed
        
        # Advance time
        self.current_hour += 1
        if self.current_hour >= 24:
            self.current_hour = 0
            self.current_day += 1
            
            # Daily reset for all agents
            for agent in self.agents:
                agent.daily_reset()
        
        # Update metrics (including epidemic metrics if enabled)
        self.metrics.update(self.agents, self.current_hour, self.current_day)
        if self.enable_epidemic:
            self.metrics.epidemic_metrics.update_from_agents(self.agents)
    
    def run_simulation(self, max_hours: int = 72, delay: float = 0.5, use_colors: bool = True) -> None:
        """Run the simulation with real-time visualization"""
        print(f"🏠 Starting ABM Simulation")
        print(f"Grid: {self.grid_size}x{self.grid_size}, Agents: {self.num_agents}, Homes: {self.num_homes}, Hours: {max_hours}")
        print("=" * 60)
        
        try:
            for step in range(max_hours):
                self.simulate_hour()
                self.renderer.display_simulation(self.agents, self.metrics, use_colors)
                
                # Show progress
                progress = (step + 1) / max_hours * 100
                print(f"Progress: {step + 1}/{max_hours} ({progress:.1f}%)")
                
                time.sleep(delay)
                
        except KeyboardInterrupt:
            print("\n\n✋ Simulation stopped by user!")
            self._display_final_summary(use_colors)
    
    def generate_report(self, hours: int = 24) -> None:
        """Generate a comprehensive activity report"""
        print("📊 Generating Daily Activity Report...")
        print("=" * 60)
        
        hourly_data = []
        
        for _ in range(hours):
            self.simulate_hour()
            hourly_data.append({
                'hour': self.current_hour,
                'at_home': self.metrics.agents_at_home,
                'outside': self.metrics.agents_outside,
                'activity': self.metrics.activity_percentage
            })
        
        # Display report
        print("\nHour  | Home | Out | Activity Level")
        print("------|------|-----|" + "-" * 20)
        
        for data in hourly_data:
            activity_bar = "█" * int(data['activity'] / 5) + "░" * (20 - int(data['activity'] / 5))
            print(f"{data['hour']:02d}:00 | {data['at_home']:4d} | {data['outside']:3d} | [{activity_bar}]")
        
        # Summary
        avg_activity = sum(d['activity'] for d in hourly_data) / len(hourly_data)
        peak_hour = max(hourly_data, key=lambda x: x['activity'])
        quiet_hour = min(hourly_data, key=lambda x: x['activity'])
        
        print(f"\n📈 Summary:")
        print(f"Average Activity: {avg_activity:.1f}%")
        print(f"Peak Activity: {peak_hour['activity']:.1f}% at {peak_hour['hour']:02d}:00")
        print(f"Quiet Period: {quiet_hour['activity']:.1f}% at {quiet_hour['hour']:02d}:00")
    
    def _display_final_summary(self, use_colors: bool = True) -> None:
        """Display final simulation summary"""
        if use_colors:
            print(f"\n📊 {self.renderer.colorize('Final Summary:', 'bright_cyan')}")
        else:
            print(f"\n📊 Final Summary:")
            
        print(f"   Simulated Time: {self.current_day} days, {self.current_hour} hours")
        print(f"   Peak Activity: {self.metrics.peak_activity:.1f}%")
        print(f"   Total Trips: {self.metrics.total_trips}")
        print(f"   Final Activity: {self.metrics.activity_percentage:.1f}%")
    
    def generate_interaction_report(self) -> None:
        """Generate a detailed interaction report"""
        print("🤝 Interaction Analysis Report")
        print("=" * 60)
        
        if not self.metrics.interaction_history:
            print("No interactions recorded.")
            return
        
        # Basic stats
        total_interactions = len(self.metrics.interaction_history)
        home_interactions = sum(1 for i in self.metrics.interaction_history if i.interaction_type == "home_gathering")
        outside_interactions = total_interactions - home_interactions
        
        print(f"Total Interactions: {total_interactions}")
        print(f"Home Gatherings: {home_interactions} ({home_interactions/total_interactions*100:.1f}%)")
        print(f"Outside Meetings: {outside_interactions} ({outside_interactions/total_interactions*100:.1f}%)")
        
        # Most active positions
        position_counts = {}
        for interaction in self.metrics.interaction_history:
            pos_key = (interaction.position.x, interaction.position.y)
            position_counts[pos_key] = position_counts.get(pos_key, 0) + 1
        
        if position_counts:
            print(f"\n📍 Most Active Locations:")
            sorted_positions = sorted(position_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            for (x, y), count in sorted_positions:
                print(f"   ({x},{y}): {count} interactions")
        
        # Largest gatherings
        largest_interactions = sorted(self.metrics.interaction_history, 
                                    key=lambda x: len(x.agent_ids), reverse=True)[:5]
        if largest_interactions:
            print(f"\n👥 Largest Gatherings:")
            for interaction in largest_interactions:
                agent_count = len(interaction.agent_ids)
                type_desc = "🏠 Home" if interaction.interaction_type == "home_gathering" else "🌍 Outside"
                print(f"   {interaction.timestamp}: {agent_count} agents {type_desc} at ({interaction.position.x},{interaction.position.y})")
    
    def _detect_interactions_and_transmission(self) -> None:
        """Detect agent interactions and handle disease transmission"""
        position_agents = {}
        
        # Group agents by position
        for agent in self.agents:
            pos_key = (agent.current_position.x, agent.current_position.y)
            if pos_key not in position_agents:
                position_agents[pos_key] = []
            position_agents[pos_key].append(agent)
        
        # Process interactions where 2+ agents are at same position
        for pos_key, agents_at_pos in position_agents.items():
            if len(agents_at_pos) >= 2:
                position = Position(pos_key[0], pos_key[1])
                agent_ids = [agent.agent_id for agent in agents_at_pos]
                
                # Determine interaction type
                home_agents = [agent for agent in agents_at_pos if agent.state == AgentState.AT_HOME]
                interaction_type = "home_gathering" if home_agents else "outside_meeting"
                
                # Create interaction record
                interaction = Interaction(
                    timestamp=f"Day {self.current_day}, {self.current_hour:02d}:00",
                    hour=self.current_hour,
                    day=self.current_day,
                    position=position,
                    agent_ids=agent_ids,
                    interaction_type=interaction_type
                )
                
                self.metrics.interaction_history.append(interaction)
                self.metrics.total_interactions += 1
                
                # Handle disease transmission if epidemic is enabled
                if self.enable_epidemic and self.transmission_engine:
                    self._process_transmission_at_location(agents_at_pos)
    
    def _process_transmission_at_location(self, agents_at_location: List[Agent]) -> None:
        """Process potential disease transmission between agents at the same location"""
        # Check all pairs of agents for potential transmission
        for i in range(len(agents_at_location)):
            for j in range(i + 1, len(agents_at_location)):
                agent1, agent2 = agents_at_location[i], agents_at_location[j]
                
                # Try transmission in both directions
                # Agent1 -> Agent2
                event1 = self.transmission_engine.attempt_transmission(
                    agent1, agent2, self.current_hour, self.current_day
                )
                if event1:
                    self.metrics.epidemic_metrics.transmission_events.append(event1)
                
                # Agent2 -> Agent1
                event2 = self.transmission_engine.attempt_transmission(
                    agent2, agent1, self.current_hour, self.current_day
                )
                if event2:
                    self.metrics.epidemic_metrics.transmission_events.append(event2)


def main():
    """Main application entry point with argument parsing"""
    parser = argparse.ArgumentParser(
        description='Agent-Based Model Terminal Simulation with Epidemic Layer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python abm_simulation.py                    # Default simulation with epidemic
  python abm_simulation.py --grid 40 --agents 30 --homes 10 --hours 48
  python abm_simulation.py --no-epidemic     # Disable epidemic simulation
  python abm_simulation.py --initial-infected 5 --transmission-rate 0.15
  python abm_simulation.py --no-colors --delay 1.0
  python abm_simulation.py --report           # Generate report only
        """
    )
    
    parser.add_argument('--grid', type=int, default=50, 
                       help='Grid size (default: 50)')
    parser.add_argument('--agents', type=int, default=100, 
                       help='Number of agents (default: 100)')
    parser.add_argument('--homes', type=int, default=20, 
                       help='Number of homes (default: 20)')
    parser.add_argument('--hours', type=int, default=72, 
                       help='Simulation duration in hours (default: 72)')
    parser.add_argument('--delay', type=float, default=0.5, 
                       help='Delay between steps in seconds (default: 0.5)')
    parser.add_argument('--no-colors', action='store_true', 
                       help='Disable color output')
    parser.add_argument('--report', action='store_true', 
                       help='Generate report instead of real-time simulation')
    
    # Epidemic parameters
    parser.add_argument('--no-epidemic', action='store_true',
                       help='Disable epidemic simulation')
    parser.add_argument('--initial-infected', type=int, default=3,
                       help='Number of initially infected agents (default: 3)')
    parser.add_argument('--transmission-rate', type=float, default=0.20,
                       help='Base transmission rate (default: 0.20)')
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.grid < 10:
        print("❌ Error: Grid size must be at least 10")
        return
    
    if args.agents > args.grid * args.grid:
        print("❌ Error: Too many agents for grid size")
        return
        
    if args.homes > args.grid * args.grid:
        print("❌ Error: Too many homes for grid size")
        return
        
    if args.agents < args.homes:
        print("❌ Error: Number of agents must be at least equal to number of homes")
        print(f"   You have {args.agents} agents but {args.homes} homes")
        print(f"   Each home needs at least one agent")
        return
    
    # Create simulation with epidemic parameters
    simulation = ABMSimulation(
        grid_size=args.grid,
        num_agents=args.agents,
        num_homes=args.homes,
        enable_epidemic=not args.no_epidemic,
        initial_infected=args.initial_infected
    )
    
    # Set custom transmission rate if provided
    if simulation.enable_epidemic and args.transmission_rate != 0.20:
        simulation.transmission_engine.base_transmission_rate = args.transmission_rate
    
    # Display simulation info
    epidemic_status = "✅ Enabled" if simulation.enable_epidemic else "❌ Disabled"
    print(f"🦠 Epidemic Simulation: {epidemic_status}")
    if simulation.enable_epidemic:
        print(f"   Initial infected: {args.initial_infected}")
        print(f"   Transmission rate: {args.transmission_rate}")
    print("=" * 60)
    
    # Run simulation or generate report
    if args.report:
        simulation.generate_report(hours=24)
    else:
        simulation.run_simulation(
            max_hours=args.hours,
            delay=args.delay,
            use_colors=not args.no_colors
        )


if __name__ == "__main__":
    main()