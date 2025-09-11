"""
LLM-based Quality of Life Service
Collects QoL data through agent self-assessment instead of mathematical formulas.
"""

import os
import pandas as pd
from typing import List, Dict, Optional
from models.agent import Agent
from llm.qol_self_assessment import QoLSelfAssessment


class LLMQoLService:
    """Service for collecting LLM-based Quality of Life assessments"""
    
    def __init__(self, llm_decision_maker):
        """Initialize with LLM decision maker"""
        self.llm_decision_maker = llm_decision_maker
        self.qol_assessor = None
        self.daily_qol_data = []  # Store daily QoL assessments
        
        # Initialize QoL assessor if LLM is available
        if llm_decision_maker and hasattr(llm_decision_maker, '_get_client'):
            try:
                client = llm_decision_maker._get_client()
                self.qol_assessor = QoLSelfAssessment(client)
                print("✅ LLM QoL Self-Assessment initialized")
            except Exception as e:
                print(f"⚠️ LLM QoL Assessment failed to initialize: {e}")
                self.qol_assessor = None
    
    def collect_daily_qol(self, agents: List[Agent], current_day: int):
        """Collect QoL assessments from LLM agents only"""
        if not self.qol_assessor:
            print("⚠️ No LLM QoL assessor - skipping assessment")
            return
        
        day_assessments = []
        llm_agent_count = 0
        
        for agent in agents:
            # Only assess LLM agents (check if they have been sampled for LLM decisions)
            if self._is_llm_agent(agent, current_day):
                llm_agent_count += 1
                
                # Get agent's memories
                memories = agent.memory.get_recent_memories(15)  # Last ~5 days
                
                if memories:  # Only assess if agent has memories
                    qol_scores = self.qol_assessor.assess_quality_of_life(
                        agent.agent_id, memories, current_day
                    )
                    
                    # Add metadata
                    qol_scores['agent_id'] = agent.agent_id
                    qol_scores['day'] = current_day
                    qol_scores['agent_type'] = 'llm'
                    
                    day_assessments.append(qol_scores)
                    
                    # Track API cost
                    if self.llm_decision_maker and hasattr(self.llm_decision_maker, 'cost_tracker'):
                        self.llm_decision_maker.cost_tracker.track_call("qol_assessment", tokens_used=200)
        
        # Store daily data
        if day_assessments:
            self.daily_qol_data.extend(day_assessments)
            print(f"📊 Day {current_day}: Collected QoL from {len(day_assessments)}/{llm_agent_count} LLM agents")
        else:
            print(f"📊 Day {current_day}: No QoL assessments (no memories or no LLM agents)")
    
    def _is_llm_agent(self, agent: Agent, current_day: int) -> bool:
        """Check if agent is using LLM decisions"""
        if not self.llm_decision_maker or not hasattr(self.llm_decision_maker, 'daily_sampled_agents'):
            return False
        
        sampled_agents = self.llm_decision_maker.daily_sampled_agents.get(current_day, set())
        return agent.agent_id in sampled_agents
    
    def get_qol_summary(self) -> Dict:
        """Get summary of QoL assessments"""
        if not self.daily_qol_data:
            return {
                'recent_economic_avg': 0.0,
                'recent_psychological_avg': 0.0, 
                'recent_social_avg': 0.0,
                'recent_health_avg': 0.0,
                'recent_total_avg': 0.0,
                'total_days_tracked': 0,
                'agent_type': 'no_llm'
            }
        
        # Calculate averages from recent assessments
        df = pd.DataFrame(self.daily_qol_data)
        
        # Get recent data (last 7 days if available)
        if 'day' in df.columns:
            max_day = df['day'].max()
            recent_df = df[df['day'] > max_day - 7]
        else:
            recent_df = df
        
        summary = {
            'recent_economic_avg': recent_df['economic'].mean() if len(recent_df) > 0 else 0.0,
            'recent_psychological_avg': recent_df['psychological'].mean() if len(recent_df) > 0 else 0.0,
            'recent_social_avg': recent_df['social'].mean() if len(recent_df) > 0 else 0.0,
            'recent_health_avg': recent_df['health'].mean() if len(recent_df) > 0 else 0.0,
            'recent_total_avg': recent_df['overall'].mean() if len(recent_df) > 0 else 0.0,
            'total_days_tracked': len(df['day'].unique()) if len(df) > 0 else 0,
            'total_assessments': len(df),
            'agent_type': 'llm'
        }
        
        return summary
    
    def save_qol_data(self, output_dir: str):
        """Save QoL data to CSV files"""
        os.makedirs(output_dir, exist_ok=True)
        
        if not self.daily_qol_data:
            # Save empty summary for rule-based agents
            summary = self.get_qol_summary()
            summary_df = pd.DataFrame([summary])
            summary_path = os.path.join(output_dir, "quality_of_life_summary.csv")
            summary_df.to_csv(summary_path, index=False)
            print(f"📊 Empty QoL summary saved (no LLM assessments)")
            return
        
        # Save individual assessments
        individual_df = pd.DataFrame(self.daily_qol_data)
        individual_path = os.path.join(output_dir, "quality_of_life_individual.csv")
        individual_df.to_csv(individual_path, index=False)
        print(f"📊 LLM QoL assessments saved to {individual_path}")
        
        # Save summary
        summary = self.get_qol_summary()
        summary_df = pd.DataFrame([summary])
        summary_path = os.path.join(output_dir, "quality_of_life_summary.csv")
        summary_df.to_csv(summary_path, index=False)
        print(f"📊 LLM QoL summary saved to {summary_path}")
        
        # Save daily aggregates
        if len(individual_df) > 0:
            daily_agg = individual_df.groupby('day').agg({
                'economic': 'mean',
                'psychological': 'mean',
                'social': 'mean',
                'health': 'mean', 
                'overall': 'mean'
            }).reset_index()
            daily_path = os.path.join(output_dir, "quality_of_life_population.csv")
            daily_agg.to_csv(daily_path, index=False)
            print(f"📊 Daily QoL population data saved to {daily_path}")
    
    def get_cost_impact(self) -> Dict:
        """Get cost impact of QoL assessments"""
        if not self.llm_decision_maker or not hasattr(self.llm_decision_maker, 'cost_tracker') or not self.llm_decision_maker.cost_tracker:
            return {'qol_calls': 0, 'estimated_cost': 0.0}
        
        cost_summary = self.llm_decision_maker.cost_tracker.get_summary()
        qol_calls = cost_summary.get('calls_by_type', {}).get('qol_assessment', 0)
        
        return {
            'qol_calls': qol_calls,
            'estimated_cost': qol_calls * 0.0004,  # Rough estimate
            'total_assessments': len(self.daily_qol_data)
        }