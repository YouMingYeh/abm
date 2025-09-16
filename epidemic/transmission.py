"""
Disease transmission engine for the epidemic simulation.
"""

import random
from typing import List, Optional, Dict, TYPE_CHECKING

from models.enums import HealthState, AgentState
from models.metrics import TransmissionEvent

if TYPE_CHECKING:
    from models.agent import Agent


class TransmissionEngine:
    """Handles all epidemic transmission logic separately from agent behavior"""
    
    def __init__(self,
                 base_transmission_rate: float = 0.08,  # 8% per hour contact for clearer impact
                 household_transmission_rate: float = 0.002,  # 0.2% per hour at home (reduced)
                 incubation_period: int = 96,  # 4 days (middle of 3-5 day range)
                 infectious_period: int = 144,  # 6 days (middle of 5-7 day range)
                 mortality_rate: float = 0.02,
                 immunity_duration: int = 1440):  # 60 days default
        
        self.base_transmission_rate = base_transmission_rate
        self.household_transmission_rate = household_transmission_rate
        
        # Disease progression parameters
        self.incubation_period = incubation_period
        self.infectious_period = infectious_period
        self.mortality_rate = mortality_rate
        self.immunity_duration = immunity_duration
    
    def calculate_transmission_probability(self, 
                                         source_agent: 'Agent', 
                                         target_agent: 'Agent') -> float:
        """Calculate transmission probability between two agents"""
        # Only infected agents can transmit
        if source_agent.health_state != HealthState.INFECTED:
            return 0.0
            
        # Only susceptible agents can be infected
        if target_agent.health_state != HealthState.SUSCEPTIBLE:
            return 0.0
        
        # Start with base transmission rate
        probability = self.base_transmission_rate

        # Reduce transmission if source is wearing mask (70% reduction = multiply by 0.3)
        if hasattr(source_agent, 'daily_plan') and source_agent.daily_plan.get('wear_mask', False):
            probability *= 0.3

        # Further reduce if target is wearing mask (50% additional reduction = multiply by 0.5)
        if hasattr(target_agent, 'daily_plan') and target_agent.daily_plan.get('wear_mask', False):
            probability *= 0.5
            
        # If both wearing masks: combined 85% reduction (0.3 × 0.5 = 0.15 → 85% blocked)
        # If only source: 70% reduction (0.3 → 70% blocked)
        # If only target: 50% reduction (0.5 → 50% blocked)
        # If neither: full transmission rate
        
        return probability
    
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
    
    def attempt_household_transmission(self, agent: 'Agent', all_agents: List['Agent'], current_hour: int, current_day: int) -> Optional[TransmissionEvent]:
        """Attempt disease transmission within a household."""
        if agent.health_state != HealthState.SUSCEPTIBLE or agent.state != AgentState.AT_HOME:
            return None

        household_members = [a for a in all_agents if a.household_id == agent.household_id and a.agent_id != agent.agent_id]
        infected_household_members = [m for m in household_members if m.health_state == HealthState.INFECTED]

        if not infected_household_members:
            return None

        # Calculate transmission probability based on the number of infected household members
        transmission_probability = 1 - (1 - self.household_transmission_rate) ** len(infected_household_members)
        
        successful = random.random() < transmission_probability
        
        if successful:
            source_agent = random.choice(infected_household_members)
            agent.health_state = HealthState.EXPOSED
            agent.incubation_timer = self.incubation_period
            agent.memory.add_memory(
                "state_change", 
                "I got infected at home, probably from a family member.",
                current_day,
                current_hour
            )
            
            return TransmissionEvent(
                timestamp=f"Day {current_day}, {current_hour:02d}:00",
                hour=current_hour,
                day=current_day,
                position=agent.home_position,
                source_agent_id=source_agent.agent_id,
                target_agent_id=agent.agent_id,
                transmission_probability=transmission_probability,
                successful=True
            )
        return None

    def process_disease_progression(self, agents: List['Agent'], day: int, hour: int) -> List[str]:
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
                    agent.memory.add_memory("state_change", "I have become infectious.", day, hour)
                    # Don't immediately self-isolate - add 1-2 day delay for symptoms
                    agent.symptom_onset_timer = random.randint(24, 48)  # 1-2 days
                    events.append(f"Agent {agent.agent_id} became infectious")
            
            # Infected -> Recovered or Dead (after infectious period)
            elif agent.health_state == HealthState.INFECTED:
                agent.infectious_timer -= 1
                
                # Check for symptom onset and self-isolation
                if hasattr(agent, 'symptom_onset_timer') and agent.symptom_onset_timer > 0:
                    agent.symptom_onset_timer -= 1
                    if agent.symptom_onset_timer <= 0 and not agent.is_isolating:
                        # Symptoms appear, start self-isolating
                        agent.is_isolating = True
                        agent.memory.add_memory("behavior", "I feel sick and am now self-isolating.", day, hour)
                        events.append(f"Agent {agent.agent_id} developed symptoms and is self-isolating")
                
                if agent.infectious_timer <= 0:
                    # Determine outcome: death or recovery
                    if random.random() < self.mortality_rate:
                        agent.health_state = HealthState.DEAD
                        agent.memory.add_memory("state_change", "I have died from the infection.", day, hour)
                        events.append(f"Agent {agent.agent_id} died from infection")
                    else:
                        agent.health_state = HealthState.RECOVERED
                        agent.immunity_timer = self.immunity_duration  # Start immunity countdown
                        agent.memory.add_memory("state_change", "I have recovered from the infection.", day, hour)
                        agent.is_isolating = False
                        agent.memory.add_memory("behavior", "I have recovered and can stop self-isolating.", day, hour)
                        events.append(f"Agent {agent.agent_id} recovered")
            
            # Recovered -> Susceptible (after immunity wanes)
            elif agent.health_state == HealthState.RECOVERED:
                agent.immunity_timer -= 1
                if agent.immunity_timer <= 0:
                    agent.health_state = HealthState.SUSCEPTIBLE
                    agent.memory.add_memory("state_change", "I am no longer immune.", day, hour)
                    events.append(f"Agent {agent.agent_id} lost immunity, became susceptible again")
        
        return events
    
    def seed_infection(self, agents: List['Agent'], num_initial_infected: int = 3, 
                      num_initial_exposed: int = 0, day: int = 0, hour: int = 0) -> None:
        """Seed initial infections and exposures in the population"""
        eligible_agents = [agent for agent in agents if agent.agent_id != 0]
        
        total_initial = num_initial_infected + num_initial_exposed
        if total_initial > len(eligible_agents):
            # Scale down proportionally
            scale = len(eligible_agents) / total_initial
            num_initial_infected = int(num_initial_infected * scale)
            num_initial_exposed = len(eligible_agents) - num_initial_infected
        
        selected_agents = random.sample(eligible_agents, total_initial)
        
        # Seed infected agents (with pre-symptomatic period)
        for agent in selected_agents[:num_initial_infected]:
            agent.health_state = HealthState.INFECTED
            agent.infectious_timer = self.infectious_period
            agent.symptom_onset_timer = random.randint(24, 48)  # 1-2 days before symptoms
            agent.memory.add_memory("state_change", "I am initially infected (pre-symptomatic).", day, hour)
        
        # Seed exposed agents
        for agent in selected_agents[num_initial_infected:]:
            agent.health_state = HealthState.EXPOSED
            agent.incubation_timer = random.randint(24, self.incubation_period)  # Variable incubation
            agent.memory.add_memory("state_change", "I have been exposed to the disease.", day, hour)
