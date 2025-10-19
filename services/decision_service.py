"""
Decision Service - Orchestrates agent decision making processes.
"""

from typing import List, Dict, Optional
from models.agent import Agent
from config.constants import MEMORY_LOOKBACK_DAYS


class DecisionService:
    """Service for managing agent decision-making processes."""
    
    def __init__(self, llm_decision_maker=None):
        self.llm_decision_maker = llm_decision_maker
    
    def process_daily_plans(self, agents: List[Agent], current_day: int) -> None:
        """Process daily plans for all agents using batch LLM processing."""
        if not self.llm_decision_maker:
            return
            
        agent_data = [
            {
                "agent_id": agent.agent_id,
                "memories": agent.memory.get_memories_last_n_days(MEMORY_LOOKBACK_DAYS, current_day)
            }
            for agent in agents
        ]
        
        if agent_data:
            batch_plans = self.llm_decision_maker.make_daily_plans_batch(agent_data)
            for agent, plan in zip(agents, batch_plans):
                agent.make_daily_plan(plan, current_day, 7, self.llm_decision_maker)
    
    def process_end_of_day_reflections(self, agents: List[Agent], current_day: int, daily_news: str = "") -> List[str]:
        """Process end-of-day reflections for all agents."""
        if not self.llm_decision_maker:
            return []

        agent_data = [
            {
                "agent_id": agent.agent_id,
                "summary": agent.get_daily_summary(current_day, 23),
                "news": daily_news  # Include today's government news for reflection
            }
            for agent in agents
        ]

        if not agent_data:
            return []

        batch_reflections = self.llm_decision_maker.reflect_on_day_batch(agent_data)

        # Update agent memories with reflections
        for agent, reflection in zip(agents, batch_reflections):
            if reflection:
                agent._update_daily_memory("reflection", reflection, current_day, 23)

        # Return valid reflections for further processing
        return [r for r in batch_reflections if r and r.strip()]