"""
LLM integration for the ABM simulation.
"""

import google.generativeai as genai
from typing import List, Dict
import os
import json

from models.memory import MemoryItem

class LLMDecisionMaker:
    """Uses a Large Language Model to make decisions for agents."""

    def __init__(self, api_key: str, model_name: str = "gemini-pro"):
        # The new client-based approach
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    def make_daily_plan(self, agent_id: int, health_state: str, recent_memories: List[MemoryItem]) -> Dict[str, bool]:
        """Generate a daily plan for an agent using the LLM."""
        prompt = self._construct_plan_prompt(agent_id, health_state, recent_memories)
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            # Clean the response to extract the JSON part
            cleaned_response = response.text.strip().replace('\n', '').replace('```json', '').replace('```', '')
            plan = json.loads(cleaned_response)
            return {
                "go_out": bool(plan.get("go_out")),
                "wear_mask": bool(plan.get("wear_mask")),
            }
        except (json.JSONDecodeError, AttributeError, KeyError) as e:
            print(f"Error processing LLM response for agent {agent_id}: {e}")
            # Fallback to a default plan
            return {"go_out": True, "wear_mask": False}

    def reflect_on_day(self, agent_id: int, daily_summary: str) -> str:
        """Generate a reflective thought for an agent using the LLM."""
        prompt = self._construct_reflection_prompt(agent_id, daily_summary)
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"Error generating reflection for agent {agent_id}: {e}")
            return "It was a day."

    def _construct_plan_prompt(self, agent_id: int, health_state: str, recent_memories: List[MemoryItem]) -> str:
        """
        Construct the prompt for the daily planning decision.
        """
        memory_str = "\n".join([str(mem) for mem in recent_memories])
        return f"""
        You are an agent in a life simulation. Your ID is {agent_id}.
        Your current health state is: {health_state}.

        Here are your recent memories:
        {memory_str}

        Based on your health and memories, decide your plan for today.
        Should you go out to work and earn points, or stay home?
        Should you wear a mask if you go out?

        Respond with ONLY a JSON object in the format:
        {{"go_out": boolean, "wear_mask": boolean}}
        """

    def _construct_reflection_prompt(self, agent_id: int, daily_summary: str) -> str:
        """
        Construct the prompt for the end-of-day reflection.
        """
        return f"""
        You are agent {agent_id}.
        Today, you experienced the following:
        {daily_summary}

        Reflect on your day in one sentence. What did you learn?
        """
