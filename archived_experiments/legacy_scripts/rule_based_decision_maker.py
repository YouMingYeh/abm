"""
Rule-Based Decision Maker for Traditional ABM Baseline.
No memory, no learning - purely reactive to current epidemic state.
"""

from typing import Dict, List, Optional
import random
from models.memory import MemoryItem


class RuleBasedDecisionMaker:
    """
    Traditional ABM decision maker with fixed behavioral rules.
    Decisions based solely on current epidemic severity.
    """
    
    def __init__(self, **kwargs):
        """Initialize the rule-based decision maker."""
        # Define risk thresholds and corresponding behaviors
        self.risk_thresholds = {
            'low': 0.10,      # <10% infected
            'medium': 0.30,   # 10-30% infected
            'high': 1.0       # >30% infected
        }
        
        # Define behavioral probabilities for each risk level
        self.go_out_prob = {
            'low': 0.70,      # 70% go out in low risk
            'medium': 0.40,   # 40% go out in medium risk
            'high': 0.20      # 20% go out in high risk
        }
        
        self.mask_prob = {
            'low': 0.20,      # 20% wear masks in low risk
            'medium': 0.50,   # 50% wear masks in medium risk
            'high': 0.80      # 80% wear masks in high risk
        }
        
        # Track current epidemic context (updated by simulation)
        self.current_infection_rate = 0.0
        self.current_day = 0
        
        # Store decisions for persistence (agents keep same decision all day)
        self.daily_decisions = {}  # agent_id -> decision
        
    def _get_risk_level(self) -> str:
        """Determine current risk level based on infection rate."""
        if self.current_infection_rate < self.risk_thresholds['low']:
            return 'low'
        elif self.current_infection_rate < self.risk_thresholds['medium']:
            return 'medium'
        else:
            return 'high'
    
    def update_epidemic_context(self, infection_rate: float, day: int):
        """Update the current epidemic context."""
        self.current_infection_rate = infection_rate
        
        # Clear decisions on new day
        if day != self.current_day:
            self.current_day = day
            self.daily_decisions = {}
    
    def make_decision(self, agent_id: int, recent_memories: List[MemoryItem], 
                     current_hour: int, current_day: int, 
                     agent_attributes: Optional[Dict] = None) -> Dict[str, bool]:
        """
        Make a decision based on fixed rules and current epidemic state.
        No memory or learning involved.
        """
        # Update day if needed
        if current_day != self.current_day:
            self.current_day = current_day
            self.daily_decisions = {}
        
        # Use cached decision if already made today
        if agent_id in self.daily_decisions:
            return self.daily_decisions[agent_id]
        
        # Get current risk level
        risk_level = self._get_risk_level()
        
        # Make probabilistic decision based on risk level
        go_out = random.random() < self.go_out_prob[risk_level]
        wear_mask = random.random() < self.mask_prob[risk_level] if go_out else False
        
        decision = {
            "go_out": go_out,
            "wear_mask": wear_mask
        }
        
        # Cache decision for the day
        self.daily_decisions[agent_id] = decision
        
        return decision
    
    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Batch process daily plans using rule-based logic."""
        plans = []
        risk_level = self._get_risk_level()
        
        for data in agents_data:
            agent_id = data["agent_id"]
            
            # Check if decision already made
            if agent_id in self.daily_decisions:
                plans.append(self.daily_decisions[agent_id])
            else:
                # Make new decision
                go_out = random.random() < self.go_out_prob[risk_level]
                wear_mask = random.random() < self.mask_prob[risk_level] if go_out else False
                
                decision = {
                    "go_out": go_out,
                    "wear_mask": wear_mask
                }
                
                self.daily_decisions[agent_id] = decision
                plans.append(decision)
        
        return plans
    
    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """
        No reflection in rule-based model.
        Returns empty strings for compatibility.
        """
        return [""] * len(agents_data)
    
    def generate_news_understanding(self, agent_id: int, news: str, policy_style: str) -> str:
        """
        No personalized understanding in rule-based model.
        Returns empty string for compatibility.
        """
        return ""
    
    def generate_behavior_reason(self, agent_id: int, go_out: bool, wear_mask: bool) -> str:
        """
        No reasoning in rule-based model.
        Returns empty string for compatibility.
        """
        return ""
    
    def update_government_policy(self, policy_message: str):
        """
        Rule-based model doesn't respond to policy messages.
        Only responds to epidemic statistics.
        """
        pass
    
    def get_cost_summary(self) -> Dict:
        """Return empty cost summary (no API costs for rule-based)."""
        return {
            "total_calls": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "budget_limit": 0.0,
            "budget_remaining": 0.0,
            "budget_utilization": 0.0,
            "runtime_hours": 0.0,
            "calls_by_type": {}
        }
    
    def print_cost_summary(self):
        """Print cost summary (nothing for rule-based)."""
        print("💰 Rule-Based Model: No API costs")
    
    def generate_news_understandings_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate news understandings (empty for rule-based)."""
        return [""] * len(agents_data)
    
    def generate_behavior_reasons_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate behavior reasons (empty for rule-based)."""
        return [""] * len(agents_data)