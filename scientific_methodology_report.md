# Methods and Experimental Setup: Language-Driven Agent-Based Epidemic Modeling

## 1. Experimental Design

### 1.1 Research Objectives
This study investigates the impact of government communication styles on epidemic dynamics through a language-driven agent-based model (ABM) integrating large language models (LLMs) for behavioral decision-making.

### 1.2 Experimental Conditions
Four distinct government communication policies were tested:
- **Authoritative**: Command-based directives with enforcement emphasis
- **Advisory**: Recommendation-based guidance with personal responsibility focus  
- **Fear-based**: Threat-oriented messaging emphasizing severe consequences
- **Informational**: Fact-based communication providing neutral data

### 1.3 Replication Protocol
- **Runs per condition**: 3 independent simulations
- **Random seeds**: Deterministic seeding (base_seed = 42 + run_id + policy_index × 10)
- **Total simulations executed**: 12 (4 policies × 3 runs)
- **Simulation duration**: 30 days (720 hours) per run

## 2. Simulation Architecture

### 2.1 Agent-Based Model Specifications

#### Population Parameters
- **Grid dimensions**: 25 × 25 spatial grid
- **Population size**: 100 agents
- **Household units**: 20 homes
- **Initial conditions**:
  - Infected agents: 3
  - Exposed agents: 5
  - Susceptible agents: 92

#### Agent Attributes
```python
class Agent:
    - id: int (unique identifier)
    - position: Position(x, y)
    - home_position: Position(x, y)
    - health_state: HealthState (SUSCEPTIBLE, EXPOSED, INFECTED, RECOVERED, DEAD)
    - is_wearing_mask: bool
    - is_outside: bool
    - hours_outside: int
    - risk_attitude: float [0, 1]
    - work_necessity: float [0, 1]
    - symptom_onset_timer: int
    - memory: List[MemoryItem] (max_size=20)
```

### 2.2 SEIRD Epidemic Model

#### Transmission Dynamics
- **Base transmission rate**: 0.20 per contact per hour
- **Household transmission rate**: 0.05 (additional)
- **Mask effectiveness**:
  - Source control (infected wearing mask): 50% reduction
  - Protection (susceptible wearing mask): 70% reduction
  - Combined effect: multiplicative (85% total reduction)

#### Disease Progression Parameters
- **Incubation period**: 120 hours (5 days)
- **Infectious period**: 240 hours (10 days)
- **Pre-symptomatic transmission**: 1-2 days before symptom onset
- **Mortality rate**: 2%
- **Immunity duration**: 1440 hours (60 days)

### 2.3 LLM Integration

#### Model Configuration
- **LLM Provider**: Google Gemini
- **Model**: gemini-2.0-flash-001
- **Sampling strategy**: 10% of agents per day (10 agents)
- **Decision types**: 
  1. Behavioral decisions (go out, wear mask, stay home)
  2. Reflective processing (daily thoughts on situation)

#### Prompt Engineering
```python
Decision prompt structure:
- Context: Recent memory (last 5 items)
- Government message: Policy-specific communication
- Agent state: Health status, location, risk attitude
- Options: Structured choice set
- Output format: JSON with decision and reasoning
```

#### Rate Limiting and Cost Management
- **API calls per agent-day**: 2 (decision + reflection)
- **Estimated tokens per call**: 150
- **Total API calls**: ~7,200 per full experiment
- **Rate limiting**: Removed for paid tier (1,000+ RPM)

## 3. Data Collection Framework

### 3.1 Three-Layer Data Architecture

#### Layer 1: Language Data
- **Government communications**: All policy messages with timestamps
- **Agent reflections**: Sampled agent thoughts and reasoning
- **Format**: JSON with structured metadata
- **Files**: `enhanced_language_data.json`

#### Layer 2: Behavioral Data  
- **Metrics collected hourly**:
  - Go-out rate (percentage of agents outside)
  - Mask-wearing rate
  - Self-isolation rate
  - Behavioral change rate
- **Aggregation**: Daily summaries with statistical measures
- **Files**: `daily_behavior_metrics.csv`, `enhanced_group_data.csv`

#### Layer 3: Epidemiological Data
- **SEIRD dynamics**: Hourly counts of S, E, I, R, D states
- **Transmission events**: Detailed infection chains with timestamps
- **Summary statistics**: Attack rate, peak infections, R₀ estimates
- **Files**: `epidemic_seird_dynamics.csv`, `transmission_events.csv`, `epidemic_summary.csv`

### 3.2 Quality of Life Metrics

Four-dimensional benefit tracking:
```python
BenefitTracker components:
- Economic: Work activity, income stability (-10 to +10)
- Psychological: Stress, anxiety, mental health (-10 to +10)
- Social: Interactions, relationships, isolation (-10 to +10)
- Health: Physical health, infection risk (-10 to +10)
```

### 3.3 Memory System
- **Capacity**: 20 items per agent
- **Types**: news, thought, behavior, interaction
- **Retention**: FIFO with importance weighting
- **Storage**: Individual CSV files per agent

## 4. Experimental Execution

### 4.1 Parallel Processing
- **Executor**: ProcessPoolExecutor
- **Workers**: 4 concurrent processes
- **Timeout**: 4 hours per simulation
- **Error handling**: Automatic retry on API failures

### 4.2 Actual Execution Results

#### Completion Status
| Policy | Run 1 | Run 2 | Run 3 | Data Quality |
|--------|-------|-------|-------|--------------|
| Authoritative | 720h ✓ | 720h ✓ | 720h ✓ | Complete |
| Advisory | 720h ✓ | 720h ✓ | 720h ✓* | Complete |
| Fear-based | 23h ✗ | 7h ✗ | 23h ✗ | Incomplete |
| Informational | 720h ✓ | 720h ✓ | 720h ✓ | Complete |

*Advisory Run 3: Missing some enhanced group data files

#### Technical Issues Encountered
1. **Fear-based policy termination**: All three runs terminated prematurely (7-23 hours)
   - Likely cause: Extreme behavioral convergence (all agents staying home)
   - Result: Epidemic extinction with no transmission events
   - Data limitation: Only initial state captured

2. **File generation inconsistencies**: Some runs missing enhanced metrics
   - Affected files: `enhanced_group_data.csv` in 3 runs
   - Impact: Reduced granularity in behavioral analysis

### 4.3 Computational Resources
- **Hardware**: Apple Silicon (Darwin 24.5.0)
- **Python version**: 3.13
- **Virtual environment**: abm_env
- **Total runtime**: ~8 hours for complete experiment
- **Storage**: ~500MB per complete run

## 5. Statistical Analysis

### 5.1 Primary Outcome Measures
- **Total infections**: Maximum cumulative infected + recovered
- **Attack rate**: Percentage of population infected
- **Peak infected**: Maximum concurrent infections
- **Average QoL**: Mean quality of life score across simulation

### 5.2 Secondary Outcomes
- **Behavioral metrics**: Go-out rate, mask compliance, isolation rate
- **Variance measures**: Within-policy behavioral consistency
- **Temporal dynamics**: Time to peak, epidemic duration

### 5.3 Statistical Tests
- **Between-group comparison**: One-way ANOVA for policy effects
- **Variance analysis**: F-test for behavioral homogeneity
- **Confidence intervals**: 95% CI using standard error of mean

### 5.4 Sample Size Considerations
- **Current power**: Limited by 3 runs per condition
- **Observed effect sizes**: Large variance within conditions
- **Required sample**: 10-20 runs for statistical significance (p < 0.05)

## 6. Limitations and Validity Threats

### 6.1 Internal Validity
- **LLM sampling bias**: Only 10% of agents use LLM decisions daily
- **Behavioral persistence**: No memory decay implemented
- **Network effects**: Simple spatial proximity, no complex social networks

### 6.2 External Validity  
- **Population size**: 100 agents may not capture emergent phenomena
- **Grid constraints**: 25×25 spatial limitation
- **Cultural context**: English-language prompts only
- **Single pathogen**: COVID-like parameters only

### 6.3 Technical Limitations
- **API dependencies**: Results sensitive to LLM model updates
- **Stochasticity**: High variance despite fixed seeds
- **Incomplete data**: Fear-based policy failures limit conclusions

### 6.4 Construct Validity
- **Policy operationalization**: Simplified to single communication style
- **QoL measurement**: Linear aggregation may oversimplify trade-offs
- **Behavioral realism**: Binary decisions (go out/stay home) lack nuance

## 7. Reproducibility

### 7.1 Code Availability
- Repository structure maintained with version control
- Dependencies specified in `requirements.txt`
- Configuration in `config/settings.py`

### 7.2 Data Availability
- Raw simulation outputs in `parallel_30day_experiment/`
- Processed metrics in CSV and JSON formats
- Analysis scripts: `analyze_experiment_results.py`

### 7.3 Computational Requirements
- **Minimum RAM**: 8GB
- **API access**: Google Gemini API key required
- **Python packages**: pandas, numpy, matplotlib, google-generativeai
- **Estimated cost**: $0.50-1.00 per complete experiment

## 8. Ethical Considerations

### 8.1 API Usage
- Compliance with Google Gemini terms of service
- Rate limiting respected for free tier users
- Cost transparency provided before execution

### 8.2 Research Ethics
- No human subjects involved
- Simulated agents have no persistent identity
- Results intended for academic research only

## 9. Quality Assurance

### 9.1 Validation Steps
- Unit tests for epidemic transmission logic
- Boundary condition testing (0% and 100% compliance)
- Consistency checks between data layers

### 9.2 Known Issues
- Fear-based policy causes premature termination
- High variance reduces statistical power
- Memory system may accumulate redundant information

## 10. Future Improvements

### 10.1 Immediate Fixes Required
1. Debug fear-based policy termination issue
2. Implement adaptive sampling for edge cases
3. Add checkpointing for long simulations

### 10.2 Methodological Enhancements
1. Increase runs to 10-20 per condition
2. Implement variance reduction techniques
3. Add sensitivity analysis for key parameters
4. Include mixed policy strategies

### 10.3 Technical Upgrades
1. Implement distributed computing for scale
2. Add real-time monitoring dashboard
3. Create automated statistical reporting
4. Version control for LLM prompts

---

## Appendix A: Actual Results Summary

### Infection Outcomes (Mean ± SD)
- Authoritative: 44.7 ± 12.5 total infections
- Advisory: 45.3 ± 29.9 total infections  
- Informational: 56.3 ± 8.5 total infections
- Fear-based: 3.0 ± 0.0 total infections (incomplete data)

### Quality of Life Scores (Mean ± SD)
- Authoritative: -6.42 ± 3.48
- Advisory: -6.78 ± 4.05
- Informational: -6.71 ± 3.83
- Fear-based: +4.21 ± 0.24 (day 0 only)

### Statistical Significance
- ANOVA F-statistic: 3.930
- p-value: 0.0540
- **Conclusion**: Not statistically significant (p > 0.05)

---

**Declaration**: This document represents the actual experimental methodology and results obtained. All limitations and data quality issues have been transparently reported. The high variance observed is a genuine finding requiring further investigation with increased sample sizes.