"""
Simple Rule-Based Decision Maker
Just fixed probabilities - no complex logic, no policy awareness.
These are tunable parameters for experiments.
"""

import random
from typing import Dict, List, Optional
from models.memory import MemoryItem


class RuleBasedDecisionMaker:
    """
    Simple rule-based decision maker with fixed probabilities.
    No policy awareness, no trend adjustment, no complex logic.
    Just tunable probability parameters for baseline comparison.
    """
    
    def __init__(self, go_out_prob: float = 0.6, mask_prob: float = 0.3, **kwargs):
        """
        Initialize with fixed probabilities.
        
        Args:
            go_out_prob: Fixed probability of going out (default 0.6 = 60%)
            mask_prob: Fixed probability of wearing mask when going out (default 0.3 = 30%)
            **kwargs: Ignored, for compatibility
        """
        self.go_out_prob = go_out_prob
        self.mask_prob = mask_prob
        
        # Compatibility attributes for interface
        self.current_day = 0
        self.daily_decisions = {}
        self.model_name = 'rule_based'
        self.daily_sampled_agents = {}  # Always empty for rule-based
        self.cost_tracker = None  # No cost for rule-based
        
        print(f"📊 Rule-Based: go_out={go_out_prob:.0%}, mask={mask_prob:.0%}")
    
    def make_decision(self, agent_id: int, recent_memories: List[MemoryItem], 
                     current_hour: int, current_day: int, 
                     agent_attributes: Optional[Dict] = None) -> Dict[str, bool]:
        """
        Make a simple probabilistic decision.
        Same decision all day for consistency.
        """
        
        # New day? Clear decisions
        if current_day != self.current_day:
            self.current_day = current_day
            self.daily_decisions = {}
        
        # Already decided today? Return same decision
        if agent_id in self.daily_decisions:
            return self.daily_decisions[agent_id]
        
        # Simple random decision based on fixed probabilities
        go_out = random.random() < self.go_out_prob
        wear_mask = (random.random() < self.mask_prob) if go_out else False
        
        decision = {
            "go_out": go_out,
            "wear_mask": wear_mask
        }
        
        # Cache for consistency during the day
        self.daily_decisions[agent_id] = decision
        return decision
    
    def update_epidemic_context(self, infection_rate: float, day: int):
        """
        Compatibility method - simple rule-based ignores epidemic context.
        This is intentional - we want fixed behavior for baseline.
        """
        pass  # Intentionally do nothing
    
    def process_news(self, news: str):
        """Compatibility method - rule-based doesn't process news."""
        pass
    
    def generate_reflection(self, agent_id: int, decision: Dict[str, bool], 
                          outcome: str) -> Optional[str]:
        """Compatibility method - rule-based doesn't generate reflections."""
        return None
    
    def _get_client(self):
        """Compatibility method - rule-based doesn't use LLM client."""
        return None
    
    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """
        Batch decision making for efficiency.
        For rule-based, just calls make_decision for each agent.
        Returns a list in the same order as agents_data.
        """
        decisions = []
        for data in agents_data:
            agent_id = data.get('agent_id', 0)
            decision = self.make_decision(
                agent_id=agent_id,
                recent_memories=data.get('memories', []),
                current_hour=data.get('current_hour', 0),
                current_day=data.get('current_day', 0),
                agent_attributes=data.get('attributes', None)
            )
            decisions.append(decision)
        return decisions
    
    def reflect_on_day_batch(self, reflections_data: List[Dict]) -> List[Optional[str]]:
        """
        Batch reflection generation - rule-based doesn't reflect.
        Returns None for each agent.
        """
        return [None] * len(reflections_data)