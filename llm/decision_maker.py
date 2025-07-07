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

    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = 20) -> List[Dict[str, bool]]:
        """Generate daily plans for a batch of agents using the LLM."""
        if not agents_data:
            return []

        indicator = LoadingIndicator(f"🤖 Planning day for {len(agents_data)} agents...")
        indicator.start()
        
        def _process_plan(data):
            try:
                prompt_local = self._construct_plan_prompt(data["agent_id"], data["memories"], num_memories)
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
        """Generate reflective thoughts for a batch of agents."""
        if not agents_data:
            return []

        indicator = LoadingIndicator(f"🤔 Reflecting on the day for {len(agents_data)} agents...")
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
                return "It was a day."

        reflections = [None] * len(agents_data)
        with ThreadPoolExecutor(max_workers=min(8, len(agents_data))) as executor:
            future_to_idx = {executor.submit(_process_reflection, data): idx for idx, data in enumerate(agents_data)}
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                reflections[idx] = future.result()
        
        indicator.stop()
        return reflections



    def _construct_plan_prompt(self, agent_id: int, recent_memories: List[MemoryItem], num_memories: int = 20) -> str:
        """
        Construct the prompt for the daily planning decision using natural language.
        """
        memory_str = "\n".join([str(mem) for mem in recent_memories])
        
        return f"""You are a person living in a city during an epidemic. You need to decide what to do today.

Your recent experiences and thoughts:
{memory_str}

Think about your day ahead. Consider:
- How you've been feeling lately
- What you've observed about the situation around you
- Your need to go out for work or errands
- Your health and safety concerns
- What feels right for you today

Based on your experiences and current situation, what do you decide to do today?

Please respond with your decision about:
1. Whether you'll go out today (true/false)
2. Whether you'll take extra precautions if you go out, like wearing protection (true/false)

Think like a real person making this decision - consider your needs, concerns, and what feels right based on your recent experiences."""



    def _construct_reflection_prompt(self, agent_id: int, daily_summary: str) -> str:
        """
        Construct the prompt for the end-of-day reflection using natural language.
        """
        return f"""You are reflecting on your day.

What happened today: {daily_summary}

Think about your day - what did you learn? How do you feel about the decisions you made? What are you thinking about as you look back on today?

Share your thoughts in a natural, personal way - like you're writing in a diary or talking to yourself about your day."""
