# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an Agent-Based Model (ABM) epidemic simulation with Language Model (LLM) integration. The simulation models individual agents making decisions about daily activities (going out, wearing masks, staying home) during an epidemic scenario, with government communication policies influencing behavior through natural language.

## Key Components

### Core Architecture

- **models/**: Core data structures and entities
  - `agent.py`: Individual agent behavior and decision-making
  - `position.py`: Spatial positioning system
  - `metrics.py`: Simulation metrics and data collection
  - `memory.py`: Agent memory management system
  - `enums.py`: Shared enumerations (HealthState, AgentState, etc.)

- **simulation/**: Main simulation controller
  - `simulation.py`: Core simulation orchestration with Government class

- **epidemic/**: Disease transmission engine
  - `transmission.py`: SEIRD model implementation with transmission logic

- **llm/**: Language model integration
  - `decision_maker.py`: Google Gemini API integration for agent decisions
  - `sampled_decision_maker.py`: Production decision maker with agent sampling (10 agents/day)
  - `temporal_decision_maker.py`: Cost-optimized decision maker with 80-95% cost reduction
  - `cost_utils.py`: Cost tracking, estimation, and budget management utilities

- **config/**: Configuration management
  - `settings.py`: Dataclass-based configuration system

- **visualization/**: Terminal rendering
  - `display.py` and `renderer.py`: Real-time terminal visualization

- **analysis/**: Comprehensive analysis system
  - `semantic_analyzer.py`: Language-driven semantic analysis
  - `batch_experiment.py`: Multi-run experimental framework
  - `adaptive_experiment.py`: Variance-based adaptive resource allocation (NEW)
  - `statistical_analyzer.py`: Statistical testing and effect size calculations
  - `metrics_definitions.py`: Core metrics definitions and calculations
  - `visualization.py`: Research-grade visualization system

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

### Cost-Optimized Experiments (NEW)

```bash
# Run cost-optimized experiment with budget constraint
python3 run_cost_optimized_experiment.py --budget 50

# Dry run to estimate costs without API calls
python3 run_cost_optimized_experiment.py --dry-run

# Conservative pilot-only run
python3 run_cost_optimized_experiment.py --pilot-runs 3 --max-runs 3

# Demo cost optimization features without API calls
python3 cost_optimized_demo.py
```

### Experiment Management

```bash
# Run comparative experiments across policy styles
python3 experiments/run_experiments.py

# Run professor experiment (4 policies × N runs each)
cd experiments
source ../abm_env/bin/activate
python3 run_professor_experiment.py --runs 3 --use-sampling --max-workers 4
```

This generates reports in `results/[policy_style]/simulation_report.txt` and creates a summary in `results/summary_report.md`.

### Comprehensive Analysis System

```bash
# Run complete analysis pipeline with semantic analysis, statistics, and visualization
python3 run_comprehensive_analysis.py

# Custom analysis settings
python3 run_comprehensive_analysis.py --runs 20 --workers 8

# Analyze existing results without re-running simulations
python3 run_comprehensive_analysis.py --skip-simulation

# Install additional analysis dependencies
pip3 install -r analysis_requirements.txt
```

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

**IMPORTANT**: By default, main.py uses `SampledDecisionMaker` which only samples 10 agents per day for LLM decisions to reduce costs.

### Cost Optimization Features (NEW)

1. **Temporal Decision Maker**: Reduces LLM calls by 80-95% through:
   - Sentinel agents (only 20% use LLM)
   - Key decision points (daily planning, policy updates, critical events)
   - Rule-based fallback for non-sentinel agents

2. **Budget Management**: Real-time cost tracking with:
   - Usage alerts at 50%, 80%, 90% thresholds
   - Cost estimates before running experiments
   - Support for different model pricing tiers

3. **Adaptive Experiments**: Variance-based resource allocation:
   - Pilot runs to estimate variance
   - More runs allocated to high-variance conditions
   - Maintains statistical power while reducing costs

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

## File Structure Notes

- `main.py`: Entry point with comprehensive argument parsing
- `experiments/`: All experiment scripts
  - `run_experiments.py`: Batch experiment runner
  - `run_professor_experiment.py`: 4 scenarios × N runs experiment
  - `run_cost_optimized_experiment.py`: Budget-conscious runner
- `tests/`: Test scripts
- `examples/`: Example and demo scripts
- `scripts/`: Shell scripts for parallel execution
- `requirements.txt`: Core Python dependencies
- `analysis_requirements.txt`: Additional dependencies for analysis modules
- `results/`: Default output directory for simulation data
- `.env`: Environment variables (GOOGLE_API_KEY)

## Research Context

This is a research tool for studying the relationship between government communication styles and epidemic outcomes. The simulation quantifies how different policy narratives affect individual behavior and collective health outcomes through natural language processing.

### Research Methodology

The simulation implements a three-layer architecture:
1. **Language Layer**: Government communication and agent reflections using LLM
2. **Behavior Layer**: Agent decisions driven by language processing
3. **Transmission Layer**: SEIRD epidemiological model

### Core Research Questions
- How do different policy communication styles affect agent behavior?
- What linguistic indicators predict behavioral changes?
- How do language-driven decisions impact epidemic dynamics?
- Can we achieve statistically significant findings within budget constraints?

### Key Metrics
- **go_out_rate**: Economic activity vs. health risk trade-off
- **infected_peak_day**: Epidemic timing and healthcare resource planning
- **total_cases**: Overall policy effectiveness in disease control
- **semantic_anxiety_level**: Psychological impact of policy language
- **behavioral_change_rate**: Policy sensitivity and adaptation speed
- **cost_per_finding**: Research efficiency metric (NEW)

## Language Support

The system supports both English and Chinese language modes, with comprehensive Chinese documentation in READMD.md detailing theoretical framework and methodology.

## Recent Critical Updates

### Transmission Model Fix (2025-07-22)
The epidemic transmission engine was fundamentally updated to:
1. **Account for mask-wearing**: Masks now reduce transmission (50% for source, 70% for target)
2. **Pre-symptomatic transmission**: 1-2 day delay before symptoms and self-isolation
3. **Initial exposed agents**: Can start with both infected and exposed agents
4. **Fixed agent attributes**: Added `symptom_onset_timer` to Agent class

### Known Issues
- Simulations with `--report` flag only generate summary reports, not CSV data files
- ProcessPoolExecutor parallelization may not work as expected; use shell scripts for true concurrency
- Default transmission parameters may need adjustment for realistic epidemic spread

## Parallel Execution

For true concurrent execution of multiple scenarios:
```bash
# Use the shell script approach
./scripts/run_4_concurrent.sh
```

This bypasses Python multiprocessing limitations and runs simulations in separate OS processes.