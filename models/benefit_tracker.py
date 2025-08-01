"""
Behavior Benefit Tracking System
Tracks economic, psychological, and social benefits/costs of agent decisions.
"""

from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple
import json


@dataclass
class DailyBenefits:
    """Daily benefit scores for an agent"""
    day: int
    economic: float = 0.0      # Income from going out vs lost opportunity
    psychological: float = 0.0  # Mental health, anxiety, isolation
    social: float = 0.0        # Social connections, community interaction
    health: float = 0.0        # Physical health impact (infection risk)
    
    @property
    def total_score(self) -> float:
        """Calculate total daily benefit score"""
        return self.economic + self.psychological + self.social + self.health
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


class BenefitTracker:
    """Tracks agent behavior benefits over time"""
    
    def __init__(self, agent_id: int):
        self.agent_id = agent_id
        self.daily_benefits: List[DailyBenefits] = []
        self.cumulative_scores = {
            'economic': 0.0,
            'psychological': 0.0, 
            'social': 0.0,
            'health': 0.0
        }
        
        # Benefit parameters (configurable)
        self.params = {
            # Economic benefits
            'work_income': 5.0,           # +5 for going out to work
            'lost_income_penalty': -3.0,  # -3 for missing work
            
            # Psychological benefits  
            'isolation_penalty': -2.0,    # -2 per day of staying home
            'anxiety_from_risk': -1.0,    # -1 when going out during epidemic
            'peace_of_mind': 1.0,         # +1 for staying safe
            
            # Social benefits
            'social_interaction': 3.0,    # +3 for meeting people
            'loneliness_penalty': -2.0,   # -2 for social isolation
            
            # Health benefits/costs
            'infection_cost': -10.0,      # -10 if infected
            'health_anxiety': -1.0,       # -1 for health worry when going out
            'staying_safe': 2.0           # +2 for avoiding risk by staying home
        }
    
    def calculate_daily_benefits(self, went_out: bool, wore_mask: bool, 
                               is_infected: bool, current_day: int,
                               days_since_last_out: int = 0) -> DailyBenefits:
        """Calculate benefits for a day based on agent's actions"""
        
        benefits = DailyBenefits(day=current_day)
        
        # Economic benefits
        if went_out:
            benefits.economic += self.params['work_income']
        else:
            benefits.economic += self.params['lost_income_penalty']
        
        # Psychological benefits
        if went_out:
            benefits.psychological += self.params['anxiety_from_risk']
        else:
            # Isolation penalty increases with consecutive days at home
            isolation_multiplier = min(days_since_last_out / 3.0, 2.0)  # Cap at 2x
            benefits.psychological += self.params['isolation_penalty'] * isolation_multiplier
            benefits.psychological += self.params['peace_of_mind']
        
        # Social benefits
        if went_out:
            benefits.social += self.params['social_interaction']
            if wore_mask:
                benefits.social *= 0.7  # Reduced social interaction with mask
        else:
            # Loneliness penalty increases over time
            loneliness_multiplier = min(days_since_last_out / 2.0, 1.5)
            benefits.social += self.params['loneliness_penalty'] * loneliness_multiplier
        
        # Health benefits
        if is_infected:
            benefits.health += self.params['infection_cost']
        elif went_out:
            benefits.health += self.params['health_anxiety']
            if wore_mask:
                benefits.health += self.params['staying_safe'] * 0.5  # Partial protection
        else:
            benefits.health += self.params['staying_safe']
        
        return benefits
    
    def record_day(self, benefits: DailyBenefits):
        """Record daily benefits and update cumulative scores"""
        self.daily_benefits.append(benefits)
        
        # Update cumulative scores
        self.cumulative_scores['economic'] += benefits.economic
        self.cumulative_scores['psychological'] += benefits.psychological
        self.cumulative_scores['social'] += benefits.social
        self.cumulative_scores['health'] += benefits.health
    
    def get_recent_trend(self, days: int = 7) -> Dict[str, float]:
        """Get average benefits over recent days"""
        if not self.daily_benefits:
            return {k: 0.0 for k in self.cumulative_scores.keys()}
        
        recent_benefits = self.daily_benefits[-days:]
        if not recent_benefits:
            return {k: 0.0 for k in self.cumulative_scores.keys()}
        
        trend = {}
        for key in self.cumulative_scores.keys():
            values = [getattr(b, key) for b in recent_benefits]
            trend[key] = sum(values) / len(values)
        
        return trend
    
    def get_memory_summary(self, days: int = 5) -> str:
        """Generate a summary for agent memory about recent quality of life"""
        if not self.daily_benefits:
            return "Starting my journey during the epidemic."
        
        recent = self.get_recent_trend(days)
        total_recent = sum(recent.values())
        
        # Generate contextual summary based on scores
        if total_recent > 5:
            mood = "feeling quite good"
        elif total_recent > 0:
            mood = "managing okay"
        elif total_recent > -5:
            mood = "struggling a bit"
        else:
            mood = "having a really tough time"
        
        # Identify main concerns
        concerns = []
        if recent['economic'] < -2:
            concerns.append("worried about money")
        if recent['psychological'] < -2:
            concerns.append("feeling isolated")
        if recent['social'] < -2:
            concerns.append("missing social connections")
        if recent['health'] < -2:
            concerns.append("concerned about health risks")
        
        concern_text = f" - {', '.join(concerns)}" if concerns else ""
        
        return f"Lately I've been {mood}{concern_text}. " + \
               f"My recent daily score average: {total_recent:.1f}"
    
    def export_data(self) -> Dict:
        """Export all benefit data for analysis"""
        return {
            'agent_id': self.agent_id,
            'daily_benefits': [b.to_dict() for b in self.daily_benefits],
            'cumulative_scores': self.cumulative_scores.copy(),
            'total_days': len(self.daily_benefits),
            'final_total_score': sum(self.cumulative_scores.values())
        }


class PopulationBenefitTracker:
    """Tracks benefits across entire population"""
    
    def __init__(self):
        self.agent_trackers: Dict[int, BenefitTracker] = {}
        self.daily_population_metrics: List[Dict] = []
    
    def get_or_create_tracker(self, agent_id: int) -> BenefitTracker:
        """Get existing tracker or create new one"""
        if agent_id not in self.agent_trackers:
            self.agent_trackers[agent_id] = BenefitTracker(agent_id)
        return self.agent_trackers[agent_id]
    
    def record_population_day(self, current_day: int):
        """Calculate and record population-wide metrics for the day"""
        if not self.agent_trackers:
            return
        
        # Calculate population averages
        day_metrics = {
            'day': current_day,
            'economic_avg': 0.0,
            'psychological_avg': 0.0,
            'social_avg': 0.0,
            'health_avg': 0.0,
            'total_avg': 0.0,
            'agent_count': len(self.agent_trackers)
        }
        
        total_scores = {'economic': 0, 'psychological': 0, 'social': 0, 'health': 0}
        
        for tracker in self.agent_trackers.values():
            if tracker.daily_benefits:
                latest = tracker.daily_benefits[-1]
                total_scores['economic'] += latest.economic
                total_scores['psychological'] += latest.psychological  
                total_scores['social'] += latest.social
                total_scores['health'] += latest.health
        
        # Calculate averages
        count = len(self.agent_trackers)
        if count > 0:
            day_metrics['economic_avg'] = total_scores['economic'] / count
            day_metrics['psychological_avg'] = total_scores['psychological'] / count
            day_metrics['social_avg'] = total_scores['social'] / count
            day_metrics['health_avg'] = total_scores['health'] / count
            day_metrics['total_avg'] = sum(total_scores.values()) / count
        
        self.daily_population_metrics.append(day_metrics)
    
    def get_quality_of_life_summary(self) -> Dict:
        """Get overall quality of life summary"""
        if not self.daily_population_metrics:
            return {}
        
        recent_days = self.daily_population_metrics[-7:]  # Last week
        
        summary = {
            'recent_economic_avg': sum(d['economic_avg'] for d in recent_days) / len(recent_days),
            'recent_psychological_avg': sum(d['psychological_avg'] for d in recent_days) / len(recent_days),
            'recent_social_avg': sum(d['social_avg'] for d in recent_days) / len(recent_days),
            'recent_health_avg': sum(d['health_avg'] for d in recent_days) / len(recent_days),
            'recent_total_avg': sum(d['total_avg'] for d in recent_days) / len(recent_days),
            'total_days_tracked': len(self.daily_population_metrics)
        }
        
        return summary
    
    def export_population_data(self) -> Dict:
        """Export all population benefit data"""
        return {
            'daily_population_metrics': self.daily_population_metrics,
            'individual_agents': {aid: tracker.export_data() 
                                for aid, tracker in self.agent_trackers.items()},
            'summary': self.get_quality_of_life_summary()
        }