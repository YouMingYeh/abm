"""
Benefit Service - Manages quality of life and benefit calculations.
"""

from typing import List, Dict
from models.agent import Agent
from models.benefit_tracker import PopulationBenefitTracker


class BenefitService:
    """Service for managing agent benefits and quality of life calculations."""
    
    def __init__(self, population_tracker: PopulationBenefitTracker):
        self.population_tracker = population_tracker
    
    def sync_agent_trackers(self, agents: List[Agent]) -> None:
        """Sync individual agent benefit trackers with population tracker."""
        for agent in agents:
            if hasattr(agent, 'benefit_tracker') and agent.benefit_tracker.daily_benefits:
                if agent.agent_id not in self.population_tracker.agent_trackers:
                    self.population_tracker.agent_trackers[agent.agent_id] = agent.benefit_tracker
    
    def record_population_day(self, current_day: int) -> None:
        """Record population-level quality of life metrics for the day."""
        self.population_tracker.record_population_day(current_day)
    
    def get_population_summary(self) -> Dict:
        """Get summary of population-wide benefit metrics."""
        return self.population_tracker.get_summary()
    
    def calculate_policy_impact(self, policy_style: str) -> Dict:
        """Calculate the impact of current policy on population benefits."""
        # This could be expanded to analyze how different policies affect QoL
        summary = self.get_population_summary()
        
        return {
            "policy_style": policy_style,
            "average_qol_score": summary.get("average_total_score", 0),
            "economic_impact": summary.get("average_economic", 0),
            "social_impact": summary.get("average_social", 0),
            "psychological_impact": summary.get("average_psychological", 0),
            "health_impact": summary.get("average_health", 0)
        }