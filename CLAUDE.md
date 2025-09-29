# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an Agent-Based Model (ABM) epidemic simulation with Language Model (LLM) integration for comparing traditional rule-based approaches with language-driven decision making. 

**Core Research Value**: When traditional epidemic metrics (infection rate, attack rate) are similar between approaches, LLM-based ABM reveals Quality of Life (QoL) differences and behavioral patterns that traditional ABM cannot capture. This demonstrates that language-driven modeling provides insights beyond statistical metrics.

## Key Components

### Core Architecture

- **models/**: Core data structures and entities
  - `agent.py`: Individual agent behavior and decision-making
  - `position.py`: Spatial positioning system
  - `metrics.py`: Simulation metrics and data collection
  - `memory.py`: Agent memory management system
  - `enums.py`: Shared enumerations (HealthState, AgentState, etc.)
  - `benefit_tracker.py`: Economic, psychological, social, and health benefit tracking (DEPRECATED - replaced by LLM self-assessment)
  - `enhanced_metrics.py`: Comprehensive research data collection per professor requirements

- **simulation/**: Main simulation controller
  - `simulation.py`: Core simulation orchestration with Government class

- **services/**: Service layer for data collection
  - `llm_qol_service.py`: LLM-based Quality of Life collection service
  - Service architecture for better separation of concerns

- **epidemic/**: Disease transmission engine
  - `transmission.py`: SEIRD model implementation with transmission logic

- **llm/**: Language model integration
  - `sampled_decision_maker.py`: Production decision maker with agent sampling (configurable, default 10 agents/day)
  - `qol_self_assessment.py`: LLM-based Quality of Life self-assessment system
  - Decision makers: rule-based, LLM with reflection (others archived)

- **config/**: Configuration management
  - `settings.py`: Dataclass-based configuration system

- **visualization/**: Terminal rendering
  - `display.py` and `renderer.py`: Real-time terminal visualization

### Project Organization

- **run_experiment.py**: Universal experiment runner (MAIN ENTRY POINT FOR EXPERIMENTS)
  - Three modes: `compare_models`, `parameter_sweep`, `single_run`
  - Handles all experimental conditions and comparisons

- **analysis/**: Statistical analysis and visualization tools
  - `analyze_experiment_results.py`: Main results analysis with significance testing
  - `analyze_statistical_significance.py`: ANOVA and p-value calculations
  - `create_professor_plots.py`: Academic-quality visualizations
  - `create_professor_final_report.py`: Comprehensive research reports
  - `analyze_dynamics.py`: Analyze epidemic dynamics patterns
  - `analyze_parameter_sweep.py`: Analyze parameter sweep results

- **tests/**: Testing utilities
  - `quick_test.py`: Test transmission parameters and epidemic dynamics
  - `test_transmission.py`: Test transmission logic specifically

- **examples/**: Example runs and demos
  - `llm_qol_demo/`: Demonstration of LLM-based QoL system

- **archived_results/**: Archived experiment results
- **archived_experiments/**: Legacy experimental code
  - Contains older versions of experiment runners (now consolidated into run_experiment.py)

## Development Commands

### Running Simulations

```bash
# Activate virtual environment first
source abm_env/bin/activate

# Basic simulation (default: 100 agents, 25x25 grid, 168 hours)
python3 main.py

# Run with specific parameters
python3 main.py --grid 40 --agents 50 --homes 15 --hours 48

# Run with epidemic parameters (IMPORTANT: as of latest update)
python3 main.py --initial-infected 3 --initial-exposed 5 --transmission-rate 0.25 --seed 42

# Run with output directory
python3 main.py --output-dir my_results --seed 42

# Run experimental conditions
python3 main.py --experiment authoritative  # Government uses authoritative communication
python3 main.py --experiment advisory      # Government uses advisory communication
python3 main.py --experiment fear_based    # Government uses fear-based communication

# Generate report without real-time visualization
python3 main.py --report

# Disable epidemic simulation (baseline behavior)
python3 main.py --no-epidemic
```

### Running Experiments (Primary Focus)

```bash
# Main experiment runner - THREE MODES:

# 1. Model Comparison: Rule-based vs LLM across policy contexts
python3 run_experiment.py compare_models --days 14 --runs 5
# This runs both rule-based and LLM models with all policy types (authoritative, advisory, fear_based)

# 2. Parameter Sweep: Establish rule-based baseline
python3 run_experiment.py parameter_sweep --days 7
# Tests 100 parameter combinations (10×10 grid) to map rule-based parameter space

# 3. Single Run: Test specific configuration
python3 run_experiment.py single_run --model llm --policy advisory --days 7
python3 run_experiment.py single_run --model rule --policy authoritative --days 7

# Analysis commands (run after experiments):
python3 analysis/analyze_experiment_results.py --input-dir test_llm_with_ref
python3 analysis/analyze_statistical_significance.py --data-dir test_llm_with_ref
python3 analysis/create_professor_plots.py --data-dir test_llm_with_ref
python3 analysis/create_professor_final_report.py --data-dir test_llm_with_ref

# Analyze parameter sweep results
python3 analyze_parameter_sweep.py --input-dir test_rule_based
```

### Testing Commands

```bash
# Test transmission parameters
python3 tests/quick_test.py

# Test specific transmission logic
python3 tests/test_transmission.py
```

### Key Research Focus
The experiments are designed to demonstrate that when infection rates are similar (~25%),
LLM-based ABM reveals QoL and behavioral differences that traditional ABM cannot capture.


## Environment Setup

```bash
# Install dependencies
pip3 install -r requirements.txt

# For analysis modules
pip3 install -r analysis_requirements.txt

# Set up Google Gemini API key
export GOOGLE_API_KEY=your_key_here
# or create .env file with GOOGLE_API_KEY=your_key_here

# Optional: specify Gemini model
export GEMINI_MODEL=gemini-2.0-flash-001
```

## Configuration System

The simulation uses dataclass-based configuration with main config types:

- `SimulationConfig`: Grid size, agent count, timing parameters
- `EpidemicConfig`: Disease parameters (transmission rates, incubation periods)
- `VisualizationConfig`: Display settings and rendering options
- `GovernmentConfig`: Communication styles and policy language
- `ExperimentalConfig`: Research experiment conditions

Predefined epidemic scenarios: COVID-19, seasonal flu, severe pandemic

## LLM Integration

The system uses Google Gemini API for:
- Agent decision-making (go out, wear mask, stay home)
- Government policy communication generation
- Natural language memory processing

**HYBRID APPROACH**: The `SampledDecisionMaker` implements a realistic hybrid model:
- **Sampled agents (default 10/day)**: Use LLM for rich, context-aware decisions with memory and reflection
- **Non-sampled agents (remaining 90)**: Use rule-based decisions that respond to epidemic conditions
- This creates a realistic mix where some agents think deeply (LLM) while others follow simpler behavioral rules
- Both types respond to the same policy messages but process them differently:
  - LLM agents: Understand tone and emotional content
  - Rule-based agents: Apply probability modifiers based on policy type

## Key Development Patterns

### Agent Decision Making
Agents use natural language processing to make decisions based on:
- Recent memory (news, interactions, thoughts)
- Current health state
- Risk attitude
- Economic necessities (need to work)

### Memory System
Each agent maintains a memory buffer with different types:
- `news`: Government announcements
- `thought`: Internal reflections
- `behavior`: Action descriptions
- `interaction`: Social encounters

### Data Collection
The simulation automatically collects:
- Agent memories (CSV files in `results/memory/`)
- Epidemic dynamics (SEIRD time series)
- Daily behavior metrics
- Transmission events
- Summary statistics
- Cost tracking data (when using cost-optimized modes)

## Important Files and Scripts

### Core Entry Points
- **`main.py`**: Primary simulation runner with comprehensive CLI arguments
- **`run_experiment.py`**: Universal experiment runner (use this for research experiments)

### Configuration and Dependencies
- **`requirements.txt`**: Core Python dependencies (pydantic, google-genai, pandas, etc.)
- **`analysis_requirements.txt`**: Additional analysis dependencies (matplotlib, scipy, seaborn)
- **`.env`**: Environment variables (MUST contain `GOOGLE_API_KEY` for LLM functionality)

### Data Output Directories
- **`results/`**: Default output directory for single runs
- **`test_llm_with_ref/`**: LLM experiment results with reflection
- **`test_llm_no_ref/`**: LLM experiment results without reflection
- **`test_rule_based/`**: Rule-based parameter sweep results
- Each experiment creates subdirectories with CSV files for memories, metrics, QoL assessments

### Utility Scripts
- **`DIAGNOSIS.md`**: Diagnostic notes and troubleshooting
- **`visualize_professor_metrics.py`**: Create professor-requested visualizations
- **`analyze_dynamics.py`**: Analyze epidemic dynamics from results
- **`analyze_parameter_sweep.py`**: Analyze rule-based parameter sweep outcomes

## Research Context

This research demonstrates the unique value of language-driven Agent-Based Modeling by showing that LLM-based agents reveal Quality of Life (QoL) and behavioral nuances that traditional rule-based ABM cannot capture, especially when epidemic metrics are similar.

### Research Methodology

**Fair Comparison Framework**:
1. **Traditional ABM (Rule-based)**: Threshold-based decisions using infection rates
2. **LLM-based ABM (Generative)**: Language-driven decisions with memory and reflection
3. **Key Finding**: When both achieve ~25% infection rate, LLM reveals QoL differences

### Core Research Value Proposition
- **Traditional ABM**: Can only report "25% infected, policy worked"
- **LLM-based ABM**: Reports "25% infected, but different QoL impacts and behavioral patterns"
- **The Difference**: Shows what metrics we're missing with traditional approaches

### Key Metrics for Comparison
- **Traditional Metrics** (similar between approaches):
  - Attack rate (~25% for both)
  - Peak infection day
  - Total cases
  
- **Differentiating Metrics** (revealed by LLM):
  - **Quality of Life scores**: Subjective well-being assessment
  - **Behavioral coherence**: Natural vs mechanical transitions
  - **Memory effects**: Learning from experience
  - **Policy comprehension**: Understanding context beyond numbers

## Language Support

The system supports both English and Chinese language modes, with comprehensive Chinese documentation in READMD.md detailing theoretical framework and methodology.

## Current Codebase Features

The codebase includes:
- ABM epidemic simulation with SEIRD model
- Government policy communication styles (authoritative, advisory, fear-based, informational)
- Agent decision-making via sampled LLM integration (configurable sampling rate)
- Quality of life tracking with comprehensive benefit analysis (economic, social, psychological, health)
- Enhanced metrics collection for research purposes
- Memory system for agent experiences
- Parallel experiment execution capabilities
- Statistical analysis and visualization tools
- Academic report generation

## Common Development Tasks

### Adding New Policy Types
To add a new government communication style:
1. Update `config/settings.py`: Add to `GovernmentConfig.communication_style`
2. Update `models/government.py`: Add policy generation logic in `generate_policy_message()`
3. Update `llm/sampled_decision_maker.py`: Add policy-specific rule-based modifiers if needed

### Modifying Epidemic Parameters
Key files to modify:
- `config/settings.py`: Update `EpidemicConfig` dataclass
- `epidemic/transmission.py`: Modify transmission logic in `calculate_transmission_probability()`
- Use predefined scenarios (COVID, FLU, SEVERE) or create custom configs

### Adding New Metrics
1. Update `models/enhanced_metrics.py`: Add new metric collection
2. Update `simulation/simulation.py`: Integrate metric collection in simulation loop
3. Update analysis scripts to process new metrics

### Debugging LLM Decisions
- Check agent memories: `results/memory/agent_memories_day_X.csv`
- Review QoL assessments: `results/qol/qol_assessments_day_X.csv`
- Monitor LLM API usage in console output
- Use `--seed` flag for reproducible runs

### Performance Optimization
- Adjust sampling rate in `run_experiment.py` (default 10 agents/day)
- Use `--no-visualization` flag to skip terminal rendering
- Run parameter sweeps with shorter durations first
- Use parallel execution for multiple runs

## Recent Critical Updates

### LLM-Based Quality of Life System & Parameter Sweep Framework (2025-09-08)
Major system enhancements for rigorous comparison methodology:

**QoL Self-Assessment**:
1. **Authentic subjective experience**: Agents evaluate their own well-being based on memories
2. **Context-aware assessment**: Considers epidemic stage, health status, recent experiences  
3. **Natural language explanations**: Rich qualitative insights alongside quantitative scores
4. **Pure LLM-only QoL**: Rule-based agents get empty QoL files, only LLM agents self-assess

**Parameter Sweep Framework**:
1. **Comprehensive rule-based mapping**: Tests 100 parameter combinations (10×10 grid)
2. **Policy-aware rule-based**: Different behavioral rules per policy type
3. **Baseline establishment**: Creates lookup table to identify unique LLM capabilities
4. **Fair comparison methodology**: Determines if LLM results exceed rule-based parameter space

### Codebase Reorganization (2025-09-04)
Based on professor feedback, reorganized to focus on fair comparison:
1. **Created `experiments/` directory**: Centralized experiment runners
2. **Created `analysis/` directory**: Consolidated analysis scripts
3. **Archived old results**: Moved to `archived_experiments/`
4. **Updated documentation**: Reflects QoL focus when traditional metrics are similar

### Research Focus Clarification (2025-09-02)
Professor feedback emphasized:
1. **QoL as the differentiator**: When infection rates are similar, QoL reveals policy impacts
2. **LLM randomness is a feature**: Natural variation reflects human behavior
3. **Don't match exactly**: Similar infection rates are sufficient for comparison
4. **Show what's missing**: Traditional ABM can't capture subjective experience

### Statistical Significance Achievement
Recent experiments achieved p < 0.05 for:
- Quality of Life differences between rule-based and LLM
- Behavioral coherence metrics
- Memory effect impact

## Quality of Life (QoL) Assessment

The simulation tracks agent well-being across four dimensions:
- **Economic**: Income from work activities vs. lost opportunities
- **Social**: Interactions and relationships vs. isolation
- **Psychological**: Mental health, stress, and anxiety levels
- **Health**: Physical health status and disease impact

Future development includes transitioning from rule-based to agent-based QoL evaluation using WHOQOL-BREF framework for more realistic subjective well-being assessment.