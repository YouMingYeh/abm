"""
Interaction Service - Manages agent interactions and social dynamics.
"""

import random
from typing import List, Dict, Tuple, Optional, TYPE_CHECKING
from models.agent import Agent
from models.position import Position
from models.metrics import Interaction, SimulationMetrics
from models.enums import AgentState

if TYPE_CHECKING:
    from epidemic.transmission import TransmissionEngine


class InteractionService:
    """Service for managing agent interactions and social dynamics."""
    
    def __init__(self, metrics: SimulationMetrics, transmission_engine: Optional['TransmissionEngine'] = None):
        self.metrics = metrics
        self.transmission_engine = transmission_engine
    
    def detect_and_process_interactions(self, agents: List[Agent], current_hour: int, current_day: int) -> None:
        """Detect agent interactions and process them."""
        position_groups = self._group_agents_by_position(agents)
        
        for position, agents_at_pos in position_groups.items():
            if len(agents_at_pos) >= 2:
                self._process_interaction_group(agents_at_pos, position, current_hour, current_day)
    
    def _group_agents_by_position(self, agents: List[Agent]) -> Dict[Tuple[int, int], List[Agent]]:
        """Group living agents by their current position."""
        position_agents = {}
        
        living_agents = [agent for agent in agents if agent.is_alive()]
        for agent in living_agents:
            pos_key = (agent.current_position.x, agent.current_position.y)
            if pos_key not in position_agents:
                position_agents[pos_key] = []
            position_agents[pos_key].append(agent)
        
        return position_agents
    
    def _process_interaction_group(self, agents_at_pos: List[Agent], pos_key: Tuple[int, int], 
                                 current_hour: int, current_day: int) -> None:
        """Process interactions for a group of agents at the same position."""
        position = Position(pos_key[0], pos_key[1])
        agent_ids = [agent.agent_id for agent in agents_at_pos]
        
        # Determine interaction type
        home_agents = [agent for agent in agents_at_pos if agent.state == AgentState.AT_HOME]
        interaction_type = "home_gathering" if home_agents else "outside_meeting"
        
        # Create interaction record
        interaction = Interaction(
            timestamp=f"Day {current_day}, {current_hour:02d}:00",
            hour=current_hour,
            day=current_day,
            position=position,
            agent_ids=agent_ids,
            interaction_type=interaction_type
        )
        
        # Record interaction
        self.metrics.interaction_history.append(interaction)
        self.metrics.total_interactions += 1
        
        # Update agent interaction tracking
        self._update_agent_interaction_data(agents_at_pos)
        
        # Handle disease transmission if enabled
        if self.transmission_engine:
            self._process_transmission_at_location(agents_at_pos, current_hour, current_day)
        
        # Handle message exchanges (low probability)
        self._handle_message_exchanges(agents_at_pos)
    
    def _update_agent_interaction_data(self, agents_at_pos: List[Agent]) -> None:
        """Update agent interaction data and observations."""
        for agent in agents_at_pos:
            for other_agent in agents_at_pos:
                if agent.agent_id != other_agent.agent_id:
                    agent.daily_interactions.add(other_agent.agent_id)
                    agent.daily_contact_count += 1
                    
                    # Track mask observations
                    if other_agent.daily_plan.get("wear_mask", False):
                        agent.daily_mask_observations["masked"].add(other_agent.agent_id)
                    else:
                        agent.daily_mask_observations["unmasked"].add(other_agent.agent_id)
    
    def _process_transmission_at_location(self, agents_at_pos: List[Agent], current_hour: int, current_day: int) -> None:
        """Process potential disease transmission between agents at the same location."""
        # Skip transmission for agents at home (they use household transmission instead)
        # This prevents excessive transmission in crowded homes
        if any(agent.state == AgentState.AT_HOME for agent in agents_at_pos):
            return

        for i in range(len(agents_at_pos)):
            for j in range(i + 1, len(agents_at_pos)):
                agent1, agent2 = agents_at_pos[i], agents_at_pos[j]

                # Try transmission in both directions
                event1 = self.transmission_engine.attempt_transmission(
                    agent1, agent2, current_hour, current_day
                )
                if event1:
                    self.metrics.epidemic_metrics.transmission_events.append(event1)

                event2 = self.transmission_engine.attempt_transmission(
                    agent2, agent1, current_hour, current_day
                )
                if event2:
                    self.metrics.epidemic_metrics.transmission_events.append(event2)

    def _handle_message_exchanges(self, agents_at_pos: List[Agent]) -> None:
        """Handle potential message exchanges between agents."""
        outside_agents = [agent for agent in agents_at_pos if agent.state == AgentState.OUTSIDE]
        
        # Very low probability of message exchange to manage LLM costs
        if len(outside_agents) >= 2 and random.random() < 0.001:
            # This would call LLM for message generation - currently disabled for cost control
            pass