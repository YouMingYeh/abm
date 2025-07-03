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

from models.memory import MemoryItem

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
        
        try:
            # Construct a batch of prompts
            prompts = [self._construct_plan_prompt(d["agent_id"], d["memories"], num_memories) for d in agents_data]
            
            # Send prompts to the model
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompts
            )
            
            # Process the batch response
            plans = []
            for i, part in enumerate(response.parts):
                try:
                    # Clean the response to extract the JSON part
                    cleaned_response = part.text.strip().replace('\n', '').replace('```json', '').replace('```', '')
                    plan = json.loads(cleaned_response)
                    plans.append({
                        "go_out": bool(plan.get("go_out")),
                        "wear_mask": bool(plan.get("wear_mask")),
                    })
                except (json.JSONDecodeError, AttributeError, KeyError) as e:
                    agent_id = agents_data[i]["agent_id"]
                    print(f"Error processing LLM response for agent {agent_id}: {e}")
                    # Fallback to a default plan for the specific agent
                    plans.append({"go_out": True, "wear_mask": False})
            
            return plans

        except Exception as e:
            print(f"Error in batch processing LLM request: {e}")
            # Fallback to a default plan for all agents in the batch
            return [{"go_out": True, "wear_mask": False} for _ in agents_data]
        finally:
            indicator.stop()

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
        
        try:
            prompts = [self._construct_reflection_prompt(d["agent_id"], d["summary"]) for d in agents_data]
            
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompts
            )
            
            reflections = [part.text.strip() for part in response.parts]
            return reflections

        except Exception as e:
            print(f"Error in batch processing reflections: {e}")
            return ["It was a day." for _ in agents_data]
        finally:
            indicator.stop()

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
        
        try:
            prompts = [self._construct_message_prompt(d["sender_id"], d["receiver_id"], d["memories"], max_words) for d in messages_data]
            
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompts
            )
            
            messages = [part.text.strip() for part in response.parts]
            return messages

        except Exception as e:
            print(f"Error in batch processing messages: {e}")
            return [f"Hello from the agent!" for _ in messages_data]
        finally:
            indicator.stop()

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

Decide today's plan. Consider: epidemic news, past experiences, points vs health risks.
Respond ONLY with JSON: {{"go_out": boolean, "wear_mask": boolean}}"""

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
