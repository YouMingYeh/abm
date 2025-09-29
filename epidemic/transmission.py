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
                 base_transmission_rate: float = 0.15,  # 15% per contact outside (contacts are rare)
                 household_transmission_rate: float = 0.01,  # 1% per hour at home (continuous exposure)
                 incubation_period: int = 48,  # 2 days - faster turnover
                 infectious_period: int = 72,  # 3 days - shorter infectious window
                 mortality_rate: float = 0.02,
                 immunity_duration: int = 168,  # 7 days - allows 3-4 waves in 30 days
                 asymptomatic_rate: float = 0.3,  # 30% never develop symptoms
                 isolation_compliance_rate: float = 0.7):  # 70% of symptomatic isolate
        
        self.base_transmission_rate = base_transmission_rate
        self.household_transmission_rate = household_transmission_rate

        # Disease progression parameters
        self.incubation_period = incubation_period
        self.infectious_period = infectious_period
        self.mortality_rate = mortality_rate
        self.immunity_duration = immunity_duration
        self.asymptomatic_rate = asymptomatic_rate
        self.isolation_compliance_rate = isolation_compliance_rate
    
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

        # Reduce transmission if source is wearing mask (50% reduction = multiply by 0.5)
        if hasattr(source_agent, 'daily_plan') and source_agent.daily_plan.get('wear_mask', False):
            probability *= 0.5  # Source mask blocks 50% of outgoing droplets

        # Further reduce if target is wearing mask (40% additional reduction = multiply by 0.6)
        if hasattr(target_agent, 'daily_plan') and target_agent.daily_plan.get('wear_mask', False):
            probability *= 0.6  # Target mask blocks 40% of incoming droplets

        # If both wearing masks: combined 70% reduction (0.5 × 0.6 = 0.3 → 70% blocked)
        # If only source: 50% reduction (0.5 → 50% blocked)
        # If only target: 40% reduction (0.6 → 40% blocked)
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
            # Variable incubation period (1.5-2.5 days)
            target_agent.incubation_timer = random.randint(36, 60)
        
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
        # Apply mask reduction if agent is wearing mask at home (rare but possible)
        base_rate = self.household_transmission_rate
        if hasattr(agent, 'daily_plan') and agent.daily_plan.get('wear_mask', False):
            base_rate *= 0.4  # 60% reduction if wearing mask at home

        # Also reduce if infected household members are wearing masks
        masked_infected = sum(1 for m in infected_household_members
                            if hasattr(m, 'daily_plan') and m.daily_plan.get('wear_mask', False))
        if masked_infected > 0:
            # Reduce transmission based on proportion of infected wearing masks
            mask_reduction = 0.3 + 0.7 * (1 - masked_infected / len(infected_household_members))
            base_rate *= mask_reduction

        # Reduced cumulative effect for multiple infected members
        transmission_probability = 1 - (1 - base_rate) ** (len(infected_household_members) * 0.5)
        
        successful = random.random() < transmission_probability
        
        if successful:
            source_agent = random.choice(infected_household_members)
            agent.health_state = HealthState.EXPOSED
            # Variable incubation period (1.5-2.5 days)
            agent.incubation_timer = random.randint(36, 60)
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
                    # Variable infectious period (2-4 days)
                    agent.infectious_timer = random.randint(48, 96)
                    agent.infection_count += 1  # Track this infection
                    agent.memory.add_memory("state_change", "I have become infectious.", day, hour)

                    # Determine if asymptomatic or symptomatic
                    if random.random() < self.asymptomatic_rate:
                        # Asymptomatic - never develop symptoms, never isolate
                        agent.is_asymptomatic = True
                        agent.symptom_onset_timer = -1  # Never get symptoms
                        events.append(f"Agent {agent.agent_id} became infectious (asymptomatic)")
                    else:
                        # Symptomatic - will develop symptoms after 1-2 days
                        agent.is_asymptomatic = False
                        agent.symptom_onset_timer = random.randint(24, 48)  # 1-2 days pre-symptomatic
                        events.append(f"Agent {agent.agent_id} became infectious (pre-symptomatic)")
            
            # Infected -> Recovered or Dead (after infectious period)
            elif agent.health_state == HealthState.INFECTED:
                agent.infectious_timer -= 1
                
                # Check for symptom onset and self-isolation (only for symptomatic cases)
                if hasattr(agent, 'symptom_onset_timer') and agent.symptom_onset_timer > 0:
                    agent.symptom_onset_timer -= 1
                    if agent.symptom_onset_timer <= 0 and not agent.is_isolating:
                        # Symptoms appear - check if agent will comply with isolation
                        if random.random() < self.isolation_compliance_rate:
                            # This agent chooses to isolate
                            agent.is_isolating = True
                            agent.memory.add_memory("behavior", "I feel sick and am now self-isolating.", day, hour)
                            events.append(f"Agent {agent.agent_id} developed symptoms and is self-isolating")
                        else:
                            # This agent doesn't isolate (essential worker, economic pressure, etc.)
                            agent.is_isolating = False
                            agent.memory.add_memory("behavior", "I feel sick but must continue working.", day, hour)
                            events.append(f"Agent {agent.agent_id} developed symptoms but continues normal activity")
                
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
        
        # Ensure initial infections are distributed across different households
        # to avoid clustering in same families
        household_ids = list(set(agent.household_id for agent in eligible_agents))

        # Try to select agents from different households
        selected_agents = []
        used_households = set()

        # First pass: one agent per household
        for agent in eligible_agents:
            if len(selected_agents) >= total_initial:
                break
            if agent.household_id not in used_households:
                selected_agents.append(agent)
                used_households.add(agent.household_id)

        # If we need more agents, select randomly from remaining
        if len(selected_agents) < total_initial:
            remaining = [a for a in eligible_agents if a not in selected_agents]
            additional = random.sample(remaining, total_initial - len(selected_agents))
            selected_agents.extend(additional)

        # Shuffle to randomize infected vs exposed assignment
        random.shuffle(selected_agents)
        
        # Seed infected agents (with pre-symptomatic period)
        for agent in selected_agents[:num_initial_infected]:
            agent.health_state = HealthState.INFECTED
            # Variable infectious period (2-4 days)
            agent.infectious_timer = random.randint(48, 96)
            agent.symptom_onset_timer = random.randint(24, 48)  # 1-2 days before symptoms
            agent.memory.add_memory("state_change", "I am initially infected (pre-symptomatic).", day, hour)

        # Seed exposed agents with variable incubation
        for agent in selected_agents[num_initial_infected:]:
            agent.health_state = HealthState.EXPOSED
            # Variable incubation period (1.5-2.5 days) - creates natural variation in peak timing
            agent.incubation_timer = random.randint(36, 60)
            agent.memory.add_memory("state_change", "I have been exposed to the disease.", day, hour)
