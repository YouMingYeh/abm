"""
Agent class with behavior, movement, and health state management.
"""

import random
from typing import Dict, List, Optional

from models.enums import AgentState, HealthState, MaskBehavior, TimeOfDay
from models.position import Position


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
        self.last_home_day = 0
    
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
        # Mandatory isolation for infected agents (if they know)
        if self.health_state == HealthState.INFECTED:
            # Assume some agents don't know they're infected
            symptoms_probability = 0.8  # 80% chance of having noticeable symptoms
            return random.random() < symptoms_probability
        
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
        
        if self.hours_at_home < 2:  # Minimum rest time
            return False
            
        # Base probability from time period
        base_probability = time_period.activity_rate * 1.5  # 50% boost to base activity
        
        # Personality modifiers
        personality_modifier = (
            self.personality['sociability'] * 0.4 +
            self.personality['exploration_tendency'] * 0.4 +
            self.personality['energy_level'] * 0.3 +
            (1 - self.personality['home_preference']) * 0.3
        )
        
        # Health state adjustments
        if self.health_state == HealthState.EXPOSED:
            # Exposed agents might feel slightly unwell
            personality_modifier *= 0.8
        elif self.health_state == HealthState.RECOVERED:
            # Recovered agents might be more confident
            personality_modifier *= 1.1
        
        # Ensure minimum probability
        final_probability = max(0.2, base_probability * personality_modifier)
        return random.random() < final_probability
    
    def should_return_home(self, time_period: TimeOfDay, current_hour: int, current_day: int) -> bool:
        """Determine if agent should return home"""
        # Must stay outside for at least 2 hours after leaving
        if self.hours_outside < 2:
            return False
        
        # Must return home at least once per day
        if current_day > self.last_home_day and self.state == AgentState.OUTSIDE:
            if current_hour >= 22:  # Force return after 10pm
                return True
        
        # Mandatory return conditions
        if time_period == TimeOfDay.NIGHT:
            return True
            
        if self.hours_outside > 20:  # Been outside too long
            return True
            
        if current_hour == 23:  # Daily mandatory return at 11pm
            return True
            
        # Distance-based return
        distance_to_home = self.current_position.distance_to(self.home_position)
        if distance_to_home > 40:  # Too far from home
            return True
            
        # High chance to return during late night
        if time_period == TimeOfDay.LATE_NIGHT:
            return random.random() < 0.9  # 90% chance
            
        # Normal return probability based on personality and tiredness
        return_probability = (
            self.personality['home_preference'] * 0.2 +
            self.personality['routine_strength'] * 0.2 +
            min(self.hours_outside / 30, 0.2)  # Fatigue factor
        )
        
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
    
    def daily_reset(self) -> None:
        """Reset daily statistics (called at midnight)"""
        # Could reset some daily stats here if needed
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
