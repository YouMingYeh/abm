"""
LLM integration for the ABM simulation.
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

class LoadingIndicator:
    """Simple loading indicator for LLM operations"""
    
    def __init__(self, message: str = "🤖 Thinking"):
        self.message = message
        self.is_running = False
        self.thread = None
    
    def start(self):
        """Start the loading animation"""
        self.is_running = True
        self.thread = threading.Thread(target=self._animate)
        self.thread.daemon = True
        self.thread.start()
    
    def stop(self):
        """Stop the loading animation"""
        self.is_running = False
        if self.thread:
            self.thread.join()
        # Clear the line
        print("\r" + " " * 50 + "\r", end="", flush=True)
    
    def _animate(self):
        """Run the loading animation"""
        chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        i = 0
        while self.is_running:
            print(f"\r{self.message} {chars[i % len(chars)]}", end="", flush=True)
            time.sleep(0.1)
            i += 1

# Pydantic schema for structured LLM outputs
class DailyPlanSchema(BaseModel):
    """Schema returned by the LLM for an agent's daily plan."""

    go_out: bool
    wear_mask: bool

class LLMDecisionMaker:
    """Uses a Large Language Model to make decisions for agents."""

    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash-lite-preview-06-17"):
        # Use the new Google Gen AI SDK
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        
        # Cost optimization settings
        self.max_memories = 5  # Reduced from 20 to save tokens
        self.reflection_frequency = 0.4  # Only reflect 40% of the time
        print(f"💰 Cost optimization: max_memories={self.max_memories}, reflection_rate={self.reflection_frequency*100:.0f}%")

    def make_daily_plan(self, agent_id: int, recent_memories: List[MemoryItem]) -> Dict[str, bool]:
        """Generate a daily plan for an agent using the LLM (health state hidden)."""
        # This method now serves as a wrapper for the batch processing method.
        # It's kept for compatibility but the core logic is in make_daily_plans_batch.
        return self.make_daily_plans_batch([
            {
                "agent_id": agent_id,
                "memories": recent_memories
            }
        ])[0]

    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Generate daily plans for a batch of agents using the LLM."""
        if not agents_data:
            return []

        indicator = LoadingIndicator(f"🤖 Planning day for {len(agents_data)} agents...")
        indicator.start()
        
        def _process_plan(data):
            try:
                # Use optimized memory limit
                memory_limit = num_memories if num_memories is not None else self.max_memories
                prompt_local = self._construct_plan_prompt(data["agent_id"], data["memories"], memory_limit)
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
                print(f"Error processing LLM response for agent {data['agent_id']}: {e}")
                return {"go_out": True, "wear_mask": False}

        plans = [None] * len(agents_data)
        with ThreadPoolExecutor(max_workers=min(8, len(agents_data))) as executor:
            future_to_idx = {executor.submit(_process_plan, data): idx for idx, data in enumerate(agents_data)}
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                plans[idx] = future.result()
        
        indicator.stop()
        return plans

    def reflect_on_day(self, agent_id: int, daily_summary: str) -> str:
        """Generate a reflective thought for an agent using the LLM."""
        # Wrapper for batch processing
        return self.reflect_on_day_batch([{"agent_id": agent_id, "summary": daily_summary}])[0]

    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate reflective thoughts for a subset of agents to save tokens."""
        if not agents_data:
            return []

        import random
        
        # Only process a subset of agents for reflection to save costs
        num_to_reflect = max(1, int(len(agents_data) * self.reflection_frequency))
        agents_to_reflect = random.sample(agents_data, num_to_reflect)
        
        indicator = LoadingIndicator(f"🤔 Reflecting for {num_to_reflect}/{len(agents_data)} agents...")
        indicator.start()
        
        def _process_reflection(data):
            try:
                prompt_local = self._construct_reflection_prompt(data["agent_id"], data["summary"])
                response_local = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt_local
                )
                return response_local.text.strip()
            except Exception as e:
                print(f"Error generating reflection for agent {data['agent_id']}: {e}")
                return "Today was routine."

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
                # Use simple default reflections
                defaults = ["Today was routine.", "Feeling okay.", "Another day passed."]
                reflections.append(random.choice(defaults))
        
        indicator.stop()
        return reflections



    def _construct_plan_prompt(self, agent_id: int, recent_memories: List[MemoryItem], num_memories: int = 5) -> str:
        """
        Construct a minimal prompt for daily planning to reduce token usage.
        """
        # Limit memories and compress content
        limited_memories = recent_memories[-num_memories:] if recent_memories else []
        
        # Compress memory content - extract only essential information
        compressed_memories = []
        for mem in limited_memories:
            content = mem.content
            # Compress common phrases to save tokens
            content = content.replace("Health situation seems concerning today.", "Health concerning.")
            content = content.replace("Going to work today with protection - need the income despite the risks.", "Work+mask for income.")
            content = content.replace("No income today but prioritized health - financial stress building.", "No work, stressed.")
            
            # Truncate if too long
            if len(content) > 60:
                content = content[:60] + "..."
            
            compressed_memories.append(f"D{mem.day}: {content}")
        
        memory_str = "\n".join(compressed_memories)
        
        # Minimal prompt to reduce tokens
        return f"""Person during epidemic. Balance work/health.

Recent:
{memory_str}

Decide:
go_out: true/false (work for income?)
wear_mask: true/false (if going out?)

Consider: need money vs health risk."""



    def _construct_reflection_prompt(self, agent_id: int, daily_summary: str) -> str:
        """
        Construct a minimal reflection prompt to reduce token usage.
        """
        # Truncate summary if too long to save tokens
        if len(daily_summary) > 80:
            daily_summary = daily_summary[:80] + "..."
            
        return f"""Today: {daily_summary}

Brief feeling (1 sentence):"""
