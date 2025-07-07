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

    def generate_message(self, sender_id: int, receiver_id: int, recent_memories: List[MemoryItem]) -> str:
        """Generate a message from one agent to another using the LLM."""
        # Wrapper for batch processing
        return self.generate_messages_batch([
            {
                "sender_id": sender_id,
                "receiver_id": receiver_id,
                "memories": recent_memories
            }
        ])[0]

    def generate_messages_batch(self, messages_data: List[Dict], max_words: int = 10) -> List[str]:
        """Generate messages for a batch of agents."""
        if not messages_data:
            return []

        indicator = LoadingIndicator(f"💬 Composing {len(messages_data)} messages...")
        indicator.start()
        
        messages = []
        for message_data in messages_data:
            try:
                prompt = self._construct_message_prompt(message_data["sender_id"], message_data["receiver_id"], message_data["memories"], max_words)
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt
                )
                messages.append(response.text.strip())
            except Exception as e:
                sender_id = message_data["sender_id"]
                print(f"Error generating message for agent {sender_id}: {e}")
                messages.append(f"Hello from Agent {sender_id}!")
        
        indicator.stop()
        return messages

    def _construct_plan_prompt(self, agent_id: int, recent_memories: List[MemoryItem], num_memories: int = 20) -> str:
        """
        Construct the prompt for the daily planning decision.
        """
        memory_str = "\n".join([str(mem) for mem in recent_memories])
        return f"""You are Agent {agent_id} in a life simulation.

RULES:
- Going out: +1 point per hour outside
- Staying home: 0 points
- Getting infected: -5 points penalty

Your recent memories (last {num_memories}):
{memory_str}

Decide today's plan by balancing point gains with health risks."""

    def _construct_message_prompt(self, sender_id: int, receiver_id: int, recent_memories: List[MemoryItem], max_words: int = 10) -> str:
        """
        Construct the prompt for generating a message to another agent.
        """
        memory_str = "\n".join([str(mem) for mem in recent_memories])
        return f"""You are Agent {sender_id}. Generate a short message to Agent {receiver_id}.

Your recent memories:
{memory_str}

Write a brief, natural message (max {max_words} words) about your experience, health concerns, or advice.
Examples: "Stay safe out there!", "Lots of people not wearing masks", "Feeling under the weather"

Message:"""

    def _construct_reflection_prompt(self, agent_id: int, daily_summary: str) -> str:
        """
        Construct the prompt for the end-of-day reflection.
        """
        return f"""You are Agent {agent_id}.

Today's summary: {daily_summary}

SCORING:
- Go out: +1 point/hour, Stay home: 0 points
- Getting infected: -5 points penalty

Reflect on your day in one sentence. What did you learn about balancing health risks vs earning points?"""
