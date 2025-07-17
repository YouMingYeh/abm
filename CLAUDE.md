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

- **config/**: Configuration management
  - `settings.py`: Dataclass-based configuration system

- **visualization/**: Terminal rendering
  - `display.py` and `renderer.py`: Real-time terminal visualization

- **analysis/**: Comprehensive analysis system (NEW)
  - `semantic_analyzer.py`: Language-driven semantic analysis
  - `batch_experiment.py`: Multi-run experimental framework
  - `statistical_analyzer.py`: Statistical testing and effect size calculations
  - `metrics_definitions.py`: Core metrics definitions and calculations
  - `visualization.py`: Research-grade visualization system

## Development Commands

### Running Simulations

```bash
# Basic simulation (default: 100 agents, 25x25 grid, 168 hours)
python3 main.py

# Run with specific parameters
python3 main.py --grid 40 --agents 50 --homes 15 --hours 48

# Run experimental conditions
python3 main.py --experiment authoritative  # Government uses authoritative communication
python3 main.py --experiment advisory      # Government uses advisory communication
python3 main.py --experiment fear_based    # Government uses fear-based communication

# Generate report without real-time visualization
python3 main.py --report

# Disable epidemic simulation (baseline behavior)
python3 main.py --no-epidemic
```

### Experiment Management

```bash
# Run comparative experiments across policy styles
python3 run_experiments.py
```

This generates reports in `results/[policy_style]/simulation_report.txt` and creates a summary in `results/summary_report.md`.

### Comprehensive Analysis System (NEW)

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

The comprehensive analysis system implements the professor's research framework:
- **Semantic Analysis**: Extracts linguistic indicators from agent reflections
- **Batch Experiments**: Runs multiple simulations per policy for statistical significance
- **Core Metrics**: Focuses on go-out rate, infected peak day, and total cases
- **Statistical Testing**: ANOVA, t-tests, and effect size calculations
- **Visualization**: Research-grade charts and comprehensive dashboards

### Environment Setup

```bash
# Install dependencies
pip3 install -r requirements.txt

# Set up Google Gemini API key
export GOOGLE_API_KEY=your_key_here
# or create .env file with GOOGLE_API_KEY=your_key_here
```

## Configuration System

The simulation uses dataclass-based configuration with four main config types:

- `SimulationConfig`: Grid size, agent count, timing parameters
- `EpidemicConfig`: Disease parameters (transmission rates, incubation periods)
- `VisualizationConfig`: Display settings and rendering options
- `GovernmentConfig`: Communication styles and policy language

## LLM Integration

The system uses Google Gemini API for:
- Agent decision-making (go out, wear mask, stay home)
- Government policy communication generation
- Natural language memory processing

LLM features are optional - the simulation falls back to rule-based behavior if no API key is provided.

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

## File Structure Notes

- `main.py`: Entry point with comprehensive argument parsing
- `run_experiments.py`: Batch experiment runner for policy comparisons
- `requirements.txt`: Python dependencies (pydantic, google-genai, python-dotenv, pandas)
- `results/`: Output directory for simulation data and reports
- `simulation_log.txt`: Runtime logging output

## Language Support

The system supports both English and Chinese language modes, with research documentation available in Chinese (READMD.md contains detailed methodology in Chinese).

## Research Context

This is a research tool for studying the relationship between government communication styles and epidemic outcomes. The simulation quantifies how different policy narratives affect individual behavior and collective health outcomes through natural language processing.

## Research Methodology (NEW)

### Theoretical Framework
The simulation implements a three-layer architecture:
1. **Language Layer**: Government communication and agent reflections using LLM
2. **Behavior Layer**: Agent decisions (go out, wear mask, stay home) driven by language
3. **Transmission Layer**: SEIRD epidemiological model with explicit transmission formulas

### Core Research Questions
- How do different policy communication styles affect agent behavior?
- What linguistic indicators predict behavioral changes?
- How do language-driven decisions impact epidemic dynamics?

### Analysis Pipeline
1. **Semantic Analysis**: Extract worry, risk assessment, and avoidance language patterns
2. **Batch Experiments**: Run 10+ simulations per policy for statistical power
3. **Statistical Testing**: Compare three core metrics across policy styles
4. **Effect Size Calculation**: Measure practical significance using Cohen's d
5. **Visualization**: Generate publication-ready charts and dashboards

### Key Metrics
- **go_out_rate**: Economic activity vs. health risk trade-off
- **infected_peak_day**: Epidemic timing and healthcare resource planning
- **total_cases**: Overall policy effectiveness in disease control
- **semantic_anxiety_level**: Psychological impact of policy language
- **behavioral_change_rate**: Policy sensitivity and adaptation speed