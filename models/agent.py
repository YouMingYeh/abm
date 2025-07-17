"""
Agent class with behavior, movement, and health state management.
"""

import random
from typing import List, Dict

from models.enums import AgentState, HealthState, TimeOfDay
from models.position import Position
from models.memory import AgentMemory
from llm.decision_maker import LLMDecisionMaker


class Agent:
    """Individual agent with realistic behavior patterns and health states"""
    
    def __init__(self, agent_id: int, household_id: int, home_position: Position, sim_config: 'SimulationConfig', epidemic_config: 'EpidemicConfig'):
        self.agent_id = agent_id
        self.household_id = household_id
        self.home_position = home_position
        self.current_position = home_position
        self.state = AgentState.AT_HOME
        self.sim_config = sim_config
        self.epidemic_config = epidemic_config
        
        # Health and epidemic states
        self.health_state = HealthState.SUSCEPTIBLE
        self.incubation_timer = 0
        self.infectious_timer = 0
        self.immunity_timer = 0  # tracks immunity duration
        
        # Activity tracking
        self.hours_at_home = 0
        self.hours_outside = 0
        self.trip_count = 0
        self.last_home_day = 0
        
        # Memory and scoring
        self.memory = AgentMemory()
        self.score = 0
        self.is_isolating = False
        self.daily_interactions = set()
        # Track unique agents observed with/without masks each day
        self.daily_mask_observations = {"masked": set(), "unmasked": set()}
        self.daily_plan: Dict[str, bool] = {}

    def is_alive(self) -> bool:
        """Check if the agent is alive."""
        return self.health_state != HealthState.DEAD

    def should_isolate(self) -> bool:
        """Determine if agent should self-isolate based on health state"""
        return self.is_isolating
    
    def wake_up(self, news: str, day: int, hour: int, epidemic_context: str = ""):
        """Process morning news and prepare for the day with better situational awareness."""
        # Store news with epidemic context
        if epidemic_context:
            news_memory = f"Day {day} news: {news} | Current situation: {epidemic_context}"
        else:
            news_memory = f"Day {day} news: {news}"
        self.memory.add_memory("news", news_memory, day, hour)
        
        # More specific thoughts based on news content
        if "cases" in news.lower() or "infected" in news.lower():
            if "rising" in news.lower() or "increase" in news.lower():
                thought = "Cases are rising - need to be more careful."
            else:
                thought = "Health situation seems concerning today."
        elif "mandatory" in news.lower() or "must" in news.lower():
            thought = "Government is enforcing strict rules now."
        elif "advisory" in news.lower() or "suggest" in news.lower():
            thought = "Government advice is more flexible today."
        elif "stable" in news.lower() or "improving" in news.lower():
            thought = "Situation seems to be getting better."
        else:
            thought = "Need to assess today's risks carefully."
        
        self.memory.add_memory("thought", thought, day, hour)

    def make_daily_plan(self, plan: Dict[str, bool], day: int, hour: int):
        """
        Set the daily plan for the agent using natural language descriptions.
        """
        if not self.is_alive():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            return

        # Infected agents isolate
        if self.should_isolate():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            self.memory.add_memory("behavior", "I'm not feeling well, so I'll stay home today.", day, hour)
            return

        self.daily_plan = plan
        
        # Generate natural language description of plan with economic context
        if self.daily_plan.get('go_out', False):
            if self.daily_plan.get('wear_mask', False):
                plan_description = "Going to work today with protection - need the income despite the risks."
            else:
                plan_description = "Heading out to work today - bills need to be paid."
        else:
            plan_description = "Staying home today - prioritizing health over income for now."
        
        self.memory.add_memory("behavior", plan_description, day, hour)

    def execute_plan(self, grid_size: int):
        """Execute the daily plan."""
        if not self.is_alive():
            return

        if self.daily_plan.get("go_out", False):
            # Decide when to return home
            if self.should_return_home_today():
                self.go_home()
            else:
                if self.state == AgentState.AT_HOME:
                    self.leave_home(grid_size)
                self.move_randomly(grid_size)
        else:
            if self.state == AgentState.OUTSIDE:
                self.go_home()

    def should_return_home_today(self) -> bool:
        """Simplified decision to return home for the day."""
        # Must stay outside for at least min_hours_outside hours
        if self.hours_outside < self.sim_config.min_hours_outside:
            return False
        
        # High chance to return late in the day
        if self.hours_outside > self.sim_config.max_hours_outside / 2 and random.random() < self.sim_config.return_home_chance:
            return True
            
        # Mandatory return after max_hours_outside hours
        if self.hours_outside > self.sim_config.max_hours_outside:
            return True
            
        return False

    def move_randomly(self, grid_size: int, all_home_positions: List[Position] = None) -> None:
        """Move to a random neighboring position, with bias towards home if too far"""
        if self.state == AgentState.OUTSIDE:
            # Multiple moves per hour to make agents more mobile
            moves_per_hour = random.randint(self.sim_config.moves_per_hour_min, self.sim_config.moves_per_hour_max)
            
            for _ in range(moves_per_hour):
                neighbors = self.current_position.get_neighbors(grid_size)
                if neighbors:
                    # Filter out other agents' homes
                    valid_neighbors = []
                    for neighbor in neighbors:
                        if self.can_move_to_position(neighbor, all_home_positions or []):
                            valid_neighbors.append(neighbor)
                    
                    if valid_neighbors:
                        # Bias towards home if far away
                        distance_to_home = self.current_position.distance_to(self.home_position)
                        if distance_to_home > self.sim_config.home_bias_distance:
                            # Calculate moves that get closer to home
                            closer_to_home = [
                                pos for pos in valid_neighbors
                                if pos.distance_to(self.home_position) < distance_to_home
                            ]
                            if closer_to_home:
                                self.current_position = random.choice(closer_to_home)
                            else:
                                self.current_position = random.choice(valid_neighbors)
                        else:
                            self.current_position = random.choice(valid_neighbors)
    
    def go_home(self, current_day: int = None) -> None:
        """Return to home position"""
        self.current_position = self.home_position
        self.state = AgentState.AT_HOME
        self.hours_outside = 0
        if current_day is not None:
            self.last_home_day = current_day
    
    def leave_home(self, grid_size: int) -> None:
        """Leave home and move to a nearby position"""
        self.state = AgentState.OUTSIDE
        self.hours_at_home = 0
        self.trip_count += 1
        
        # Move to a position at least 2-3 steps away from home initially
        attempts = 0
        max_attempts = self.sim_config.max_leave_home_attempts
        
        while attempts < max_attempts:
            target_x = self.home_position.x + random.randint(self.sim_config.initial_home_distance_min, self.sim_config.initial_home_distance_max)
            target_y = self.home_position.y + random.randint(self.sim_config.initial_home_distance_min, self.sim_config.initial_home_distance_max)
            
            # Ensure position is within grid
            target_x = max(0, min(grid_size - 1, target_x))
            target_y = max(0, min(grid_size - 1, target_y))
            
            target_position = Position(target_x, target_y)
            
            # Check if it's at least min_steps away from home
            if target_position.distance_to(self.home_position) >= self.sim_config.initial_home_distance_min_steps:
                self.current_position = target_position
                break
                
            attempts += 1
        
        # Fallback: if we can't find a good position, just move to a neighbor
        if attempts >= max_attempts:
            neighbors = self.home_position.get_neighbors(grid_size)
            if neighbors:
                self.current_position = random.choice(neighbors)
            else:
                self.current_position = self.home_position
    
    def update_time_tracking(self) -> None:
        """Update time spent in current state"""
        if self.state == AgentState.AT_HOME:
            self.hours_at_home += 1
        else:
            self.hours_outside += 1
    
    def generate_semantic_outcome(self, day: int, went_out: bool, got_infected_today: bool, hours_outside: int) -> str:
        """Generate concise human-like outcome descriptions."""
        if went_out:
            if got_infected_today:
                outcomes = [
                    "Worked today but now feeling sick - tough choice between money and health.",
                    "Earned income but caught something - economic necessity vs health risk.",
                    "Had to work for survival, now worried about infection."
                ]
            else:
                if hours_outside > 6:
                    outcomes = [
                        "Full work day - earned good money and stayed healthy.",
                        "Long productive day, bills covered and feeling safe.",
                        "Successful work day - income earned, no health issues."
                    ]
                else:
                    outcomes = [
                        "Quick work session - some income earned safely.",
                        "Brief work outing - money made, minimal risk taken.",
                        "Short work day - covered basics, stayed cautious."
                    ]
        else:
            # Stayed home
            if day > 2 and self.hours_at_home > 48:
                outcomes = [
                    "Another day without income - getting financially worried but staying safe.",
                    "No work again - bills piling up but avoided health risks.",
                    "Staying safe but bank account suffering - tough economic situation."
                ]
            else:
                outcomes = [
                    "No income today but prioritized health - financial stress building.",
                    "Chose safety over money - bills waiting but feeling secure.",
                    "Protected health but lost work day - economic vs health trade-off."
                ]
        
        return random.choice(outcomes)
    
    def get_daily_summary(self, day: int, hour: int) -> str:
        """Generate a concise semantic summary of the day's events."""
        total_interactions = len(self.daily_interactions)
        
        # Determine if agent went out and got infected today
        went_out = self.state == AgentState.OUTSIDE or self.hours_outside > 0
        got_infected_today = (self.health_state == HealthState.INFECTED and 
                             self.incubation_timer < 12)  # Recently infected
        
        # Generate concise semantic outcome
        outcome_description = self.generate_semantic_outcome(day, went_out, got_infected_today, self.hours_outside)
        
        # Concise social observations
        if total_interactions > 3:
            social_summary = f"Met {total_interactions} people - mixed caution levels."
        elif total_interactions > 0:
            social_summary = f"Interacted with {total_interactions} people today."
        else:
            social_summary = "Minimal social contact today."
        
        # Store in memory
        self.memory.add_memory("observation", social_summary, day, hour)
        self.memory.add_memory("outcome", outcome_description, day, hour)
        
        return f"{social_summary} {outcome_description}"

    def end_of_day_cleanup(self):
        """Reset daily counters."""
        self.score = 0
        self.daily_interactions.clear()
        self.daily_mask_observations = {"masked": set(), "unmasked": set()}
        self.daily_plan = {}

    

    def can_move_to_position(self, position: Position, all_home_positions: List[Position]) -> bool:
        """Check if agent can move to a position (not another agent's home)"""
        # Agent can always move to their own home
        if position == self.home_position:
            return True
            
        # Agent cannot move to other agents' homes
        if position in all_home_positions:
            return False
            
        return True
