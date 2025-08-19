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
  - `benefit_tracker.py`: Economic, psychological, social, and health benefit tracking
  - `enhanced_metrics.py`: Comprehensive research data collection per professor requirements

- **simulation/**: Main simulation controller
  - `simulation.py`: Core simulation orchestration with Government class

- **epidemic/**: Disease transmission engine
  - `transmission.py`: SEIRD model implementation with transmission logic

- **llm/**: Language model integration
  - `sampled_decision_maker.py`: Production decision maker with agent sampling (configurable, default 10 agents/day)

- **config/**: Configuration management
  - `settings.py`: Dataclass-based configuration system

- **visualization/**: Terminal rendering
  - `display.py` and `renderer.py`: Real-time terminal visualization

- **Analysis scripts** (in root directory):
  - `analyze_experiment_results.py`: Statistical analysis of multi-run experiments
  - `analyze_statistical_significance.py`: ANOVA and statistical testing
  - `create_professor_plots.py`: Generate comprehensive visualizations
  - `create_professor_final_report.py`: Create academic reports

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

### Parallel Experiments

```bash
# Run parallel 30-day experiment (4 policies × N runs each)
python3 run_experiment_parallel.py --runs 3 --days 30

# Run with custom sample rate for LLM
python3 run_experiment_parallel.py --sample-rate 0.1 --max-workers 4

# Analyze experiment results with statistical significance testing
python3 analyze_experiment_results.py --input-dir results_10runs_30days

# Generate statistical significance analysis
python3 analyze_statistical_significance.py --data-dir results_10runs_30days

# Create comprehensive plots for professor
python3 create_professor_plots.py --data-dir results_10runs_30days

# Generate final report for professor
python3 create_professor_final_report.py --data-dir results_10runs_30days
```

### Shell Scripts for True Parallel Execution

```bash
# Run 10 runs experiment with true OS-level parallelism
chmod +x run_10runs_experiment.sh
./run_10runs_experiment.sh
```

Note: Python's ProcessPoolExecutor may not achieve true parallelism due to GIL. Use shell scripts for genuine concurrent execution.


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

**IMPORTANT**: By default, main.py uses `SampledDecisionMaker` which samples a configurable percentage of agents per day for LLM decisions to reduce costs. Default is 10% (10 agents out of 100).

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
- `run_experiment_parallel.py`: Parallel experiment runner for multiple policy styles
- `run_10runs_experiment.sh`: Shell script for true parallel execution
- `requirements.txt`: Core Python dependencies
- `analysis_requirements.txt`: Additional dependencies for analysis modules
- `results_10runs_30days/`: Sample experimental results directory
- `parallel_30day_experiment/`: Another experimental results directory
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
- **attack_rate**: Final proportion of population infected
- **quality_of_life_score**: Composite measure of agent well-being across economic, social, psychological, and health dimensions
- **behavioral_change_rate**: Policy sensitivity and adaptation speed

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

## Recent Critical Updates

### Transmission Model Fix (2025-07-22)
The epidemic transmission engine was fundamentally updated to:
1. **Account for mask-wearing**: Masks now reduce transmission (50% for source, 70% for target)
2. **Pre-symptomatic transmission**: 1-2 day delay before symptoms and self-isolation
3. **Initial exposed agents**: Can start with both infected and exposed agents
4. **Fixed agent attributes**: Added `symptom_onset_timer` to Agent class

### Statistical Significance Achievement (Latest)
Recent experiments with 10 runs per policy have achieved p < 0.05 for key metrics:
- Attack rate differences between policies
- Quality of life scores
- Go-out rates

### Known Issues
- ProcessPoolExecutor parallelization may not achieve true concurrency due to Python GIL; use shell scripts for genuine parallel execution
- Default transmission parameters may need tuning for specific epidemic scenarios

## Quality of Life (QoL) Assessment

The simulation tracks agent well-being across four dimensions:
- **Economic**: Income from work activities vs. lost opportunities
- **Social**: Interactions and relationships vs. isolation
- **Psychological**: Mental health, stress, and anxiety levels
- **Health**: Physical health status and disease impact

Future development includes transitioning from rule-based to agent-based QoL evaluation using WHOQOL-BREF framework for more realistic subjective well-being assessment.