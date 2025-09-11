"""
Hybrid LLM + Rule-based Decision Maker.
Uses LLM for sampled agents and rule-based fallback for others.
This creates a realistic mix of thoughtful and reactive behaviors.
"""

from typing import Dict, List, Optional, Set
import random
from datetime import datetime
import os
from dataclasses import dataclass
import google.genai as genai
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import time

from models.memory import MemoryItem
from llm.qol_self_assessment import QoLSelfAssessment
from llm.rule_based_decision_maker import RuleBasedDecisionMaker


class CostTracker:
    """Cost tracking for the decision maker"""
    
    def __init__(self, budget_limit: float = 1000.0):
        self.budget_limit = budget_limit
        self.total_calls = 0
        self.total_tokens = 0
        self.total_cost = 0.0
        self.calls_by_type = {"llm": 0, "reflection": 0}
        self.start_time = datetime.now()
        self.cost_per_1k_tokens = 0.002  # Gemini Flash estimated cost
        
    def track_call(self, call_type: str, tokens_used: int = 150):
        """Track a call with token usage"""
        self.total_calls += 1
        self.total_tokens += tokens_used
        self.calls_by_type[call_type] = self.calls_by_type.get(call_type, 0) + 1
        
        call_cost = (tokens_used / 1000) * self.cost_per_1k_tokens
        self.total_cost += call_cost
        
        if self.total_cost > self.budget_limit * 0.8 and self.total_cost - call_cost <= self.budget_limit * 0.8:
            print(f"⚠️  Budget Alert: ${self.total_cost:.2f} / ${self.budget_limit:.2f} used ({self.total_cost/self.budget_limit:.1%})")
        
        return call_cost
    
    def get_summary(self) -> Dict:
        """Get cost tracking summary"""
        runtime = (datetime.now() - self.start_time).total_seconds() / 3600
        
        return {
            "total_calls": self.total_calls,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "budget_limit": self.budget_limit,
            "budget_remaining": self.budget_limit - self.total_cost,
            "budget_utilization": self.total_cost / self.budget_limit if self.budget_limit > 0 else 0,
            "runtime_hours": runtime,
            "calls_by_type": self.calls_by_type
        }
    
    def print_summary(self):
        """Print cost summary"""
        summary = self.get_summary()
        
        print(f"💰 Cost Summary")
        print("=" * 35)
        print(f"Total API calls: {summary['total_calls']:,}")
        print(f"Total tokens: {summary['total_tokens']:,}")
        print(f"Total cost: ${summary['total_cost']:.4f}")
        print(f"Budget remaining: ${summary['budget_remaining']:.4f}")
        print(f"Budget utilization: {summary['budget_utilization']:.1%}")
        print(f"\nCalls by type:")
        for call_type, count in summary['calls_by_type'].items():
            print(f"  - {call_type}: {count:,}")


class SampledDecisionMaker:
    """
    Hybrid decision maker: LLM for sampled agents, rule-based for others.
    This creates a realistic mix where some agents think deeply (LLM) 
    while others follow simpler behavioral rules.
    """
    
    def __init__(self, api_key: str, sample_size: int = 10, budget_limit: float = 1000.0, 
                 enable_reflection: bool = True, go_out_prob: float = 0.6, mask_prob: float = 0.3):
        """
        Initialize the hybrid decision maker.
        
        Args:
            api_key: Google API key
            sample_size: Number of agents to sample for LLM (default 10)
            budget_limit: Maximum budget for API calls
            enable_reflection: Enable reflective thinking (for ablation study)
            go_out_prob: Fixed probability for rule-based going out
            mask_prob: Fixed probability for rule-based mask wearing
        """
        self.api_key = api_key
        self.sample_size = sample_size
        self.cost_tracker = CostTracker(budget_limit)
        self.current_day = 0
        self.daily_sampled_agents = {}  # day -> set of agent_ids
        self.agent_last_decisions = {}  # agent_id -> last decision
        self.enable_reflection = enable_reflection  # Flag for ablation study
        
        # Configure Google AI
        self.api_key_stored = api_key  # Store for thread-local clients
        self.model_name = 'gemini-2.5-flash-lite'  # Always use the newest flash model
        self._thread_local = threading.local()
        
        # Initialize QoL assessor (will use same LLM client)
        self.qol_assessor = None  # Lazy initialization
        
        # Initialize rule-based fallback for non-sampled agents
        self.rule_based_fallback = RuleBasedDecisionMaker(
            go_out_prob=go_out_prob,
            mask_prob=mask_prob
        )
        
        reflection_status = "WITH reflection" if enable_reflection else "NO reflection"
        print(f"🔬 Sampling Mode: {sample_size} agents use LLM per day ({reflection_status})")
        print(f"💰 Budget limit: ${budget_limit:.2f}")
    
    def make_decision(self, agent_id: int, recent_memories: List[MemoryItem], 
                     current_hour: int, current_day: int, 
                     agent_attributes: Optional[Dict] = None) -> Dict[str, bool]:
        """Make a decision using LLM for sampled agents, rule-based for others."""
        
        # Sample agents for new day if needed
        if current_day != self.current_day:
            self.current_day = current_day
            # Will be properly sampled when batch is called
            self._sample_agents_for_day(current_day)
        
        # Check if agent is sampled for LLM
        if agent_id in self.daily_sampled_agents.get(current_day, set()):
            # Use LLM for sampled agents
            decision = self._make_llm_decision(agent_id, recent_memories, current_hour, current_day)
            self.cost_tracker.track_call("llm", tokens_used=150)
        else:
            # Use rule-based fallback for non-sampled agents
            # This ensures they still respond to epidemic conditions
            decision = self.rule_based_fallback.make_decision(
                agent_id, recent_memories, current_hour, current_day, agent_attributes
            )
        
        # Store decision for tracking
        self.agent_last_decisions[agent_id] = decision.copy()
        return decision
    
    def update_epidemic_context(self, infection_rate: float, day: int):
        """Update epidemic context for rule-based fallback."""
        self.rule_based_fallback.update_epidemic_context(infection_rate, day)
    
    def _sample_agents_for_day(self, day: int, total_agents: int = None):
        """Randomly sample agents for LLM decisions on this day"""
        # Get all agent IDs from last decisions (assumes all agents have been seen)
        all_agent_ids = list(self.agent_last_decisions.keys())
        if len(all_agent_ids) < self.sample_size:
            # First day or not enough agents yet - use total_agents if provided
            if total_agents:
                all_agent_ids = list(range(total_agents))
            else:
                # Fallback: sample from whatever agents we have
                all_agent_ids = list(range(max(self.sample_size, 100)))
        
        # Sample agents
        sample_count = min(self.sample_size, len(all_agent_ids))
        sampled_ids = set(random.sample(all_agent_ids, sample_count))
        self.daily_sampled_agents[day] = sampled_ids
        
        if sample_count > 0:
            print(f"\n📊 Day {day}: Sampled {sample_count} agents for LLM decisions")
    
    def _get_client(self):
        """Get thread-local client"""
        if not hasattr(self._thread_local, 'client'):
            self._thread_local.client = genai.Client(api_key=self.api_key_stored)
        return self._thread_local.client
    
    def _make_llm_decision(self, agent_id: int, recent_memories: List[MemoryItem], 
                          current_hour: int, current_day: int) -> Dict[str, bool]:
        """Make decision using LLM"""
        
        try:
            # Rate limiting removed - using paid tier with higher quota
            
            prompt = self._construct_realistic_prompt(recent_memories, current_hour, current_day)
            
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    "temperature": 0.7,
                    "max_output_tokens": 50,
                }
            )
            
            # Parse response - expect JSON format
            response_text = response.text.strip()
            
            # Extract boolean values from response
            go_out = "true" in response_text.lower() or "go out: true" in response_text.lower()
            if "go_out\": true" in response_text or "go_out\":true" in response_text:
                go_out = True
            elif "go_out\": false" in response_text or "go_out\":false" in response_text:
                go_out = False
            
            wear_mask = False
            if go_out:  # Only check mask if going out
                if "wear_mask\": true" in response_text or "wear_mask\":true" in response_text:
                    wear_mask = True
                elif "true" in response_text.lower() and "mask" in response_text.lower():
                    wear_mask = True
            
            return {
                "go_out": go_out,
                "wear_mask": wear_mask
            }
            
        except Exception as e:
            error_msg = str(e)
            if len(error_msg) > 200:
                print(f"🔧 LLM decision error for agent {agent_id}: {error_msg[:100]}")
            
            # Conservative fallback
            return {"go_out": False, "wear_mask": True}
    
    def _construct_realistic_prompt(self, recent_memories: List[MemoryItem], 
                                  current_hour: int, current_day: int) -> str:
        """Construct prompt that encourages realistic decisions"""
        
        # Get memories from last 3 days
        three_days_ago = current_day - 3
        recent_3day_memories = [m for m in recent_memories if m.day >= three_days_ago]
        
        # Compress memories
        memory_str = ""
        for mem in recent_3day_memories:
            content = mem.content[:100] + "..." if len(mem.content) > 100 else mem.content
            memory_str += f"- Day {mem.day}: {content}\n"
        
        if not memory_str:
            memory_str = "- No recent memories\n"
        
        prompt = f"""You are a person making daily decisions during an epidemic.
Time: Day {current_day}, {current_hour:02d}:00

Recent memories:
{memory_str}

Decide whether to:
1. Go out today (for work, errands, etc.)
2. Wear a mask if going out

Consider the epidemic situation from your memories and your need to maintain daily life.
Respond with JSON only: {{"go_out": true/false, "wear_mask": true/false}}"""
        
        return prompt
    
    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Batch process daily plans with sampling and parallel LLM calls."""
        if not agents_data:
            return []
        
        # Extract current day from first agent's memories
        if agents_data[0].get("memories"):
            self.current_day = agents_data[0]["memories"][-1].day if agents_data[0]["memories"] else 0
        
        # Sample agents for this day
        total_agents = len(agents_data)
        self._sample_agents_for_day(self.current_day, total_agents)
        sampled_ids = self.daily_sampled_agents[self.current_day]
        
        # Prepare result list with indices
        plans = [None] * len(agents_data)
        
        # Separate sampled and non-sampled agents
        sampled_tasks = []
        for idx, data in enumerate(agents_data):
            agent_id = data["agent_id"]
            if agent_id in sampled_ids:
                sampled_tasks.append((idx, data))
            else:
                # Use persistence for non-sampled
                if agent_id in self.agent_last_decisions:
                    plan = self.agent_last_decisions[agent_id].copy()
                else:
                    plan = {"go_out": random.random() < 0.7, "wear_mask": random.random() < 0.3}
                plans[idx] = plan
                self.agent_last_decisions[agent_id] = plan.copy()
        
        # Sequential LLM calls for sampled agents (rate limited)
        if sampled_tasks:
            for idx, data in sampled_tasks:
                agent_id = data["agent_id"]
                try:
                    plan = self._make_llm_decision(
                        agent_id,
                        data["memories"],
                        7,
                        self.current_day
                    )
                    plans[idx] = plan
                    self.agent_last_decisions[agent_id] = plan.copy()
                except Exception as e:
                    print(f"🔧 LLM error for agent {agent_id}: {str(e)[:50]}")
                    # Fallback plan
                    plan = {"go_out": False, "wear_mask": True}
                    plans[idx] = plan
                    self.agent_last_decisions[agent_id] = plan.copy()
        
        llm_count = len(sampled_tasks)
        if llm_count > 0:
            print(f"  → {llm_count} sequential LLM calls, {len(agents_data) - llm_count} using persistence")
        return plans
    
    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate reflections using LLM only for sampled agents with parallel calls."""
        if not agents_data:
            return []
        
        # Check if reflection is enabled (for ablation study)
        if not self.enable_reflection:
            # No reflection when disabled
            return [""] * len(agents_data)
        
        sampled_ids = self.daily_sampled_agents.get(self.current_day, set())
        
        # Prepare result list
        reflections = [""] * len(agents_data)
        
        # Collect sampled agents
        sampled_tasks = []
        for idx, data in enumerate(agents_data):
            agent_id = data.get("agent_id", 0)
            if agent_id in sampled_ids:
                sampled_tasks.append((idx, data))
        
        # Sequential LLM calls for reflections (rate limited)
        if sampled_tasks:
            for idx, data in sampled_tasks:
                try:
                    reflection = self._generate_llm_reflection(data)
                    reflections[idx] = reflection
                    self.cost_tracker.track_call("reflection", tokens_used=100)
                except Exception as e:
                    print(f"🔧 Reflection error: {str(e)[:50]}")
                    reflections[idx] = ""
        
        reflection_count = len(sampled_tasks)
        if reflection_count > 0:
            print(f"  → Generated {reflection_count} sequential reflections for sampled agents")
        
        return reflections
    
    def _generate_llm_reflection(self, agent_data: Dict) -> str:
        """Generate reflection using LLM"""
        try:
            # Rate limiting removed - using paid tier with higher quota
            
            summary = agent_data.get("summary", "No specific events today")
            agent_id = agent_data.get("agent_id", 0)
            went_out = "went out" in summary.lower()
            
            prompt = f"""You are a person reflecting on your day during an epidemic.

Today: {summary}

Reflect on the trade-off between economic needs (work, income, social connections) vs health safety.
Write 1-2 sentences about how you feel about your choices today."""
            
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    "temperature": 0.8,
                    "max_output_tokens": 60,
                }
            )
            
            return response.text.strip()
            
        except Exception as e:
            print(f"🔧 Reflection error for Agent {agent_id}: {str(e)}")
            print(f"   Summary was: {summary}")
            print(f"   API key available: {bool(self.api_key)}")
            import traceback
            traceback.print_exc()
            return "Balancing health and economic needs remains challenging."
    
    def generate_news_understanding(self, agent_id: int, news: str, policy_style: str) -> str:
        """Generate personalized understanding of news based on policy style"""
        try:
            style_prompts = {
                "authoritative": "The government is giving strict orders.",
                "advisory": "The government is making suggestions.",
                "fear_based": "The government is emphasizing dangers.",
                "informational": "The government is sharing information."
            }
            
            prompt = f"""You are person {agent_id} hearing today's news.
News: {news}
{style_prompts.get(policy_style, "")}

Write ONE sentence about how you understand/feel about this news."""
            
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    "temperature": 0.7,
                    "max_output_tokens": 30,
                }
            )
            
            return response.text.strip()
            
        except Exception as e:
            return "I need to pay attention to today's announcement."
    
    def generate_behavior_reason(self, agent_id: int, go_out: bool, wear_mask: bool) -> str:
        """Generate reason for today's behavior decision"""
        try:
            behavior = f"{'going out' if go_out else 'staying home'}"
            if go_out and wear_mask:
                behavior += " with mask"
            elif go_out:
                behavior += " without mask"
            
            prompt = f"""You are person {agent_id} explaining your decision.
Decision: {behavior}

Write ONE sentence explaining why you made this choice."""
            
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    "temperature": 0.7,
                    "max_output_tokens": 30,
                }
            )
            
            return response.text.strip()
            
        except Exception as e:
            return "I made the best decision I could given the circumstances."
    
    def update_government_policy(self, policy_message: str):
        """Update based on government policy"""
        # No special handling needed for pure LLM approach
        pass
    
    def get_cost_summary(self) -> Dict:
        """Get cost tracking summary"""
        return self.cost_tracker.get_summary()
    
    def print_cost_summary(self):
        """Print cost summary"""
        self.cost_tracker.print_summary()
    
    def assess_agent_qol(self, agent_id: int, memories: List[MemoryItem], 
                        current_day: int) -> Dict[str, float]:
        """
        Assess Quality of Life for an LLM agent through self-assessment.
        Only works for agents that have been using LLM decisions.
        """
        # Initialize QoL assessor if needed
        if self.qol_assessor is None:
            client = self._get_client()
            self.qol_assessor = QoLSelfAssessment(client)
        
        # Only assess if agent has been using LLM
        if agent_id in self.daily_sampled_agents.get(current_day, set()):
            qol_scores = self.qol_assessor.assess_quality_of_life(
                agent_id, memories, current_day
            )
            self.cost_tracker.track_call("reflection", tokens_used=200)
            return qol_scores
        else:
            # Non-LLM agents don't get QoL assessment
            return {
                'economic': None,
                'psychological': None,
                'social': None,
                'health': None,
                'overall': None,
                'explanation': "Rule-based agent - no self-assessment available"
            }
    
    def generate_news_understandings_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate news understandings for multiple agents"""
        understandings = []
        
        for data in agents_data:
            agent_id = data['agent_id']
            news = data['news']
            policy_style = data.get('policy_style', 'informational')
            
            # Only sampled agents get LLM understanding
            if agent_id in self.daily_sampled_agents.get(self.current_day, set()):
                understanding = self.generate_news_understanding(agent_id, news, policy_style)
                self.cost_tracker.track_call("news_understanding", tokens_used=50)
            else:
                understanding = ""
            
            understandings.append(understanding)
        
        return understandings
    
    def generate_behavior_reasons_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate behavior reasons for multiple agents"""
        reasons = []
        
        for data in agents_data:
            agent_id = data['agent_id']
            go_out = data['go_out']
            wear_mask = data['wear_mask']
            
            # Only sampled agents get LLM reasons
            if agent_id in self.daily_sampled_agents.get(self.current_day, set()):
                reason = self.generate_behavior_reason(agent_id, go_out, wear_mask)
                self.cost_tracker.track_call("behavior_reason", tokens_used=50)
            else:
                reason = ""
            
            reasons.append(reason)
        
        return reasons