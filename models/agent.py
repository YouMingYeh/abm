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
    
    def __init__(self, agent_id: int, home_position: Position, sim_config: 'SimulationConfig', epidemic_config: 'EpidemicConfig'):
        self.agent_id = agent_id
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
    
    def wake_up(self, news: str, day: int, hour: int):
        """Process morning news and prepare for the day with natural language processing."""
        # Store news in memory with more natural language
        news_memory = f"Morning news: {news}"
        self.memory.add_memory("news", news_memory, day, hour)
        
        # Add a natural thought about the news
        if "cases" in news.lower() or "infected" in news.lower():
            thought = "The situation seems concerning based on the news today."
        elif "safe" in news.lower() or "stable" in news.lower():
            thought = "The news sounds reassuring today."
        elif "must" in news.lower() or "mandatory" in news.lower():
            thought = "The authorities sound quite serious about the rules."
        elif "suggest" in news.lower() or "consider" in news.lower():
            thought = "The guidance today seems more advisory than demanding."
        else:
            thought = "I need to think about what this news means for my day."
        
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
        
        # Generate natural language description of plan
        if self.daily_plan.get('go_out', False):
            if self.daily_plan.get('wear_mask', False):
                plan_description = "I've decided to go out today, and I'll take extra precautions to stay safe."
            else:
                plan_description = "I'm planning to go out today for work and errands."
        else:
            plan_description = "I think I'll stay home today - it feels like the right choice."
        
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
        """Generate human-like outcome descriptions instead of numerical scores."""
        if went_out:
            if got_infected_today:
                outcomes = [
                    "Today I went out for work, but I'm starting to feel unwell. I wonder if I caught something.",
                    "I went out today to earn some money, but now I'm feeling sick. Maybe it wasn't worth the risk.",
                    "Had to go out today, but I'm not feeling great now. I'm worried I might have picked up something.",
                    "Went out for work today, but I'm feeling under the weather. I hope I didn't catch anything serious."
                ]
            else:
                if hours_outside > 6:
                    outcomes = [
                        "Had a productive day out working. Everything went smoothly and I feel good about it.",
                        "Spent most of the day out and about. It was busy but I managed to get things done.",
                        "Long day out, but it was worth it. I feel accomplished and healthy.",
                        "Busy day outside, but I felt safe and got a lot done. Good day overall."
                    ]
                else:
                    outcomes = [
                        "Went out for a while today. It felt good to get some fresh air and take care of business.",
                        "Had a short trip out today. Nothing eventful, just took care of what I needed to do.",
                        "Went out briefly today. It was nice to get out of the house for a bit.",
                        "Quick outing today. Felt normal and safe, just handled some errands."
                    ]
        else:
            # Stayed home
            if day > 2 and self.hours_at_home > 48:  # Been home for more than 2 days
                outcomes = [
                    "Another day at home. I'm starting to feel a bit restless and worried about missing opportunities.",
                    "Stayed home again today. I'm feeling safe but also a bit isolated and bored.",
                    "Home all day. I'm getting cabin fever and wondering if I'm being too cautious.",
                    "Stayed in today. I feel secure but also anxious about not being productive."
                ]
            else:
                outcomes = [
                    "Decided to stay home today. I feel peaceful and safe, even though I didn't earn anything.",
                    "Stayed home and relaxed. No income today, but I feel rested and secure.",
                    "Kept to myself at home today. It was quiet and I felt protected from any risks outside.",
                    "Home day today. I feel calm and safe, even if I didn't accomplish much financially."
                ]
        
        return random.choice(outcomes)
    
    def get_daily_summary(self, day: int, hour: int) -> str:
        """Generate a semantic summary of the day's events."""
        total_interactions = len(self.daily_interactions)
        
        # Determine if agent went out and got infected today
        went_out = self.state == AgentState.OUTSIDE or self.hours_outside > 0
        got_infected_today = (self.health_state == HealthState.INFECTED and 
                             self.incubation_timer < 12)  # Recently infected
        
        # Generate semantic outcome
        outcome_description = self.generate_semantic_outcome(day, went_out, got_infected_today, self.hours_outside)
        
        # Add social observations
        if total_interactions > 0:
            social_summary = f"I interacted with {total_interactions} people today. Some seemed cautious, others less so."
        else:
            social_summary = "I didn't interact with many people today."
        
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
