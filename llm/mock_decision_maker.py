"""
Mock Decision Maker for Dry Run Testing.
Simulates LLM API calls without making real requests.
Provides detailed logging to verify reflection/decision timing.
"""

from typing import Dict, List, Optional
import random
from models.memory import MemoryItem


class MockDecisionMaker:
    """Mock decision maker for testing timing and flow without API calls."""

    def __init__(self, sample_size: int = 100, enable_reflection: bool = True,
                 go_out_prob: float = 0.6, mask_prob: float = 0.3,
                 random_seed: int = None, sampling_interval: int = 5):
        """Initialize mock decision maker with same interface as IntervalDecisionMaker."""

        self.sample_size = sample_size
        self.enable_reflection = enable_reflection
        self.sampling_interval = sampling_interval
        self.current_day = 0
        self.daily_sampled_agents = {}
        self.agent_last_decisions = {}
        self.call_count = 0
        self.random_seed = random_seed
        self.total_agents = 100

        # Base probabilities for mock decisions
        self.go_out_prob = go_out_prob
        self.mask_prob = mask_prob

        if random_seed is not None:
            random.seed(random_seed)

        print("\n" + "="*80)
        print("🧪 DRY RUN MODE ENABLED - Mock LLM Decision Maker")
        print("="*80)
        print(f"✓ No real API calls will be made")
        print(f"✓ Sampling interval: Every {sampling_interval} days")
        print(f"✓ Reflection enabled: {enable_reflection}")
        print(f"✓ Random seed: {random_seed}")
        print("="*80 + "\n")

    def update_epidemic_context(self, infection_rate: float, day: int):
        """Mock epidemic context update."""
        pass  # Not needed for dry run

    def _sample_agents_for_day(self, day: int, total_agents: int = None):
        """Sample agents for LLM decisions based on sampling interval."""

        if total_agents:
            self.total_agents = total_agents

        # Determine if this is a sampling day
        is_sampling_day = (day % self.sampling_interval == 0)

        if is_sampling_day:
            all_agent_ids = list(range(self.total_agents))
            self.daily_sampled_agents[day] = set(all_agent_ids)
            print(f"\n{'─'*80}")
            print(f"📊 Day {day}: SAMPLING DAY - All {len(all_agent_ids)} agents will use LLM")
            print(f"{'─'*80}")
        else:
            self.daily_sampled_agents[day] = set()
            print(f"\n📊 Day {day}: Maintenance day - Agents maintain previous decisions")

    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Mock batch process daily plans."""
        if not agents_data:
            return []

        # Extract current day
        if agents_data[0].get("memories"):
            self.current_day = agents_data[0]["memories"][-1].day if agents_data[0]["memories"] else 0

        # Sample agents for this day
        self._sample_agents_for_day(self.current_day, len(agents_data))
        sampled_ids = self.daily_sampled_agents[self.current_day]

        # Process all agents
        plans = []
        llm_count = 0
        persistence_count = 0

        for data in agents_data:
            agent_id = data["agent_id"]
            memories = data.get("memories", [])

            if agent_id in sampled_ids:
                # Mock LLM decision
                plan = self._make_mock_llm_decision(agent_id, memories, 7, self.current_day)
                self.call_count += 1
                llm_count += 1

                # Log first few agents to show memory usage
                if llm_count <= 3:
                    self._log_decision_details(agent_id, memories, plan)
            else:
                # Use persistence
                plan = self.agent_last_decisions.get(
                    agent_id,
                    {"go_out": random.random() < self.go_out_prob,
                     "wear_mask": random.random() < self.mask_prob}
                )
                persistence_count += 1

            plans.append(plan)
            self.agent_last_decisions[agent_id] = plan.copy()

        if sampled_ids:
            print(f"  → {llm_count} MOCK LLM calls, {persistence_count} using persistence")
            print(f"  → Total mock LLM calls so far: {self.call_count}")

        return plans

    def _make_mock_llm_decision(self, agent_id: int, memories: List[MemoryItem],
                                 hour: int, day: int) -> Dict[str, bool]:
        """Generate a mock decision without calling real LLM."""

        # Check if we have a recent reflection
        # Handle both enum and string types
        def is_reflection(m):
            mem_type = m.memory_type.value if hasattr(m.memory_type, 'value') else m.memory_type
            return mem_type == "reflection"

        has_reflection = any(is_reflection(m) for m in memories)

        # Mock decision based on some simple logic + randomness
        # Higher infection context → more likely to stay home and wear mask
        base_go_out = self.go_out_prob
        base_mask = self.mask_prob

        if has_reflection:
            # If we have reflections, be slightly more cautious
            base_go_out *= 0.9
            base_mask *= 1.1

        decision = {
            "go_out": random.random() < base_go_out,
            "wear_mask": random.random() < base_mask
        }

        return decision

    def _log_decision_details(self, agent_id: int, memories: List[MemoryItem], plan: Dict):
        """Log detailed decision information for verification."""
        print(f"\n  🔍 Agent {agent_id} Decision Details:")
        print(f"     Memory span: {len(memories)} memories")

        if memories:
            earliest_day = min(m.day for m in memories)
            latest_day = max(m.day for m in memories)
            print(f"     Memory range: Day {earliest_day} to Day {latest_day}")

            # Count memory types
            memory_types = {}
            for m in memories:
                mem_type = m.memory_type.value if hasattr(m.memory_type, 'value') else m.memory_type
                memory_types[mem_type] = memory_types.get(mem_type, 0) + 1

            print(f"     Memory types: {memory_types}")

            # Show reflections specifically
            reflections = [m for m in memories if (m.memory_type.value if hasattr(m.memory_type, 'value') else m.memory_type) == "reflection"]
            if reflections:
                print(f"     🤔 Reflections found: {len(reflections)}")
                for refl in reflections[:2]:  # Show first 2
                    print(f"        - Day {refl.day}: {refl.content[:60]}...")

        print(f"     Decision: go_out={plan['go_out']}, wear_mask={plan['wear_mask']}")

    def reflect_on_day_batch(self, agents_data: List[Dict]) -> List[str]:
        """Mock generate reflections for day BEFORE sampling day."""
        if not agents_data or not self.enable_reflection:
            return [""] * len(agents_data)

        # Check if tomorrow is a sampling day
        tomorrow = self.current_day + 1
        is_reflection_day = (tomorrow % self.sampling_interval == 0)

        if not is_reflection_day:
            # Not a reflection day
            print(f"  💭 Not a reflection day (tomorrow is Day {tomorrow}, not a sampling day)")
            return [""] * len(agents_data)

        # Reflection day!
        print(f"\n{'─'*80}")
        print(f"🤔 Day {self.current_day}: REFLECTION DAY")
        print(f"   Preparing for Day {tomorrow} sampling")
        print(f"   All {len(agents_data)} agents will reflect")
        print(f"{'─'*80}")

        reflections = []
        for i, data in enumerate(agents_data):
            # Generate mock reflection
            agent_id = data.get("agent_id", i)
            summary = data.get("summary", "No events")
            news = data.get("news", "No news")

            reflection = self._generate_mock_reflection(agent_id, summary, news)
            self.call_count += 1
            reflections.append(reflection)

            # Log first few reflections
            if i < 3:
                print(f"\n  🔍 Agent {agent_id} Reflection:")
                print(f"     Today's summary: {summary[:60]}...")
                print(f"     Mock reflection: {reflection[:80]}...")

        print(f"\n  → {len(reflections)} MOCK reflections generated")
        print(f"  → Total mock LLM calls so far: {self.call_count}")
        print(f"  → These reflections will be available for Day {tomorrow} decisions ✅")

        return reflections

    def _generate_mock_reflection(self, agent_id: int, summary: str, news: str) -> str:
        """Generate a mock reflection without calling real LLM."""

        templates = [
            f"Today (Agent {agent_id}) I noticed the epidemic situation is concerning. The government's approach seems reasonable. I'm considering being more cautious tomorrow.",
            f"Reflecting on today (Agent {agent_id}): I balanced work and health concerns. The policy messages are clear. Planning to maintain similar behavior.",
            f"Agent {agent_id} thoughts: The infection rates are worrying. I saw many people taking precautions. Will reassess my behavior tomorrow.",
            f"End of day reflection (Agent {agent_id}): Today was challenging but manageable. Government guidance helpful. Feeling cautiously optimistic.",
        ]

        return random.choice(templates)

    def assess_agent_qol(self, agent_id: int, memories: List[MemoryItem],
                         current_day: int) -> Dict[str, Optional[float]]:
        """Mock QoL assessment - only for sampled agents."""

        # Check if this agent was sampled on the last sampling day
        last_sampling_day = (current_day // self.sampling_interval) * self.sampling_interval
        if agent_id in self.daily_sampled_agents.get(last_sampling_day, set()):
            # Mock QoL scores
            return {
                'economic': random.uniform(-5, 5),
                'psychological': random.uniform(-5, 5),
                'social': random.uniform(-5, 5),
                'health': random.uniform(-5, 5),
                'overall': random.uniform(-5, 5),
                'explanation': f"MOCK QoL for agent {agent_id}"
            }
        else:
            return {
                'economic': None,
                'psychological': None,
                'social': None,
                'health': None,
                'overall': None,
                'explanation': "Rule-based agent - no self-assessment"
            }

    def generate_news_understanding(self, agent_id: int, news: str, policy_style: str) -> str:
        """Mock news understanding."""
        return ""  # Empty for mock

    def generate_behavior_reason(self, agent_id: int, behavior: str,
                                  current_day: int) -> str:
        """Mock behavior reason."""
        return ""  # Empty for mock

    def generate_news_understandings_batch(self, agents_data: List[Dict]) -> List[str]:
        """Mock batch news understanding."""
        return [""] * len(agents_data)

    def generate_behavior_reasons_batch(self, agents_data: List[Dict]) -> List[str]:
        """Mock batch behavior reasons."""
        return [""] * len(agents_data)


def create_mock_decision_maker(sampling_interval: int = 5, enable_reflection: bool = True,
                                random_seed: int = 42) -> MockDecisionMaker:
    """Factory function to create mock decision maker for dry run."""
    return MockDecisionMaker(
        sample_size=100,
        enable_reflection=enable_reflection,
        sampling_interval=sampling_interval,
        random_seed=random_seed
    )
