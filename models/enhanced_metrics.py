"""
Enhanced metrics tracking for comprehensive research data collection.
Captures individual, group, and language-level data as requested by professor.
"""

import csv
import os
import json
import statistics
from typing import List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

@dataclass
class DailyIndividualRecord:
    """Individual agent record for a single day"""
    agent_id: int
    day: int
    # Decisions
    went_out: bool
    wore_mask: bool
    # Status
    health_state: str
    is_infected: bool
    is_recovered: bool
    is_dead: bool
    # Social
    face_to_face_contacts: int
    unique_interactions: int
    # QoL components
    economic_score: float
    psychological_score: float
    social_score: float
    health_score: float
    total_qol_score: float
    # Behavior transition
    changed_go_out: bool
    changed_mask: bool

@dataclass  
class DailyGroupRecord:
    """Group-level statistics for a single day"""
    day: int
    total_agents: int
    # Behavior rates
    go_out_rate: float
    mask_wearing_rate: float
    self_isolation_rate: float
    # Health status
    susceptible_count: int
    exposed_count: int
    infected_count: int
    recovered_count: int
    dead_count: int
    # QoL statistics
    mean_qol: float
    std_qol: float
    mean_economic: float
    std_economic: float
    mean_psychological: float
    std_psychological: float
    mean_social: float
    std_social: float
    mean_health: float
    std_health: float
    # Behavior transitions
    go_out_changers: int
    mask_changers: int
    behavior_change_rate: float

@dataclass
class DailyLanguageRecord:
    """Language and reflection data for a single day"""
    day: int
    policy_style: str
    news_text: str
    reflection_count: int
    sample_reflections: List[str]  # Representative reflections
    # Future: sentiment analysis results
    avg_sentiment: float = 0.0
    anxiety_word_count: int = 0


class EnhancedMetricsTracker:
    """Comprehensive metrics tracking for research purposes"""
    
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.individual_records: List[DailyIndividualRecord] = []
        self.group_records: List[DailyGroupRecord] = []
        self.language_records: List[DailyLanguageRecord] = []
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
    
    def record_daily_data(self, agents: List, current_day: int, news_text: str, 
                         policy_style: str, reflections: List[str] = None):
        """Record comprehensive daily data across all levels"""
        
        living_agents = [a for a in agents if a.is_alive()]
        
        # Individual level records
        individual_data = []
        for agent in living_agents:
            # Get behavior transition info
            current_plan = agent.daily_plan if agent.daily_plan else {"go_out": False, "wear_mask": False}
            previous_plan = agent.previous_day_plan if hasattr(agent, 'previous_day_plan') else {"go_out": False, "wear_mask": False}
            
            changed_go_out = current_plan.get("go_out", False) != previous_plan.get("go_out", False)
            changed_mask = current_plan.get("wear_mask", False) != previous_plan.get("wear_mask", False)
            
            # Get latest QoL scores
            qol_scores = {"economic": 0, "psychological": 0, "social": 0, "health": 0, "total": 0}
            if hasattr(agent, 'benefit_tracker') and agent.benefit_tracker.daily_benefits:
                latest_benefit = agent.benefit_tracker.daily_benefits[-1]
                qol_scores = {
                    "economic": latest_benefit.economic,
                    "psychological": latest_benefit.psychological,
                    "social": latest_benefit.social,
                    "health": latest_benefit.health,
                    "total": latest_benefit.total_score
                }
            
            record = DailyIndividualRecord(
                agent_id=agent.agent_id,
                day=current_day,
                went_out=current_plan.get("go_out", False),
                wore_mask=current_plan.get("wear_mask", False),
                health_state=agent.health_state.name,
                is_infected=(agent.health_state.name == "INFECTED"),
                is_recovered=(agent.health_state.name == "RECOVERED"),
                is_dead=(agent.health_state.name == "DEAD"),
                face_to_face_contacts=getattr(agent, 'daily_contact_count', 0),
                unique_interactions=len(agent.daily_interactions),
                economic_score=qol_scores["economic"],
                psychological_score=qol_scores["psychological"],
                social_score=qol_scores["social"],
                health_score=qol_scores["health"],
                total_qol_score=qol_scores["total"],
                changed_go_out=changed_go_out,
                changed_mask=changed_mask
            )
            individual_data.append(record)
        
        self.individual_records.extend(individual_data)
        
        # Group level statistics
        if individual_data:
            total_agents = len(individual_data)
            
            # Behavior statistics
            went_out_count = sum(1 for r in individual_data if r.went_out)
            wore_mask_count = sum(1 for r in individual_data if r.wore_mask and r.went_out)
            isolating_count = sum(1 for agent in living_agents if getattr(agent, 'is_isolating', False))
            
            # Health statistics  
            health_counts = {"SUSCEPTIBLE": 0, "EXPOSED": 0, "INFECTED": 0, "RECOVERED": 0, "DEAD": 0}
            for r in individual_data:
                health_counts[r.health_state] += 1
            
            # QoL statistics
            qol_scores = [r.total_qol_score for r in individual_data]
            economic_scores = [r.economic_score for r in individual_data]
            psychological_scores = [r.psychological_score for r in individual_data]
            social_scores = [r.social_score for r in individual_data]
            health_scores = [r.health_score for r in individual_data]
            
            # Behavior change statistics
            go_out_changers = sum(1 for r in individual_data if r.changed_go_out)
            mask_changers = sum(1 for r in individual_data if r.changed_mask)
            total_changers = len(set([r.agent_id for r in individual_data if r.changed_go_out or r.changed_mask]))
            
            group_record = DailyGroupRecord(
                day=current_day,
                total_agents=total_agents,
                go_out_rate=(went_out_count / total_agents * 100),
                mask_wearing_rate=(wore_mask_count / max(went_out_count, 1) * 100),
                self_isolation_rate=(isolating_count / total_agents * 100),
                susceptible_count=health_counts["SUSCEPTIBLE"],
                exposed_count=health_counts["EXPOSED"],
                infected_count=health_counts["INFECTED"],
                recovered_count=health_counts["RECOVERED"],
                dead_count=health_counts["DEAD"],
                mean_qol=statistics.mean(qol_scores) if qol_scores else 0,
                std_qol=statistics.stdev(qol_scores) if len(qol_scores) > 1 else 0,
                mean_economic=statistics.mean(economic_scores) if economic_scores else 0,
                std_economic=statistics.stdev(economic_scores) if len(economic_scores) > 1 else 0,
                mean_psychological=statistics.mean(psychological_scores) if psychological_scores else 0,
                std_psychological=statistics.stdev(psychological_scores) if len(psychological_scores) > 1 else 0,
                mean_social=statistics.mean(social_scores) if social_scores else 0,
                std_social=statistics.stdev(social_scores) if len(social_scores) > 1 else 0,
                mean_health=statistics.mean(health_scores) if health_scores else 0,
                std_health=statistics.stdev(health_scores) if len(health_scores) > 1 else 0,
                go_out_changers=go_out_changers,
                mask_changers=mask_changers,
                behavior_change_rate=(total_changers / total_agents * 100)
            )
            
            self.group_records.append(group_record)
        
        # Language level records
        sample_reflections = []
        if reflections:
            # Take up to 5 representative reflections
            sample_reflections = [r for r in reflections[:5] if r.strip()]
        
        language_record = DailyLanguageRecord(
            day=current_day,
            policy_style=policy_style,
            news_text=news_text,
            reflection_count=len(reflections) if reflections else 0,
            sample_reflections=sample_reflections
        )
        
        self.language_records.append(language_record)
    
    def export_all_data(self):
        """Export all collected data to CSV files"""
        
        # Individual level data
        individual_path = os.path.join(self.output_dir, "enhanced_individual_data.csv")
        with open(individual_path, 'w', newline='') as f:
            if self.individual_records:
                writer = csv.DictWriter(f, fieldnames=[
                    'agent_id', 'day', 'went_out', 'wore_mask', 'health_state',
                    'is_infected', 'is_recovered', 'is_dead', 'face_to_face_contacts',
                    'unique_interactions', 'economic_score', 'psychological_score', 
                    'social_score', 'health_score', 'total_qol_score',
                    'changed_go_out', 'changed_mask'
                ])
                writer.writeheader()
                for record in self.individual_records:
                    writer.writerow({
                        'agent_id': record.agent_id,
                        'day': record.day,
                        'went_out': record.went_out,
                        'wore_mask': record.wore_mask,
                        'health_state': record.health_state,
                        'is_infected': record.is_infected,
                        'is_recovered': record.is_recovered,
                        'is_dead': record.is_dead,
                        'face_to_face_contacts': record.face_to_face_contacts,
                        'unique_interactions': record.unique_interactions,
                        'economic_score': record.economic_score,
                        'psychological_score': record.psychological_score,
                        'social_score': record.social_score,
                        'health_score': record.health_score,
                        'total_qol_score': record.total_qol_score,
                        'changed_go_out': record.changed_go_out,
                        'changed_mask': record.changed_mask
                    })
        
        # Group level data
        group_path = os.path.join(self.output_dir, "enhanced_group_data.csv")
        with open(group_path, 'w', newline='') as f:
            if self.group_records:
                writer = csv.DictWriter(f, fieldnames=[
                    'day', 'total_agents', 'go_out_rate', 'mask_wearing_rate', 'self_isolation_rate',
                    'susceptible_count', 'exposed_count', 'infected_count', 'recovered_count', 'dead_count',
                    'mean_qol', 'std_qol', 'mean_economic', 'std_economic', 'mean_psychological', 'std_psychological', 
                    'mean_social', 'std_social', 'mean_health', 'std_health',
                    'go_out_changers', 'mask_changers', 'behavior_change_rate'
                ])
                writer.writeheader()
                for record in self.group_records:
                    writer.writerow({
                        'day': record.day,
                        'total_agents': record.total_agents,
                        'go_out_rate': record.go_out_rate,
                        'mask_wearing_rate': record.mask_wearing_rate,
                        'self_isolation_rate': record.self_isolation_rate,
                        'susceptible_count': record.susceptible_count,
                        'exposed_count': record.exposed_count,
                        'infected_count': record.infected_count,
                        'recovered_count': record.recovered_count,
                        'dead_count': record.dead_count,
                        'mean_qol': record.mean_qol,
                        'std_qol': record.std_qol,
                        'mean_economic': record.mean_economic,
                        'std_economic': record.std_economic,
                        'mean_psychological': record.mean_psychological,
                        'std_psychological': record.std_psychological,
                        'mean_social': record.mean_social,
                        'std_social': record.std_social,
                        'mean_health': record.mean_health,
                        'std_health': record.std_health,
                        'go_out_changers': record.go_out_changers,
                        'mask_changers': record.mask_changers,
                        'behavior_change_rate': record.behavior_change_rate
                    })
        
        # Language level data
        language_path = os.path.join(self.output_dir, "enhanced_language_data.json")
        with open(language_path, 'w', encoding='utf-8') as f:
            language_data = []
            for record in self.language_records:
                language_data.append({
                    'day': record.day,
                    'policy_style': record.policy_style,
                    'news_text': record.news_text,
                    'reflection_count': record.reflection_count,
                    'sample_reflections': record.sample_reflections,
                    'avg_sentiment': record.avg_sentiment,
                    'anxiety_word_count': record.anxiety_word_count
                })
            json.dump(language_data, f, indent=2, ensure_ascii=False)
        
        print(f"📊 Enhanced data exported:")
        print(f"   • Individual level: {individual_path}")
        print(f"   • Group level: {group_path}")  
        print(f"   • Language level: {language_path}")