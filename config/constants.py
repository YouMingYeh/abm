"""
Central constants for ABM simulation.
Eliminates magic numbers and provides single source of truth.
"""

# =============================================================================
# EPIDEMIC PARAMETERS
# =============================================================================

# Transmission rates
# DESIGN DECISION: Balanced household/outside transmission ensures behavioral interventions
# (masking, mobility) have strong measurable impact for LLM vs rule-based comparison.
# Analysis showed 0.15/0.01 produces 15.1% masking gradient vs 0.20/0.003 with only 9.4%.
BASE_TRANSMISSION_RATE = 0.15  # 15% per outside contact
HOUSEHOLD_TRANSMISSION_RATE = 0.01  # 1% per hour at home (21.4% daily household exposure)

# Disease timing (in hours)
INCUBATION_PERIOD_MIN = 36  # 1.5 days minimum incubation
INCUBATION_PERIOD_MAX = 60  # 2.5 days maximum incubation
INFECTIOUS_PERIOD_MIN = 48  # 2 days minimum infectious period
INFECTIOUS_PERIOD_MAX = 96  # 4 days maximum infectious period
IMMUNITY_DURATION = 168  # 7 days immunity (allows multiple waves in 30-day sim)

# Initial conditions
INITIAL_INFECTED = 0  # Start with 0 symptomatic (more realistic)
INITIAL_EXPOSED = 5  # Start with 5 exposed for natural variation

# Disease characteristics
ASYMPTOMATIC_RATE = 0.3  # 30% never develop symptoms
ISOLATION_COMPLIANCE_RATE = 0.7  # 70% of symptomatic agents isolate
MORTALITY_RATE = 0.02  # 2% fatality rate

# Mask effectiveness
MASK_SOURCE_REDUCTION = 0.5  # 50% reduction in transmission from infected mask-wearers
MASK_TARGET_REDUCTION = 0.4  # 40% protection for susceptible mask-wearers

# =============================================================================
# RULE-BASED BEHAVIOR PARAMETERS
# =============================================================================

# Default probabilities for rule-based agents
DEFAULT_GO_OUT_PROBABILITY = 0.5  # 50% baseline chance to go out
DEFAULT_MASK_PROBABILITY = 0.5  # 50% baseline chance to wear mask

# Behavior ranges for parameter sweep
GO_OUT_PROB_RANGE = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
MASK_PROB_RANGE = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]

# =============================================================================
# LLM CONFIGURATION
# =============================================================================

# Provider selection: "gemini" or "openai"
LLM_PROVIDER = "openai"  # Switch between providers here

# Model selection per provider
LLM_MODEL_GEMINI = "gemini-flash-lite-latest"  # Google Gemini (cheap, fast)
LLM_MODEL_OPENAI = "gpt-5-nano"  # OpenAI cheapest: $0.05/1M input, $0.40/1M output

# Active model name (auto-selected based on provider)
LLM_MODEL_NAME = LLM_MODEL_OPENAI if LLM_PROVIDER == "openai" else LLM_MODEL_GEMINI

# LLM parameters (Temperature = 0 for fully deterministic/consistent output)
LLM_DECISION_TEMPERATURE = 0.0  # Fully deterministic decisions
LLM_DECISION_MAX_TOKENS = 50  # Short decisions
LLM_REFLECTION_TEMPERATURE = 0.0  # Fully deterministic reflections
LLM_REFLECTION_MAX_TOKENS = 150  # Rich reflections (3-5 sentences)
LLM_QOL_TEMPERATURE = 0.0  # Fully deterministic scoring
LLM_QOL_MAX_TOKENS = 400  # Detailed QoL assessment (two-stage)

# Sampling configuration
DEFAULT_SAMPLE_SIZE = 10  # Number of agents using LLM per day
# Rationale: 10% of 100 agents = realistic hybrid model

# LLM retry and timeout
LLM_MAX_RETRIES = 2  # Retry failed calls twice
LLM_TIMEOUT_SECONDS = 10  # Timeout for LLM calls

# Cost estimation
LLM_COST_PER_CALL = 0.0004  # Rough estimate: $0.0004 per call

# =============================================================================
# EXPERIMENT CONFIGURATION
# =============================================================================

# Random seeds
SEED_BASE = 1000  # Base for reproducible seeds (seed = SEED_BASE + run_number)
# Rationale: High base ensures different seed space from other experiments

# Parallelization
DEFAULT_MAX_WORKERS = 1  # Sequential (1 worker) to avoid API rate limits
# Rationale: LLM simulations hit API rate limits with parallel workers
# Rule-based can use higher parallelization, but LLM must run sequentially

# Simulation timeout
SIMULATION_TIMEOUT_SECONDS = 7200  # 2 hours max per simulation (30-day LLM needs ~1-2 hours)

# =============================================================================
# QUALITY OF LIFE SCORING
# =============================================================================

# QoL score range
QOL_SCORE_MIN = -10  # Terrible quality of life
QOL_SCORE_MAX = 10  # Excellent quality of life
QOL_SCORE_NEUTRAL = 0  # Neutral baseline

# QoL dimensions
QOL_DIMENSIONS = ["economic", "psychological", "social", "health"]

# =============================================================================
# FILE PATHS AND OUTPUT
# =============================================================================

# Output file names
EPIDEMIC_DYNAMICS_FILE = "epidemic_seird_dynamics.csv"
EPIDEMIC_SUMMARY_FILE = "epidemic_summary.csv"
BEHAVIOR_METRICS_FILE = "daily_behavior_metrics.csv"
QOL_SUMMARY_FILE = "quality_of_life_summary.csv"
QOL_DAILY_FILE_PATTERN = "qol/qol_assessments_day_{day}.csv"
MEMORY_FILE_PATTERN = "memory/agent_memories_day_{day}.csv"

# =============================================================================
# VALIDATION RANGES
# =============================================================================

# For configuration validation
VALID_TRANSMISSION_RATE_RANGE = (0.0, 1.0)
VALID_PROBABILITY_RANGE = (0.0, 1.0)
VALID_TEMPERATURE_RANGE = (0.0, 2.0)
VALID_SAMPLE_SIZE_RANGE = (1, 100)  # At least 1, at most all agents

# =============================================================================
# DISPLAY AND FORMATTING
# =============================================================================

# Progress reporting
PROGRESS_REPORT_INTERVAL = 50  # Show summary every N simulations

# Decimal precision
PERCENTAGE_PRECISION = 1  # 1 decimal place for percentages
SCORE_PRECISION = 2  # 2 decimal places for QoL scores

# =============================================================================
# MEMORY MANAGEMENT
# =============================================================================

# Memory limits
MAX_MEMORY_CONTENT_LENGTH = 100  # Truncate long memories to save tokens
MAX_RECENT_MEMORIES = 20  # Keep last 20 memories for LLM context (enriched observations)
MEMORY_LOOKBACK_DAYS = 10  # Consider last 10 days for decisions (captures full sampling cycle)
