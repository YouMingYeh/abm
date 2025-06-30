"""
Agent class with behavior, movement, and health state management.
"""

import random
from typing import List

from models.enums import AgentState, HealthState, TimeOfDay
from models.position import Position
from models.memory import AgentMemory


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

    def should_isolate(self) -> bool:
        """Determine if agent should self-isolate based on health state"""
        # Dead agents cannot move
        if self.health_state == HealthState.DEAD:
            return True

        return self.is_isolating
    
    def should_leave_home(self, time_period: TimeOfDay, day: int, hour: int) -> bool:
        """Determine if agent should leave home based on time and health"""
        # Dead agents cannot leave home
        if self.health_state == HealthState.DEAD:
            return False
        
        # Infected agents should isolate (with some probability of non-compliance)
        if self.should_isolate():
            return False
        
        if self.hours_at_home < 2:  # Minimum rest time
            return False
            
        # Base probability from time period with slight health state adjustments
        base_probability = time_period.activity_rate * 1.5  # 50% boost to base activity
        
        # Simple health state adjustments
        if self.health_state == HealthState.EXPOSED:
            # Exposed agents might feel slightly unwell
            base_probability *= 0.8
        elif self.health_state == HealthState.RECOVERED:
            # Recovered agents might be more confident
            base_probability *= 1.1
        
        # Ensure minimum probability
        final_probability = max(0.2, base_probability)
        decision = random.random() < final_probability
        
        return decision
    
    def should_return_home(self, time_period: TimeOfDay, day: int, hour: int) -> bool:
        """Determine if agent should return home"""
        # Must stay outside for at least 2 hours after leaving
        if self.hours_outside < 2:
            return False
        
        # Must return home at least once per day
        if day > self.last_home_day and self.state == AgentState.OUTSIDE:
            if hour >= 22:  # Force return after 10pm
                return True
        
        # Mandatory return conditions
        if time_period == TimeOfDay.NIGHT:
            return True
            
        if self.hours_outside > 20:  # Been outside too long
            return True
            
        if hour == 23:  # Daily mandatory return at 11pm
            return True
            
        # Distance-based return
        distance_to_home = self.current_position.distance_to(self.home_position)
        if distance_to_home > 40:  # Too far from home
            return True
            
        # High chance to return during late night
        if time_period == TimeOfDay.LATE_NIGHT:
            return random.random() < 0.9  # 90% chance
            
        # Simple return probability based on tiredness
        return_probability = min(self.hours_outside / 30, 0.3)  # Fatigue factor
        
        return random.random() < return_probability
    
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
    
    def daily_reset(self, day: int, hour: int) -> None:
        """Reset daily statistics and reflect on memories (called at midnight)"""
        self.memory.add_memory("observation", f"Interacted with {len(self.daily_interactions)} agents today.", day, hour)
        self.memory.add_memory("outcome", f"Earned {self.score} points today.", day, hour)
        self.reflect_on_memories(day, hour)
        self.score = 0
        self.daily_interactions.clear()

    def reflect_on_memories(self, day: int, hour: int) -> None:
        """Generate a thought based on recent memories (mocked)."""
        recent_memory_types = [mem.memory_type for mem in self.memory.get_recent_memories(5)]
        summary = f"I experienced: {', '.join(set(recent_memory_types))}."
        self.memory.add_memory("thought", f"Reflecting on the day: {summary}", day, hour)
    
    def can_move_to_position(self, position: Position, all_home_positions: List[Position]) -> bool:
        """Check if agent can move to a position (not another agent's home)"""
        # Agent can always move to their own home
        if position == self.home_position:
            return True
            
        # Agent cannot move to other agents' homes
        if position in all_home_positions:
            return False
            
        return True
