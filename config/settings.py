"""
Configuration and default settings for the ABM simulation.
"""

from dataclasses import dataclass


@dataclass
class SimulationConfig:
    """Core simulation parameters"""
    grid_size: int = 50
    num_agents: int = 100
    num_homes: int = 20
    max_hours: int = 3600
    delay: float = 0.05
    llm_memory_size: int = 20
    llm_message_max_words: int = 10

    # Agent behavior parameters
    min_hours_outside: int = 2
    max_hours_outside: int = 12
    return_home_chance: float = 0.5
    moves_per_hour_min: int = 1
    moves_per_hour_max: int = 3
    home_bias_distance: int = 30
    initial_home_distance_min: int = -3
    initial_home_distance_max: int = 3
    initial_home_distance_min_steps: float = 2.0
    max_leave_home_attempts: int = 20
    
@dataclass
class EpidemicConfig:
    """Epidemic-specific parameters"""
    enabled: bool = True
    initial_infected: int = 3
    initial_exposed: int = 0  # New: start with exposed agents
    base_transmission_rate: float = 0.25  # Reduced from 0.3 for more realistic spread
    household_transmission_rate: float = 0.025  # 0.1 × base_transmission_rate per professor
    incubation_period: int = 96  # 4 days (96 hours) - middle of 3-5 day range
    infectious_period: int = 144  # 6 days (144 hours) - middle of 5-7 day range
    mortality_rate: float = 0.02
    immunity_duration: int = 1440  # 60 days immunity waning
    
    # Scoring system
    timescore_point: int = 1
    timepenalty_infected: int = -2


@dataclass
class VisualizationConfig:
    """Display and rendering parameters"""
    use_colors: bool = True
    clear_screen: bool = True
    legend_style: str = "detailed"  # "simple" or "detailed"
    show_progress: bool = True
    show_home_interactions: bool = False
    

@dataclass
class GovernmentConfig:
    """Government communication style and policy language configuration"""
    policy_style: str = "informational"  # "authoritative", "advisory", "fear_based", "informational"
    language: str = "english"  # "english", "chinese"
    update_frequency: int = 24  # hours between policy updates
    use_semantic_outcomes: bool = True  # Use human-like outcome descriptions


@dataclass
class ExperimentalConfig:
    """Configuration for experimental conditions and research settings"""
    condition_name: str = "baseline"  # Experimental condition identifier
    government_config: GovernmentConfig = None
    hide_scoring_from_agents: bool = True  # Hide numerical scores from LLM prompts
    use_natural_language_prompts: bool = True  # Use conversational prompts
    enable_semantic_feedback: bool = True  # Use qualitative outcome descriptions
    
    def __post_init__(self):
        if self.government_config is None:
            self.government_config = GovernmentConfig()


# Default configurations
DEFAULT_SIMULATION = SimulationConfig()
DEFAULT_EPIDEMIC = EpidemicConfig()
DEFAULT_VISUALIZATION = VisualizationConfig()
DEFAULT_GOVERNMENT = GovernmentConfig()
DEFAULT_EXPERIMENTAL = ExperimentalConfig()

# Predefined epidemic scenarios
COVID_REALISTIC = EpidemicConfig(
    incubation_period=120,      # 5 days
    infectious_period=240,      # 10 days  
    immunity_duration=1440,     # 60 days
    base_transmission_rate=0.1,
    household_transmission_rate=0.05,
    mortality_rate=0.02
)

FLU_SEASONAL = EpidemicConfig(
    incubation_period=48,       # 2 days
    infectious_period=120,      # 5 days
    immunity_duration=8760,    # 1 year
    base_transmission_rate=0.1,
    household_transmission_rate=0.05,
    mortality_rate=0.001
)

SEVERE_PANDEMIC = EpidemicConfig(
    incubation_period=72,       # 3 days
    infectious_period=336,      # 14 days
    immunity_duration=720,     # 30 days
    base_transmission_rate=0.1,
    household_transmission_rate=0.05,
    mortality_rate=0.05
)

# Configuration utility functions
def create_custom_epidemic(
    incubation_days: float = 5.0,
    infectious_days: float = 10.0, 
    immunity_days: float = 60.0,
    transmission_rate: float = 0.1,
    household_transmission_rate: float = 0.05,
    mortality_rate: float = 0.02
) -> EpidemicConfig:
    """Create custom epidemic configuration with day-based parameters"""
    return EpidemicConfig(
        incubation_period=int(incubation_days * 24),
        infectious_period=int(infectious_days * 24),
        immunity_duration=int(immunity_days * 24),
        base_transmission_rate=transmission_rate,
        household_transmission_rate=household_transmission_rate,
        mortality_rate=mortality_rate
    )

def get_config_by_name(name: str) -> EpidemicConfig:
    """Get predefined configuration by name"""
    configs = {
        'default': DEFAULT_EPIDEMIC,
        'covid': COVID_REALISTIC,
        'flu': FLU_SEASONAL,
        'severe': SEVERE_PANDEMIC
    }
    return configs.get(name.lower(), DEFAULT_EPIDEMIC)
