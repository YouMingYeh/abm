"""
Optimized Rule-Based Decision Maker for Fair Comparison.
More reasonable thresholds and progressive responses.
"""

from typing import Dict, List, Optional
import random
from models.memory import MemoryItem


class RuleBasedDecisionMaker:
    """
    Optimized rule-based decision maker with more reasonable parameters.
    Designed for fair comparison with LLM approaches.
    """
    
    def __init__(self, policy_style=None, **kwargs):
        """Initialize the rule-based decision maker with policy-specific rules."""
        self.policy_style = policy_style or 'informational'
        
        # Base risk thresholds (same for all policies)
        self.risk_thresholds = {
            'very_low': 0.02,    # <2% infected
            'low': 0.05,         # 2-5% infected  
            'medium': 0.10,      # 5-10% infected
            'high': 0.20,        # 10-20% infected
            'very_high': 1.0     # >20% infected
        }
        
        # Policy-specific behavioral responses
        self.go_out_prob = self._get_policy_go_out_rates()
        self.mask_prob = self._get_policy_mask_rates()
        
    def _get_policy_go_out_rates(self):
        """Get go-out probabilities based on policy style."""
        base_rates = {
            'very_low': 0.80,
            'low': 0.65,
            'medium': 0.50,
            'high': 0.35,
            'very_high': 0.20
        }
        
        # Policy-specific adjustments
        if self.policy_style == 'fear_based':
            # Fear messaging makes people more cautious
            return {k: v * 0.7 for k, v in base_rates.items()}
        elif self.policy_style == 'authoritative':
            # Authoritative messaging increases compliance
            return {k: v * 0.8 for k, v in base_rates.items()}
        elif self.policy_style == 'advisory':
            # Advisory messaging allows more personal judgment
            return {k: v * 0.95 for k, v in base_rates.items()}
        else:  # informational
            return base_rates
    
    def _get_policy_mask_rates(self):
        """Get mask-wearing probabilities based on policy style."""
        base_rates = {
            'very_low': 0.30,    # Low mask usage when risk is low
            'low': 0.50,         # Moderate mask usage
            'medium': 0.70,      # High mask usage
            'high': 0.85,        # Very high mask usage
            'very_high': 0.95    # Universal masking
        }
        
        # Policy-specific adjustments
        if self.policy_style == 'fear_based':
            # Fear messaging increases mask compliance
            return {k: min(0.98, v * 1.2) for k, v in base_rates.items()}
        elif self.policy_style == 'authoritative':
            # Authoritative messaging increases compliance
            return {k: min(0.95, v * 1.1) for k, v in base_rates.items()}
        elif self.policy_style == 'advisory':
            # Advisory messaging moderate compliance
            return {k: v * 1.0 for k, v in base_rates.items()}
        else:  # informational
            return base_rates
        
        # Constraints (same as LLM will face)
        self.MIN_ACTIVITY = 0.10  # At least 10% must go out
        self.MAX_ACTIVITY = 0.90  # At most 90% can go out
        
        # Track current epidemic context
        self.current_infection_rate = 0.0
        self.current_day = 0
        self.daily_decisions = {}
        self.previous_infection_rate = 0.0
        self.trend_multiplier = 1.0
        
    def _get_risk_level(self) -> str:
        """Determine current risk level with more granularity."""
        if self.current_infection_rate < self.risk_thresholds['very_low']:
            return 'very_low'
        elif self.current_infection_rate < self.risk_thresholds['low']:
            return 'low'
        elif self.current_infection_rate < self.risk_thresholds['medium']:
            return 'medium'
        elif self.current_infection_rate < self.risk_thresholds['high']:
            return 'high'
        else:
            return 'very_high'
    
    def _calculate_trend_adjustment(self):
        """Simple trend awareness - adjust based on direction."""
        if self.current_day > 0:
            change = self.current_infection_rate - self.previous_infection_rate
            if change > 0.02:  # Rising fast
                self.trend_multiplier = 0.8  # More cautious
            elif change < -0.02:  # Falling fast
                self.trend_multiplier = 1.1  # Slightly less cautious
            else:
                self.trend_multiplier = 1.0
        self.previous_infection_rate = self.current_infection_rate
    
    def update_epidemic_context(self, infection_rate: float, day: int):
        """Update the current epidemic context with trend awareness."""
        self.current_infection_rate = infection_rate
        
        if day != self.current_day:
            self.current_day = day
            self.daily_decisions = {}
            self._calculate_trend_adjustment()
    
    def make_decision(self, agent_id: int, recent_memories: List[MemoryItem], 
                     current_hour: int, current_day: int, 
                     agent_attributes: Optional[Dict] = None) -> Dict[str, bool]:
        """Make a decision with constraints and trend awareness."""
        
        if current_day != self.current_day:
            self.current_day = current_day
            self.daily_decisions = {}
        
        if agent_id in self.daily_decisions:
            return self.daily_decisions[agent_id]
        
        # Get base probabilities
        risk_level = self._get_risk_level()
        base_go_out_prob = self.go_out_prob[risk_level]
        
        # Apply trend adjustment
        adjusted_go_out_prob = base_go_out_prob * self.trend_multiplier
        
        # Apply constraints
        adjusted_go_out_prob = max(self.MIN_ACTIVITY, 
                                  min(self.MAX_ACTIVITY, adjusted_go_out_prob))
        
        # Make decision
        go_out = random.random() < adjusted_go_out_prob
        wear_mask = random.random() < self.mask_prob[risk_level] if go_out else False
        
        # Add some heterogeneity (10% random variation)
        if random.random() < 0.1:
            go_out = not go_out
            if go_out:
                wear_mask = random.random() < self.mask_prob[risk_level]
        
        decision = {
            "go_out": go_out,
            "wear_mask": wear_mask
        }
        
        self.daily_decisions[agent_id] = decision
        return decision
    
    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Batch process with constraints."""
        plans = []
        risk_level = self._get_risk_level()
        
        # Calculate target go-out rate with constraints
        base_rate = self.go_out_prob[risk_level] * self.trend_multiplier
        target_rate = max(self.MIN_ACTIVITY, min(self.MAX_ACTIVITY, base_rate))
        
        # Ensure we meet minimum activity requirement
        num_must_go_out = max(int(len(agents_data) * self.MIN_ACTIVITY), 1)
        num_can_go_out = min(int(len(agents_data) * target_rate), 
                            int(len(agents_data) * self.MAX_ACTIVITY))
        
        # Randomly select who goes out
        agent_indices = list(range(len(agents_data)))
        random.shuffle(agent_indices)
        go_out_indices = set(agent_indices[:num_can_go_out])
        
        for idx, data in enumerate(agents_data):
            agent_id = data["agent_id"]
            
            if agent_id in self.daily_decisions:
                plans.append(self.daily_decisions[agent_id])
            else:
                go_out = idx in go_out_indices
                wear_mask = random.random() < self.mask_prob[risk_level] if go_out else False
                
                decision = {
                    "go_out": go_out,
                    "wear_mask": wear_mask
                }
                
                self.daily_decisions[agent_id] = decision
                plans.append(decision)
        
        return plans
    
    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """No reflection in rule-based model."""
        return [""] * len(agents_data)
    
    def generate_news_understanding(self, agent_id: int, news: str, policy_style: str) -> str:
        """No personalized understanding in rule-based model."""
        return ""
    
    def generate_behavior_reason(self, agent_id: int, go_out: bool, wear_mask: bool) -> str:
        """No reasoning in rule-based model."""
        return ""
    
    def update_government_policy(self, policy_message: str):
        """Rule-based model doesn't respond to policy messages."""
        pass
    
    def get_cost_summary(self) -> Dict:
        """Return empty cost summary (no API costs)."""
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
        print("💰 Optimized Rule-Based Model: No API costs")
    
    def generate_news_understandings_batch(self, agents_data: List[Dict]) -> List[str]:
        """No news understanding."""
        return [""] * len(agents_data)
    
    def generate_behavior_reasons_batch(self, agents_data: List[Dict]) -> List[str]:
        """No behavior reasons."""
        return [""] * len(agents_data)
    
    def process_news(self, news_content: str, current_day: int) -> str:
        """Rule-based agents don't process news content."""
        return "Rule-based agents do not process news content."
    
    def generate_reflection(self, agent_id: int, memories: List[MemoryItem], current_day: int) -> str:
        """Rule-based agents don't reflect."""
        return "Rule-based agents do not reflect on their experiences."