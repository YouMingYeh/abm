"""
Cost-optimized LLM integration that dramatically reduces token usage.
"""

from google import genai
from google.genai import types
from typing import List, Dict
import os
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from models.memory import MemoryItem

# Pydantic is used to define response schemas for structured outputs
from pydantic import BaseModel, ValidationError

class DailyPlanSchema(BaseModel):
    """Schema returned by the LLM for an agent's daily plan."""
    go_out: bool
    wear_mask: bool

class CostOptimizedLLMDecisionMaker:
    """Cost-optimized LLM decision maker with reduced token usage."""

    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash-lite-preview-06-17"):
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        
        # Token optimization settings
        self.max_memories = 5  # Reduced from 20 to 5
        self.reflection_frequency = 0.3  # Only reflect 30% of the time
        self.batch_size = 16  # Process more agents per batch
        
        print("💰 Cost-Optimized LLM Decision Maker initialized:")
        print(f"   Max memories per agent: {self.max_memories}")
        print(f"   Reflection frequency: {self.reflection_frequency*100:.0f}%")

    def make_daily_plans_batch(self, agents_data: List[Dict]) -> List[Dict[str, bool]]:
        """Generate daily plans for a batch of agents using minimal tokens."""
        if not agents_data:
            return []

        def _process_plan(data):
            try:
                prompt_local = self._construct_minimal_prompt(data["memories"])
                response_local = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt_local,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=DailyPlanSchema,
                    ),
                )
                plan_model_local = DailyPlanSchema.model_validate_json(response_local.text)
                return {
                    "go_out": plan_model_local.go_out,
                    "wear_mask": plan_model_local.wear_mask,
                }
            except Exception as e:
                # Default fallback behavior
                return {"go_out": True, "wear_mask": True}

        plans = [None] * len(agents_data)
        with ThreadPoolExecutor(max_workers=min(self.batch_size, len(agents_data))) as executor:
            future_to_idx = {executor.submit(_process_plan, data): idx for idx, data in enumerate(agents_data)}
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                plans[idx] = future.result()
        
        return plans

    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate reflections for only a subset of agents to save tokens."""
        if not agents_data:
            return []

        import random
        
        # Only process a subset of agents for reflection
        num_to_reflect = max(1, int(len(agents_data) * self.reflection_frequency))
        agents_to_reflect = random.sample(agents_data, num_to_reflect)
        
        def _process_reflection(data):
            try:
                prompt_local = self._construct_minimal_reflection_prompt(data["summary"])
                response_local = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt_local
                )
                return response_local.text.strip()
            except Exception as e:
                return "Feeling okay about today."

        # Generate reflections for selected agents
        reflections_map = {}
        with ThreadPoolExecutor(max_workers=min(8, len(agents_to_reflect))) as executor:
            future_to_data = {executor.submit(_process_reflection, data): data for data in agents_to_reflect}
            for future in as_completed(future_to_data):
                data = future_to_data[future]
                reflections_map[data["agent_id"]] = future.result()
        
        # Fill in default reflections for non-reflected agents
        reflections = []
        for data in agents_data:
            agent_id = data["agent_id"]
            if agent_id in reflections_map:
                reflections.append(reflections_map[agent_id])
            else:
                reflections.append("Today was routine.")
        
        return reflections

    def _construct_minimal_prompt(self, recent_memories: List[MemoryItem]) -> str:
        """Construct a minimal prompt with compressed memory content."""
        
        # Limit and compress memories
        limited_memories = recent_memories[-self.max_memories:]  # Only last N memories
        
        # Compress memory content - extract only key information
        compressed_memories = []
        for mem in limited_memories:
            content = mem.content
            # Truncate long content
            if len(content) > 80:
                content = content[:80] + "..."
            compressed_memories.append(f"Day {mem.day}: {content}")
        
        memory_str = "\n".join(compressed_memories)
        
        # Minimal prompt
        return f"""Person during epidemic. Balance work/health.

Recent:
{memory_str}

Decide:
go_out: true/false (work for income?)
wear_mask: true/false (if going out?)

Consider: need money vs health risk."""

    def _construct_minimal_reflection_prompt(self, daily_summary: str) -> str:
        """Construct a minimal reflection prompt."""
        # Truncate summary if too long
        if len(daily_summary) > 100:
            daily_summary = daily_summary[:100] + "..."
            
        return f"""Today: {daily_summary}

Brief reflection (1 sentence): How do you feel?"""

    def _compress_memory_content(self, content: str) -> str:
        """Compress memory content to reduce tokens."""
        # Remove redundant phrases
        content = content.replace("Health situation seems concerning today.", "Concerning health.")
        content = content.replace("Going to work today with protection - need the income despite the risks.", "Work + mask for income.")
        content = content.replace("No income today but prioritized health - financial stress building.", "No work, stressed about money.")
        
        # Truncate if still too long
        if len(content) > 60:
            content = content[:60] + "..."
            
        return content

# Factory function to create the appropriate decision maker
def create_decision_maker(api_key: str, cost_optimized: bool = True):
    """Create either cost-optimized or standard decision maker."""
    if cost_optimized:
        return CostOptimizedLLMDecisionMaker(api_key)
    else:
        from llm.decision_maker import LLMDecisionMaker
        return LLMDecisionMaker(api_key)

def estimate_token_savings():
    """Estimate token savings from optimization."""
    print("\n💰 Token Usage Comparison:")
    print("=" * 40)
    
    # Original usage estimate
    original_memories = 20
    original_prompt_length = 200  # approx tokens
    original_total = original_memories * 30 + original_prompt_length  # 30 tokens per memory avg
    
    # Optimized usage estimate  
    optimized_memories = 5
    optimized_prompt_length = 80
    optimized_total = optimized_memories * 15 + optimized_prompt_length  # compressed memories
    
    savings_percent = (1 - optimized_total / original_total) * 100
    
    print(f"Original prompt: ~{original_total} tokens")
    print(f"Optimized prompt: ~{optimized_total} tokens")
    print(f"Token reduction: {savings_percent:.1f}%")
    print(f"Cost reduction: {savings_percent:.1f}%")
    
    return savings_percent

if __name__ == "__main__":
    estimate_token_savings()