"""
Interval-based LLM Decision Maker.
Runs ALL 100 agents every N days (default: 5 days).
"""

from typing import Dict, List
import random
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from models.memory import MemoryItem
from llm.qol_self_assessment import QoLSelfAssessment
from llm.llm_client import LLMClient
from config.constants import (
    LLM_PROVIDER,
    LLM_MODEL_NAME,
    LLM_DECISION_TEMPERATURE,
    LLM_DECISION_MAX_TOKENS,
    LLM_REFLECTION_TEMPERATURE,
    LLM_REFLECTION_MAX_TOKENS,
    DEFAULT_SAMPLE_SIZE,
    MEMORY_LOOKBACK_DAYS,
    MAX_MEMORY_CONTENT_LENGTH,
)


class IntervalDecisionMaker:
    """
    Interval-based decision maker: Runs ALL agents via LLM every N days.
    Between intervals, agents maintain their previous decisions.
    """

    def __init__(self, api_key: str, sample_size: int = DEFAULT_SAMPLE_SIZE,
                 enable_reflection: bool = True, go_out_prob: float = 0.6, mask_prob: float = 0.3,
                 random_seed: int = None, sampling_interval: int = 5):
        """Initialize the hybrid decision maker.

        Args:
            sampling_interval: Every N days, all agents use LLM. Between sampling days,
                              agents maintain their previous decisions. Default is 5 days.
            sample_size: Legacy parameter, kept for backward compatibility (not used).
            go_out_prob: Fallback probability for initial decisions.
            mask_prob: Fallback probability for initial decisions.
        """
        self.enable_reflection = enable_reflection
        self.sampling_interval = sampling_interval
        self.current_day = 0
        self.daily_sampled_agents = {}
        self.agent_last_decisions = {}
        self.call_count = 0
        self.total_agents = 100  # Will be updated on first sample

        # Fallback probabilities for initial decisions
        self.go_out_prob = go_out_prob
        self.mask_prob = mask_prob

        # Fix random seed for reproducibility
        if random_seed is not None:
            random.seed(random_seed)
            print(f"   Random seed set: {random_seed}")

        # Unified LLM client (supports Gemini and OpenAI)
        self.client = LLMClient(provider=LLM_PROVIDER, api_key=api_key, model_name=LLM_MODEL_NAME)

        # Lazy init QoL assessor
        self.qol_assessor = None

        reflection_status = "WITH reflection" if enable_reflection else "NO reflection"
        print(f"🔬 Sampling Strategy: ALL agents use LLM every {sampling_interval} days ({reflection_status})")
        print(f"   Between sampling days, agents maintain previous decisions")

    def update_epidemic_context(self, infection_rate: float, day: int):
        """Update epidemic context (no-op for LLM-based decision maker)."""
        pass  # LLM decisions don't use simple infection rate thresholds

    def _sample_agents_for_day(self, day: int, total_agents: int = None):
        """Sample agents for LLM decisions based on sampling interval."""

        # Update total agents count if provided
        if total_agents:
            self.total_agents = total_agents

        # Determine if this is a sampling day (Day 0, 5, 10, 15, ...)
        is_sampling_day = (day % self.sampling_interval == 0)

        if is_sampling_day:
            # Sample ALL agents on sampling days
            all_agent_ids = list(range(self.total_agents))
            self.daily_sampled_agents[day] = set(all_agent_ids)
            print(f"\n📊 Day {day}: FULL SAMPLING - All {len(all_agent_ids)} agents using LLM")
        else:
            # Non-sampling days: no agents use LLM (they maintain previous decisions)
            self.daily_sampled_agents[day] = set()
            print(f"\n📊 Day {day}: Maintenance day - Agents keeping previous decisions")

    def _make_llm_decision(self, agent_id: int, recent_memories: List[MemoryItem],
                          current_hour: int, current_day: int) -> Dict[str, bool]:
        """Make decision using LLM with proper JSON parsing."""

        try:
            prompt = self._construct_prompt(recent_memories, current_hour, current_day)

            response_text = self.client.generate(
                prompt,
                temperature=LLM_DECISION_TEMPERATURE,
                max_tokens=LLM_DECISION_MAX_TOKENS,
            )

            # Parse JSON response
            return self._parse_decision(response_text)

        except Exception as e:
            print(f"⚠️  LLM error (agent {agent_id}): {str(e)[:50]}")
            return {"go_out": False, "wear_mask": True}  # Safe fallback

    def _parse_decision(self, response_text: str) -> Dict[str, bool]:
        """Parse LLM response to decision dict."""
        import re

        # Try JSON parsing first
        try:
            json_match = re.search(r'\{[^}]*"go_out"[^}]*\}', response_text, re.IGNORECASE)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    "go_out": bool(data.get("go_out", False)),
                    "wear_mask": bool(data.get("wear_mask", False))
                }
        except (json.JSONDecodeError, KeyError, AttributeError):
            pass  # Fall through to string matching

        # Fallback: string matching
        go_out = "go_out" in response_text.lower() and "true" in response_text.lower()
        wear_mask = "wear_mask" in response_text.lower() and "true" in response_text.lower()
        return {"go_out": go_out, "wear_mask": wear_mask}

    def _construct_prompt(self, recent_memories: List[MemoryItem],
                         current_hour: int, current_day: int) -> str:
        """Construct decision prompt."""

        # Get recent memories (last N days)
        cutoff_day = current_day - MEMORY_LOOKBACK_DAYS
        recent = [m for m in recent_memories if m.day >= cutoff_day]

        # Format memories
        memory_str = ""
        for mem in recent:
            content = mem.content[:MAX_MEMORY_CONTENT_LENGTH]
            memory_str += f"- Day {mem.day}: {content}\n"

        if not memory_str:
            memory_str = "- No recent memories\n"

        return f"""You are a realistic person during an epidemic. Day {current_day}, {current_hour:02d}:00

Recent memories:
{memory_str}

Consider ALL of these factors when making your decision:

HEALTH RISKS:
- Current infection trends (is the epidemic getting worse or better?)
- Your exposure risk from going out vs staying home

ECONOMIC NEEDS:
- You need to work to earn income and pay bills
- Staying home indefinitely will cause financial hardship
- Government policies about work requirements

SOCIAL & MENTAL HEALTH:
- Prolonged isolation causes loneliness and psychological stress
- Social connections are important for wellbeing
- Balance safety with maintaining relationships

GOVERNMENT GUIDANCE:
- What is the government recommending or requiring?
- Are protective measures available (masks)?

Make a realistic decision that balances health safety with economic and social needs. You can change your behavior based on changing circumstances, but avoid erratic daily flip-flopping.

Respond in JSON format ONLY:
{{"go_out": true/false, "wear_mask": true/false}}"""

    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Batch process daily plans with parallel LLM calls."""
        if not agents_data:
            return []

        # Extract current day
        if agents_data[0].get("memories"):
            self.current_day = agents_data[0]["memories"][-1].day if agents_data[0]["memories"] else 0

        # Sample agents for this day
        self._sample_agents_for_day(self.current_day, len(agents_data))
        sampled_ids = self.daily_sampled_agents[self.current_day]

        # Initialize results dict for all agents
        results = {}

        # Separate sampled vs non-sampled agents
        sampled_agents = [(i, data) for i, data in enumerate(agents_data) if data["agent_id"] in sampled_ids]

        # Process non-sampled agents first (fast, no LLM)
        for i, data in enumerate(agents_data):
            agent_id = data["agent_id"]
            if agent_id not in sampled_ids:
                plan = self.agent_last_decisions.get(
                    agent_id,
                    {"go_out": random.random() < self.go_out_prob,
                     "wear_mask": random.random() < self.mask_prob}
                )
                results[i] = plan
                self.agent_last_decisions[agent_id] = plan.copy()

        # Process sampled agents in parallel (LLM calls)
        if sampled_agents:
            def process_agent(idx_data):
                idx, data = idx_data
                agent_id = data["agent_id"]
                try:
                    plan = self._make_llm_decision(agent_id, data["memories"], 7, self.current_day)
                except:
                    plan = {"go_out": False, "wear_mask": True}
                return idx, agent_id, plan

            # Use 10 parallel workers for LLM calls
            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = [executor.submit(process_agent, item) for item in sampled_agents]
                for future in as_completed(futures):
                    idx, agent_id, plan = future.result()
                    results[idx] = plan
                    self.agent_last_decisions[agent_id] = plan.copy()
                    self.call_count += 1

        # Build ordered plans list
        plans = [results[i] for i in range(len(agents_data))]

        if sampled_ids:
            print(f"  → {len(sampled_ids)} LLM calls (parallel), {len(agents_data) - len(sampled_ids)} using persistence")
        return plans

    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate reflections (LLM for ALL agents on day BEFORE sampling day) with parallel calls."""
        if not agents_data or not self.enable_reflection:
            return [""] * len(agents_data)

        # Check if tomorrow is a sampling day
        tomorrow = self.current_day + 1
        is_reflection_day = (tomorrow % self.sampling_interval == 0)

        if not is_reflection_day:
            # Not a reflection day, return empty strings
            return [""] * len(agents_data)

        # Reflection day: Generate reflections for ALL agents in parallel
        print(f"\n🤔 Day {self.current_day}: REFLECTION DAY - All {len(agents_data)} agents reflecting (preparing for Day {tomorrow} sampling)")

        results = {}

        def process_reflection(idx_data):
            idx, data = idx_data
            try:
                reflection = self._generate_reflection(data)
                return idx, reflection, None
            except Exception as e:
                return idx, "", str(e)[:50]

        # Use 10 parallel workers for reflections
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(process_reflection, (i, data)) for i, data in enumerate(agents_data)]
            for future in as_completed(futures):
                idx, reflection, error = future.result()
                results[idx] = reflection
                if reflection:
                    self.call_count += 1
                elif error:
                    print(f"⚠️  Reflection error for agent {agents_data[idx].get('agent_id', '?')}: {error}")

        # Build ordered reflections list
        reflections = [results[i] for i in range(len(agents_data))]

        reflection_count = sum(1 for r in reflections if r)
        print(f"  → {reflection_count} reflections generated (parallel)")

        return reflections

    def _generate_reflection(self, agent_data: Dict) -> str:
        """Generate rich, detailed reflection using LLM."""
        try:
            summary = agent_data.get("summary", "No specific events")
            news = agent_data.get("news", "No government announcement")

            prompt = f"""You are reflecting deeply on your day during an epidemic.

Today's events: {summary}
Government announcement: {news}

Write a rich, personal reflection (3-5 sentences) covering:
1. Your observations: What did you notice about people around you today? (masks, behaviors, crowd size)
2. Your emotions: How do you feel emotionally? (anxious, frustrated, relieved, conflicted, etc.)
3. Your opinion on government policy: Do you think the government's approach is helpful? Too strict? Not enough?
4. Your future plans: Are you considering changing your behavior tomorrow? Why or why not?

Be authentic and specific to your experiences today. Express your personal thoughts and feelings naturally."""

            response_text = self.client.generate(
                prompt,
                temperature=LLM_REFLECTION_TEMPERATURE,
                max_tokens=150,  # Increased for richer content
            )

            return response_text.strip()

        except Exception as e:
            print(f"⚠️  Reflection error: {str(e)[:50]}")
            return "Today was challenging. Balancing health and economic needs remains difficult."

    def assess_agent_qol(self, agent_id: int, memories: List[MemoryItem],
                        current_day: int) -> Dict[str, float]:
        """Assess Quality of Life for LLM agent."""
        # Lazy init
        if self.qol_assessor is None:
            self.qol_assessor = QoLSelfAssessment(self.client)

        # Only assess sampled agents
        if agent_id in self.daily_sampled_agents.get(current_day, set()):
            qol = self.qol_assessor.assess_quality_of_life(agent_id, memories, current_day)
            self.call_count += 1
            return qol
        else:
            return {
                'economic': None,
                'psychological': None,
                'social': None,
                'health': None,
                'overall': None,
                'explanation': "Rule-based agent - no self-assessment"
            }

    def _call_llm_for_short_text(self, prompt: str, default_response: str) -> str:
        """
        Generic method for short LLM text generation (1 sentence).
        Reduces duplication between news understanding and behavior reasons.
        """
        try:
            response_text = self.client.generate(
                prompt,
                temperature=LLM_DECISION_TEMPERATURE,
                max_tokens=30
            )
            return response_text.strip()
        except Exception as e:
            print(f"   Short text generation error: {str(e)[:50]}")
            return default_response

    def generate_news_understanding(self, agent_id: int, news: str, policy_style: str) -> str:
        """Generate personalized news understanding."""
        style_prompts = {
            "authoritative": "strict orders",
            "advisory": "suggestions",
            "fear_based": "emphasizing dangers",
            "informational": "sharing information"
        }

        prompt = f"""News: {news}
{style_prompts.get(policy_style, "")}

Your reaction (ONE sentence):"""

        return self._call_llm_for_short_text(prompt, "I need to pay attention to this.")

    def generate_behavior_reason(self, agent_id: int, go_out: bool, wear_mask: bool) -> str:
        """Generate reason for behavior."""
        behavior = f"{'going out' if go_out else 'staying home'}"
        if go_out and wear_mask:
            behavior += " with mask"
        elif go_out:
            behavior += " without mask"

        prompt = f"""Your decision: {behavior}

Explain why (ONE sentence):"""

        return self._call_llm_for_short_text(prompt, "I made the best decision given the circumstances.")

    def get_cost_summary(self) -> Dict:
        """Get simple call count summary."""
        return {"total_calls": self.call_count}

    def print_cost_summary(self):
        """Print call summary."""
        print(f"💰 Total LLM calls: {self.call_count:,}")

    def _process_batch_with_sampling(self, agents_data: List[Dict],
                                     processor_fn, *args) -> List[str]:
        """
        Generic batch processor that only processes sampled agents.
        Eliminates duplication across news/behavior/reflection batch methods.
        """
        sampled_ids = self.daily_sampled_agents.get(self.current_day, set())
        results = []

        for data in agents_data:
            if data['agent_id'] in sampled_ids:
                try:
                    result = processor_fn(data, *args)
                    self.call_count += 1
                except Exception as e:
                    print(f"⚠️ Batch processing error: {str(e)[:50]}")
                    result = ""
            else:
                result = ""
            results.append(result)

        return results

    def generate_news_understandings_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate news understandings batch."""
        def process(data):
            return self.generate_news_understanding(
                data['agent_id'], data['news'], data.get('policy_style', 'informational')
            )
        return self._process_batch_with_sampling(agents_data, process)

    def generate_behavior_reasons_batch(self, agents_data: List[Dict]) -> List[str]:
        """Generate behavior reasons batch."""
        def process(data):
            return self.generate_behavior_reason(
                data['agent_id'], data['go_out'], data['wear_mask']
            )
        return self._process_batch_with_sampling(agents_data, process)
