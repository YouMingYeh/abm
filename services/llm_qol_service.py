"""
LLM-based Quality of Life Service
Collects QoL data through agent self-assessment instead of mathematical formulas.
"""

import os
import pandas as pd
from typing import List, Dict, Optional
from models.agent import Agent
from llm.qol_self_assessment import QoLSelfAssessment
from config.constants import LLM_COST_PER_CALL


class LLMQoLService:
    """Service for collecting LLM-based Quality of Life assessments"""
    
    def __init__(self, llm_decision_maker):
        """Initialize with LLM decision maker"""
        self.llm_decision_maker = llm_decision_maker
        self.qol_assessor = None
        self.daily_qol_data = []  # Store daily QoL assessments
        
        # Initialize QoL assessor if LLM is available
        if llm_decision_maker and hasattr(llm_decision_maker, 'client'):
            try:
                client = llm_decision_maker.client
                self.qol_assessor = QoLSelfAssessment(client)
                print("✅ LLM QoL Self-Assessment initialized")
            except Exception as e:
                print(f"⚠️ LLM QoL Assessment failed to initialize: {e}")
                self.qol_assessor = None
    
    def collect_final_qol(self, agents: List[Agent], final_day: int):
        """
        Collect QoL assessments at end of simulation.
        Each LLM agent reflects on their ENTIRE experience (all memories from 30 days).
        """
        if not self.qol_assessor:
            print("⚠️ No LLM QoL assessor - skipping final assessment")
            return

        # Find all agents that were EVER sampled for LLM during simulation
        llm_agents = self._get_all_llm_agents(agents)

        if not llm_agents:
            print("📊 No LLM agents found - skipping final QoL assessment")
            return

        print(f"\n📊 Final QoL Assessment: Evaluating {len(llm_agents)} LLM agents' full 30-day experience...")

        final_assessments = []
        for agent in llm_agents:
            # Get ALL memories (full simulation history)
            all_memories = agent.memory.history if hasattr(agent.memory, 'history') else []

            if all_memories:
                # Generate comprehensive QoL assessment based on entire experience
                qol_scores = self.qol_assessor.assess_quality_of_life(
                    agent.agent_id, all_memories, final_day
                )

                # Add metadata
                qol_scores['agent_id'] = agent.agent_id
                qol_scores['day'] = final_day
                qol_scores['agent_type'] = 'llm'
                qol_scores['total_memories'] = len(all_memories)

                final_assessments.append(qol_scores)

        # Store final assessments
        self.daily_qol_data = final_assessments  # Replace any existing data with final assessment

        if final_assessments:
            avg_overall = sum(a['overall'] for a in final_assessments) / len(final_assessments)
            print(f"✅ Final QoL collected from {len(final_assessments)} agents (avg overall: {avg_overall:.2f})")
        else:
            print(f"⚠️ No QoL assessments generated (agents have no memories)")

    def _get_all_llm_agents(self, agents: List[Agent]) -> List[Agent]:
        """Get all agents that were ever sampled for LLM during simulation"""
        if not self.llm_decision_maker or not hasattr(self.llm_decision_maker, 'daily_sampled_agents'):
            return []

        # Flatten all sampled IDs across all days
        all_sampled_ids = set().union(*self.llm_decision_maker.daily_sampled_agents.values())
        return [agent for agent in agents if agent.agent_id in all_sampled_ids]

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
        """Save QoL data to CSV files including qualitative descriptions"""
        os.makedirs(output_dir, exist_ok=True)

        if not self.daily_qol_data:
            # Save empty summary for rule-based agents
            summary = self.get_qol_summary()
            summary_df = pd.DataFrame([summary])
            summary_path = os.path.join(output_dir, "quality_of_life_summary.csv")
            summary_df.to_csv(summary_path, index=False)
            print(f"📊 Empty QoL summary saved (no LLM assessments)")
            return

        # Save individual assessments (includes both scores and descriptions)
        individual_df = pd.DataFrame(self.daily_qol_data)
        individual_path = os.path.join(output_dir, "quality_of_life_individual.csv")
        individual_df.to_csv(individual_path, index=False)
        print(f"📊 LLM QoL assessments saved to {individual_path}")

        # Save qualitative descriptions separately for easier analysis
        if len(individual_df) > 0 and 'economic_description' in individual_df.columns:
            descriptions_df = individual_df[['agent_id', 'day',
                                             'economic_description',
                                             'psychological_description',
                                             'social_description',
                                             'health_description']].copy()
            descriptions_path = os.path.join(output_dir, "quality_of_life_descriptions.csv")
            descriptions_df.to_csv(descriptions_path, index=False)
            print(f"📊 Qualitative QoL descriptions saved to {descriptions_path}")

        # Save summary
        summary = self.get_qol_summary()
        summary_df = pd.DataFrame([summary])
        summary_path = os.path.join(output_dir, "quality_of_life_summary.csv")
        summary_df.to_csv(summary_path, index=False)
        print(f"📊 LLM QoL summary saved to {summary_path}")

        # Save daily aggregates (scores only)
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
        qol_calls = len(self.daily_qol_data)
        return {
            'qol_calls': qol_calls,
            'estimated_cost': qol_calls * LLM_COST_PER_CALL,
            'total_assessments': qol_calls
        }