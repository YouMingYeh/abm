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
    
    def __init__(self, agent_id: int, home_position: Position):
        self.agent_id = agent_id
        self.home_position = home_position
        self.current_position = home_position
        self.state = AgentState.AT_HOME
        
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
        self.daily_mask_observations = {"masked": 0, "unmasked": 0}  # Track mask wearing of others
        self.daily_plan: Dict[str, bool] = {}

    def is_alive(self) -> bool:
        """Check if the agent is alive."""
        return self.health_state != HealthState.DEAD

    def should_isolate(self) -> bool:
        """Determine if agent should self-isolate based on health state"""
        return self.is_isolating
    
    def wake_up(self, news: str, day: int, hour: int):
        """Process morning news and prepare for the day."""
        self.memory.add_memory("news", news, day, hour)

    def make_daily_plan(self, plan: Dict[str, bool], day: int, hour: int):
        """
        Set the daily plan for the agent.
        The plan is now pre-computed in a batch.
        """
        if not self.is_alive():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            return

        # Infected agents isolate
        if self.should_isolate():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            self.memory.add_memory("behavior", f"Plan: Stay home due to isolation.", day, hour)
            return

        self.daily_plan = plan
        plan_str = f"Plan: Go out: {self.daily_plan.get('go_out')}, Wear mask: {self.daily_plan.get('wear_mask')}"
        self.memory.add_memory("behavior", plan_str, day, hour)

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
        # Must stay outside for at least 2 hours
        if self.hours_outside < 2:
            return False
        
        # High chance to return late in the day
        if self.hours_outside > 8 and random.random() < 0.5:
            return True
            
        # Mandatory return after 12 hours
        if self.hours_outside > 12:
            return True
            
        return False

    def move_randomly(self, grid_size: int, all_home_positions: List[Position] = None) -> None:
        """Move to a random neighboring position, with bias towards home if too far"""
        if self.state == AgentState.OUTSIDE:
            # Multiple moves per hour to make agents more mobile
            moves_per_hour = random.randint(1, 3)
            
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
                        if distance_to_home > 30:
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
        max_attempts = 20
        
        while attempts < max_attempts:
            target_x = self.home_position.x + random.randint(-3, 3)
            target_y = self.home_position.y + random.randint(-3, 3)
            
            # Ensure position is within grid
            target_x = max(0, min(grid_size - 1, target_x))
            target_y = max(0, min(grid_size - 1, target_y))
            
            target_position = Position(target_x, target_y)
            
            # Check if it's at least 2 steps away from home
            if target_position.distance_to(self.home_position) >= 2.0:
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
    
    def get_daily_summary(self, day: int, hour: int) -> str:
        """Generate a summary of the day's events."""
        total_interactions = len(self.daily_interactions)
        masked_count = self.daily_mask_observations["masked"]
        unmasked_count = self.daily_mask_observations["unmasked"]
        
        observation_summary = f"Interacted with {total_interactions} agents today. {masked_count} wore masks, {unmasked_count} didn't."
        self.memory.add_memory("observation", observation_summary, day, hour)
        
        outcome_summary = f"Earned {self.score} points today."
        self.memory.add_memory("outcome", outcome_summary, day, hour)
        
        return f"{observation_summary} {outcome_summary}"

    def end_of_day_cleanup(self):
        """Reset daily counters."""
        self.score = 0
        self.daily_interactions.clear()
        self.daily_mask_observations = {"masked": 0, "unmasked": 0}
        self.daily_plan = {}

    def reflect_on_memories(self, day: int, hour: int) -> None:
        """Generate a thought based on recent memories (mocked)."""
        recent_memory_types = [mem.memory_type for mem in self.memory.get_recent_memories(5)]
        summary = f"I experienced: {', '.join(set(recent_memory_types))}."
        self.memory.add_memory("thought", f"Reflecting on the day: {summary}", day, hour)
    
    def make_daily_plan_simple(self, day: int, hour: int) -> Dict[str, bool]:
        """Fallback simple planning without LLM."""
        if not self.is_alive():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            return self.daily_plan

        # Infected agents isolate
        if self.should_isolate():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            self.memory.add_memory("behavior", f"Plan: Stay home due to isolation.", day, hour)
            return self.daily_plan

        # Simple probabilistic planning
        go_out_probability = 0.5
        if self.health_state == HealthState.EXPOSED:
            go_out_probability *= 0.8
        elif self.health_state == HealthState.RECOVERED:
            go_out_probability *= 1.2

        go_out = random.random() < go_out_probability
        self.daily_plan = {"go_out": go_out, "wear_mask": go_out and random.random() < 0.5}
        
        plan_str = f"Plan: Go out: {self.daily_plan['go_out']}, Wear mask: {self.daily_plan['wear_mask']}"
        self.memory.add_memory("behavior", plan_str, day, hour)
        
        return self.daily_plan

    def end_of_day_reflection_simple(self, day: int, hour: int):
        """Fallback simple reflection without LLM."""
        # 1. Summarize observations
        total_interactions = len(self.daily_interactions)
        masked_count = self.daily_mask_observations["masked"]
        unmasked_count = self.daily_mask_observations["unmasked"]
        
        observation_summary = f"Interacted with {total_interactions} agents today. {masked_count} wore masks, {unmasked_count} didn't."
        self.memory.add_memory("observation", observation_summary, day, hour)
        
        # 2. Record outcome
        outcome_summary = f"Earned {self.score} points today."
        self.memory.add_memory("outcome", outcome_summary, day, hour)

        # 3. Simple reflection
        self.reflect_on_memories(day, hour)
        
        # 4. Reset daily counters
        self.score = 0
        self.daily_interactions.clear()
        self.daily_mask_observations = {"masked": 0, "unmasked": 0}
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
