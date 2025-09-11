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
        base_context = (
            f"You are communicating on behalf of the city government. "
            f"It is Day {day} of an epidemic situation. "
            f"Current statistics: {infected} active cases, {deaths} total deaths. "
        )
        
        if self.government_config.policy_style == "authoritative":
            style_instruction = (
                "Compose a firm, official announcement about balancing work and health safety. "
                "Acknowledge economic necessity while giving clear safety rules. "
                "Max 2 sentences."
            )
        elif self.government_config.policy_style == "advisory":
            style_instruction = (
                "Compose an advisory message that understands people need to work for income. "
                "Suggest practical ways to work safely during the epidemic. "
                "Max 2 sentences."
            )
        elif self.government_config.policy_style == "fear_based":
            style_instruction = (
                "Compose a warning about epidemic risks but acknowledge work necessity. "
                "Emphasize dangers while recognizing economic pressures. "
                "Max 2 sentences."
            )
        else:  # informational
            style_instruction = (
                "Compose a factual update that includes both health status and economic guidance. "
                "Present information about safe work practices during the epidemic. "
                "Max 2 sentences."
            )
        
        return base_context + style_instruction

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
        
        if self.government_config.policy_style == "authoritative":
            return f"Day {day}: {infected} cases, {deaths} deaths. Citizens MUST work with protective measures - economy and health both critical."
        elif self.government_config.policy_style == "advisory":
            return f"Day {day}: {infected} cases, {deaths} deaths. We understand work is necessary - please consider safety precautions when earning income."
        elif self.government_config.policy_style == "fear_based":
            return f"Day {day} ALERT: {infected} cases, {deaths} deaths. Work if you must but the risks are severe - protect yourself!"
        else:  # informational
            return f"Day {day}: {infected} cases, {deaths} deaths. Current guidance: work safely with appropriate health measures."