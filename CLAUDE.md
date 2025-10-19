# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Agent-Based Model (ABM) epidemic simulation comparing **traditional rule-based** vs **LLM-driven** decision-making. Core research question: When epidemic metrics are similar, does LLM-based ABM reveal Quality of Life (QoL) differences that traditional ABM cannot capture?

## Critical Architecture Concepts

### Decision Maker Architecture

**Three Decision Makers** (all in `llm/`):

1. **`IntervalDecisionMaker`** (Production LLM):
   - Runs **ALL 100 agents** via LLM every N days (default: 5)
   - Days 0, 5, 10, 15, 20, 25: LLM decisions + reflections
   - Days 1-4, 6-9, etc.: Agents maintain previous decisions
   - **Reflections timing**: Day 4, 9, 14, 19, 24, 29 (day BEFORE next sampling)
   - This ensures Day 4 reflections are available for Day 5 decisions

2. **`RuleBasedDecisionMaker`**:
   - Traditional ABM: Probability-based decisions
   - No memory, no reflections, no QoL
   - Used for baseline comparison

3. **`MockDecisionMaker`**:
   - Test mode with `--dry-run` flag
   - Simulates LLM calls without API usage
   - Detailed logging for timing verification

### Timing Flow (Critical for LLM Costs)

**30-day simulation LLM calls**:
- Decisions: 6 days × 100 agents = 600 calls
- Reflections: 6 days × 100 agents = 600 calls
- Government news: 30 days × 1 = 30 calls
- QoL assessment: 100 agents × 2 stages = 200 calls
- **Total: 1,430 calls per run** (~$1.40 USD)

**Memory window**: 10 days (captures 2 full sampling cycles)

### Configuration System

All constants in `config/constants.py` - **NEVER hardcode values**:
- `MEMORY_LOOKBACK_DAYS = 10` (memory window)
- `LLM_DECISION_TEMPERATURE = 0.0` (deterministic)
- Epidemic parameters (transmission rates, incubation periods)
- LLM model selection

Config dataclasses in `config/settings.py`:
- `SimulationConfig`, `EpidemicConfig`, `GovernmentConfig`, etc.

## Development Commands

### Environment Setup
```bash
# Activate virtual environment
source abm_env/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r analysis_requirements.txt

# Set Google Gemini API key (REQUIRED for LLM mode)
export GOOGLE_API_KEY=your_key_here
```

### Running Experiments (Primary Workflow)

**Main experiment runner**: `run_experiment.py` (3 modes)

```bash
# 1. Model Comparison: Rule-based vs LLM across policies
python3 run_experiment.py compare_models --days 14 --runs 5

# 2. Parameter Sweep: Map all possible rule-based behaviors
python3 run_experiment.py parameter_sweep --days 7

# 3. Single Run: Test specific configuration
python3 run_experiment.py single_run --model llm --policy advisory --days 7
```

### Quick Testing

```bash
# Dry run mode (no API calls, detailed logging)
python3 main.py --dry-run --hours 240 --seed 42 --report

# Quick 2-day test with real LLM
python3 main.py --hours 48 --seed 42 --output-dir test_output
```

### Analysis (Run After Experiments)

```bash
# Statistical analysis with significance testing
python3 analysis/analyze_experiment_results.py --input-dir results/model_comparison_*

# ANOVA and p-values
python3 analysis/analyze_statistical_significance.py --data-dir results/model_comparison_*

# Academic-quality plots
python3 analysis/create_professor_plots.py --data-dir results/model_comparison_*

# Comprehensive report
python3 analysis/create_professor_final_report.py --data-dir results/model_comparison_*
```

## Key Implementation Details

### Reflection/Decision Timing

**Critical**: Reflections happen day BEFORE sampling (not same day)

```python
# In IntervalDecisionMaker.reflect_on_day_batch():
tomorrow = self.current_day + 1
is_reflection_day = (tomorrow % self.sampling_interval == 0)

# Day 4: tomorrow=5, 5%5=0 → Reflect ✓
# Day 5: tomorrow=6, 6%5=1 → No reflection ✓
```

This ensures:
- Day 4 reflections stored to memory
- Day 5 decisions retrieve 10-day memory (includes Day 4 reflections)

### Agent Memory System

Memory types (in `models/memory.py`):
- `news`: Government announcements
- `reflection`: LLM-generated deep thoughts
- `behavior`: Actions taken
- `observation`: What agent noticed
- `state_change`: Health state transitions

Memory retrieval uses 10-day window:
```python
memories = agent.memory.get_memories_last_n_days(MEMORY_LOOKBACK_DAYS, current_day)
```

### Quality of Life Assessment

**Two-stage LLM assessment** (end of simulation only):
1. Stage 1: Agent describes feelings based on memories
2. Stage 2: Agent rates QoL dimensions based on description

**Four dimensions**: Economic, Psychological, Social, Health

**Important**: Only LLM agents get QoL. Rule-based agents get empty QoL files.

## Common Development Patterns

### Adding New Decision Maker

1. Implement interface matching `IntervalDecisionMaker`:
   - `make_daily_plans_batch(agents_data)` → decisions
   - `reflect_on_day_batch(agents_data)` → reflections
   - `assess_agent_qol(agent_id, memories, day)` → QoL

2. Update `main.py` to handle new decision maker type

### Modifying Epidemic Parameters

**Option 1**: Use predefined scenarios
```python
from config.settings import EpidemicPresets
epidemic_config = EpidemicPresets.COVID_19()
```

**Option 2**: Modify constants in `config/constants.py`
```python
BASE_TRANSMISSION_RATE = 0.15
HOUSEHOLD_TRANSMISSION_RATE = 0.01
INCUBATION_PERIOD_MIN = 36  # hours
```

### Adding New Policy Communication Style

1. Add to `config/settings.py`:
```python
@dataclass
class GovernmentConfig:
    policy_style: str = "new_style"  # Add here
```

2. Update `models/government.py`:
```python
def generate_policy_message(self):
    if self.policy_style == "new_style":
        return self._generate_new_style_message()
```

### Debugging LLM Decisions

1. **Check memories**: `results/memory/agent_memories_day_X.csv`
2. **Check QoL**: `results/qol/qol_assessments_day_X.csv`
3. **Use dry run**: `--dry-run` flag shows timing without API calls
4. **Reproducibility**: Always use `--seed 42` for testing

## Data Output Structure

```
results/
├── model_comparison_[timestamp]/
│   ├── comparison_results.csv          # Aggregated results
│   ├── experiment_config.json          # Settings used
│   ├── llm_advisory_run0/
│   │   ├── epidemic_seird_dynamics.csv # Time series
│   │   ├── epidemic_summary.csv        # Final stats
│   │   ├── memory/agent_memories_day_*.csv
│   │   └── qol/qol_assessments_day_*.csv
│   └── rule_based_authoritative_run0/
│       └── [same structure, no QoL files]
```

## Research Context

**Key Finding**: When infection rates are similar (~25%), LLM-based ABM reveals:
- Policy-specific QoL impacts (authoritative vs advisory vs fear-based)
- Behavioral coherence (natural vs mechanical transitions)
- Memory effects (learning from experience)

Traditional rule-based ABM reports: "25% infected, policy worked"
LLM-based ABM reports: "25% infected, but different QoL and behavioral patterns"

**This is the core research value**.

## Important Files

**Entry Points**:
- `main.py`: Single simulation runner
- `run_experiment.py`: Batch experiment runner (use this for research)

**Core Modules**:
- `llm/interval_decision_maker.py`: Production LLM decision maker
- `simulation/simulation.py`: Main simulation orchestration
- `epidemic/transmission.py`: SEIRD disease model
- `models/agent.py`: Individual agent logic
- `config/constants.py`: All configurable values

**Analysis**:
- `analysis/analyze_experiment_results.py`: Main analysis entry point
- `analysis/create_professor_plots.py`: Visualization
- `analysis/analyze_statistical_significance.py`: Statistical tests

## Recent Critical Changes (2025-10-18)

1. **Renamed**: `SampledDecisionMaker` → `IntervalDecisionMaker`
   - Old name was misleading (suggested sampling 10 agents)
   - New name clarifies: runs ALL agents on an interval

2. **Fixed Reflection Timing**:
   - OLD: Reflections on Day 0, 5, 10 (same as decisions)
   - NEW: Reflections on Day 4, 9, 14 (day BEFORE decisions)
   - Ensures reflections available for next day's decisions

3. **Memory Window**: 3 days → 10 days
   - Captures full context including early experiences
   - Includes 2 full sampling cycles

4. **Removed Unnecessary Dependencies**:
   - `IntervalDecisionMaker` no longer depends on `RuleBasedDecisionMaker`
   - Cleaner separation of concerns

## Testing Strategy

**Before real experiments**:
```bash
# 1. Quick dry run (verifies timing, no API calls)
python3 main.py --dry-run --hours 240 --seed 42 --report

# 2. Short real test (2 days, minimal cost)
python3 main.py --hours 48 --seed 42 --output-dir quick_test

# 3. Single experiment run
python3 run_experiment.py single_run --model llm --policy advisory --days 3
```

**Full experiment workflow**:
```bash
# 1. Run experiments (hours)
python3 run_experiment.py compare_models --days 14 --runs 5

# 2. Analyze results (minutes)
python3 analysis/analyze_experiment_results.py --input-dir results/model_comparison_*

# 3. Generate plots
python3 analysis/create_professor_plots.py --data-dir results/model_comparison_*
```

## Performance Notes

- **Dry run mode**: Instant, no API costs, detailed logging
- **Single run**: ~10-15 minutes, ~$1.40 USD
- **Full comparison** (2 models × 3 policies × 5 runs = 30 simulations): ~2-3 hours, ~$42 USD
- **Parameter sweep** (100 combinations): Uses rule-based only, fast, no LLM costs

Use `--workers` to parallelize (default: 4 workers)
