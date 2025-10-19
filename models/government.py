"""
Government communication system for epidemic policy announcements.
"""

from typing import TYPE_CHECKING

from config.settings import GovernmentConfig

if TYPE_CHECKING:
    from models.metrics import SimulationMetrics


class Government:
    """Represents the government, which can issue news and policies with different communication styles."""

    def __init__(self, simulation_metrics: 'SimulationMetrics', llm_decision_maker=None, 
                 government_config: GovernmentConfig = None):
        self.metrics = simulation_metrics
        self.llm_decision_maker = llm_decision_maker
        self.government_config = government_config or GovernmentConfig()

    def _construct_news_prompt(self, day: int, infected: int, deaths: int) -> str:
        """Create a prompt for the LLM to craft a news bulletin based on policy style."""

        # Calculate epidemic trend
        trend = self._get_epidemic_trend()

        base_context = (
            f"You are the government spokesperson on Day {day} of the epidemic. "
            f"Current situation: {infected} active cases, {deaths} total deaths. "
            f"Trend: Cases are {trend}. "
        )

        if self.government_config.policy_style == "authoritative":
            style_instruction = """
You are using AUTHORITATIVE government communication style.

Communication guidelines:
- Tone: Commanding, official, non-negotiable, formal
- Language: Use "MUST", "REQUIRED", "MANDATORY", "ORDERED", "violation will be punished"
- Frame: Public order, collective responsibility, rule of law
- Example: "All citizens MUST wear masks in public spaces. Non-compliance will result in immediate fines."

Generate a 3-4 sentence announcement that:
1. Reports current epidemic statistics and trend
2. Commands specific protective behaviors with authority
3. Emphasizes legal consequences of non-compliance
4. Balances economic activity with strict safety requirements
"""
        elif self.government_config.policy_style == "advisory":
            style_instruction = """
You are using ADVISORY government communication style.

Communication guidelines:
- Tone: Supportive, understanding, empathetic, gentle
- Language: Use "We suggest", "Please consider", "It would be wise to", "We recommend"
- Frame: Personal choice, community care, mutual support
- Example: "We understand many need to work. Please consider wearing masks to protect yourself and loved ones."

Generate a 3-4 sentence announcement that:
1. Reports current epidemic statistics with empathy
2. Acknowledges economic pressures and personal circumstances
3. Gently suggests safety measures as beneficial personal choices
4. Expresses trust in citizens' judgment and care for community
"""
        elif self.government_config.policy_style == "fear_based":
            style_instruction = """
You are using FEAR-BASED government communication style.

Communication guidelines:
- Tone: Urgent, alarming, emphasizing danger, creating anxiety
- Language: Use "CRITICAL", "DEADLY", "SEVERE RISK", "lives at stake", "DANGEROUS"
- Frame: Immediate threat, catastrophic consequences, life-or-death situation
- Example: "The virus is DEADLY. Going out without protection puts YOUR LIFE and your FAMILY'S LIVES in SEVERE DANGER."

Generate a 3-4 sentence announcement that:
1. Reports statistics with alarming emphasis on severity
2. Emphasizes immediate and catastrophic health threats
3. Warns of dire personal consequences of unsafe behavior
4. Creates urgency while acknowledging work necessity
"""
        else:  # informational
            style_instruction = """
You are using INFORMATIONAL government communication style.

Communication guidelines:
- Tone: Neutral, factual, objective, educational
- Language: Use "Current data shows", "Research indicates", "Statistics suggest"
- Frame: Evidence-based information, rational decision-making
- Example: "Data shows mask-wearing reduces transmission by 50%. Current infection rate is 28%."

Generate a 3-4 sentence announcement that:
1. Reports current epidemic statistics objectively
2. Presents evidence-based safety guidance
3. Provides practical information for safe work practices
4. Maintains neutral tone without emotional appeal
"""

        return base_context + style_instruction

    def _get_epidemic_trend(self) -> str:
        """Determine if epidemic is worsening, improving, or stable."""
        epidemic_metrics = self.metrics.epidemic_metrics
        if not epidemic_metrics or not hasattr(epidemic_metrics, 'daily_behavior_metrics'):
            return "being monitored"

        # Look at recent days to determine trend
        if len(epidemic_metrics.daily_behavior_metrics) < 3:
            return "being monitored"

        recent_days = epidemic_metrics.daily_behavior_metrics[-3:]
        infected_counts = [self.metrics.epidemic_metrics.infected for _ in recent_days]

        # Simple trend detection
        if len(infected_counts) >= 2:
            if infected_counts[-1] > infected_counts[0] * 1.2:
                return "increasing rapidly"
            elif infected_counts[-1] > infected_counts[0] * 1.05:
                return "rising"
            elif infected_counts[-1] < infected_counts[0] * 0.8:
                return "declining significantly"
            elif infected_counts[-1] < infected_counts[0] * 0.95:
                return "decreasing"

        return "stable"

    def generate_daily_news(self) -> str:
        """Generate a daily news bulletin using the configured policy style."""
        epidemic_metrics = self.metrics.epidemic_metrics
        if not epidemic_metrics:
            return self._get_no_epidemic_message()

        # Use LLM if available and has required methods
        if self.llm_decision_maker and hasattr(self.llm_decision_maker, '_get_client') and hasattr(self.llm_decision_maker, 'model_name'):
            try:
                prompt = self._construct_news_prompt(
                    day=self.metrics.current_day,
                    infected=epidemic_metrics.infected,
                    deaths=epidemic_metrics.total_deaths,
                )

                client = self.llm_decision_maker._get_client()
                response = client.models.generate_content(
                    model=self.llm_decision_maker.model_name,
                    contents=prompt,
                )
                return response.text.strip()
            except Exception as e:
                print(f"Error generating LLM news bulletin: {e}")

        # Fallback to style-based templates
        return self._get_fallback_message(epidemic_metrics)
    
    def _get_no_epidemic_message(self) -> str:
        """Get message when no epidemic is active."""
        style_messages = {
            "authoritative": "Citizens must continue following all health protocols. Compliance is mandatory.",
            "advisory": "We suggest citizens continue taking basic health precautions. Stay well.",
            "fear_based": "Remain vigilant - new health threats could emerge at any time. Stay alert.",
            "informational": "No significant health concerns to report. Situation remains stable."
        }
        return style_messages.get(self.government_config.policy_style, "All is well. No health concerns to report.")
    
    def _get_fallback_message(self, epidemic_metrics) -> str:
        """Get fallback message based on policy style."""
        day = self.metrics.current_day
        infected = epidemic_metrics.infected
        deaths = epidemic_metrics.total_deaths

        # Style-specific message templates
        templates = {
            "authoritative": f"Day {day}: {infected} cases, {deaths} deaths. Citizens MUST work with protective measures - economy and health both critical.",
            "advisory": f"Day {day}: {infected} cases, {deaths} deaths. We understand work is necessary - please consider safety precautions when earning income.",
            "fear_based": f"Day {day} ALERT: {infected} cases, {deaths} deaths. Work if you must but the risks are severe - protect yourself!",
            "informational": f"Day {day}: {infected} cases, {deaths} deaths. Current guidance: work safely with appropriate health measures."
        }

        return templates.get(self.government_config.policy_style, templates["informational"])