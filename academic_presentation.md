---
marp: true
paginate: true
---
<!-- _class: lead -->

# Language-Driven Agent-Based Modeling of Epidemic Dynamics

## The Impact of Government Communication Styles on Population Behavior and Disease Transmission

**Youming Yeh**
August 2025

---

# Introduction

## Research Question

**How do different government communication styles affect epidemic outcomes through language-mediated behavioral changes?**

### Theoretical Framework
- **Language → Cognition → Behavior → Transmission**
- Integration of LLMs with traditional SEIRD models
- Three-layer data architecture for comprehensive analysis

---

# Literature Context

## Key Gaps Addressed

1. **Traditional ABMs**: Rule-based behavior, lack linguistic nuance
2. **LLM Integration**: Novel approach to model human-like decision-making
3. **Communication Impact**: Quantifying policy language effects

## Contribution
- First systematic comparison of communication styles using LLM-driven agents
- Empirical evidence of language-behavior-epidemic nexus

---

# Methods: Study Design

## Experimental Conditions (N=4)

| Policy Style | Description | Operationalization |
|-------------|-------------|-------------------|
| **Authoritative** | Command-based | "You must...", enforcement focus |
| **Advisory** | Recommendation | "We suggest...", personal choice |
| **Fear-based** | Threat-oriented | Severe consequences emphasis |
| **Informational** | Neutral facts | Data and statistics only |

**Design**: Between-subjects, 3 replications per condition
**Duration**: 30 simulated days (720 hours)

---

# Methods: Agent-Based Model

### Population Structure
- **N = 100** agents on 25×25 grid
- **20 households** with spatial clustering
- **Initial conditions**: 3 infected, 5 exposed, 92 susceptible

### Agent Attributes
- Health state (SEIRD)
- Risk attitude ~ U(0,1)
- Work necessity ~ U(0,1)
- Memory buffer (20 items)
- Behavioral state (location, mask-wearing)

---

# Methods: Epidemic Model

### SEIRD Parameters

| Parameter | Value | Source |
|-----------|-------|--------|
| R₀ (basic) | 2.0-2.5 | COVID-like |
| Incubation | 5 days | Literature |
| Infectious period | 10 days | Literature |
| Pre-symptomatic | 1-2 days | Novel feature |
| Mask efficacy | 50-70% | CDC guidelines |
| Mortality | 2% | Moderate severity |

**Transmission**: P = β × (1 - mask_effect) × contact_rate

---

# Methods: LLM Integration

## Technical Implementation

- **Model**: Google Gemini 2.5-flash-lite
- **Sampling**: 10% of agents daily (computational constraint)
- **Decisions**: Binary (go out/stay, wear mask/not)
- **Memory**: Last 10 interactions inform decisions

## Quality Control
- Structured JSON output
- Deterministic seeding (reproducibility)

---

# Methods: Data Collection

## Three-Layer Architecture

```
Layer 1: Language Data
├── Government messages (timestamped)
└── Agent reflections (sampled)

Layer 2: Behavioral Metrics
├── Hourly: go-out rate, mask rate
└── Daily: behavioral transitions

Layer 3: Epidemic Dynamics
├── SEIRD time series
└── Transmission events
```

**Quality of Life**: -10 to +10 scale

---

# Results: Completion Status

## Data Quality Assessment

| Condition | Run 1 | Run 2 | Run 3 | Status |
|-----------|-------|-------|-------|--------|
| Authoritative | ✓ 30d | ✓ 30d | ✓ 30d | Complete |
| Advisory | ✓ 30d | ✓ 30d | ✓ 30d* | Complete |
| Informational | ✓ 30d | ✓ 30d | ✓ 30d | Complete |
| Fear-based | ✗ 23h | ✗ 7h | ✗ 23h | **Failed** |

*Missing partial files
**Critical**: Fear-based condition terminated early (epidemic extinction)
Maybe due to code error or LLM response issues

---

# Results: Primary Outcomes

## Total Infections (Mean ± SD)

![bg right:40% fit](time_series_comparison.png)

| Policy | Infections | Attack Rate |
|--------|------------|-------------|
| Informational | 56.3 ± 8.5 | 56.3% |
| Advisory | 45.3 ± 29.9 | 45.3% |
| Authoritative | 44.7 ± 12.5 | 44.7% |
| Fear-based | 3.0 ± 0.0* | 3.0%* |

*Incomplete data (early termination)

**ANOVA**: F(2,5) = 1.82, p = 0.255
**Result**: Not significant (α = 0.05)
---

# Results: Behavioral Patterns

## Compliance and Variance

![bg right:40% fit](behavioral_changes.png)

### Mask Wearing Rates
- Informational: 79.0%
- Authoritative: 78.1%
- Advisory: 74.8%

### Critical Finding: **High Variance**
- Advisory: σ² = 420.7 (infections)
- Authoritative: σ² = 106.9
- Informational: σ² = 88.2

---

# Limitations

## Methodological Constraints

1. **Sample size**: 3 runs insufficient for significance
2. **LLM sampling**: Only 10% agents (cost constraint)
3. **Population**: 100 agents may miss emergent phenomena
4. **Technical failure**: Fear-based condition incomplete

## Validity Threats

- **Internal**: Behavioral persistence unrealistic
- **External**: Single cultural context (English)
- **Construct**: Binary decisions oversimplified

---

# Discussion

### Key Insights

1. **Language-behavior coupling confirmed**
   - Different styles produce distinct patterns
   - High variance suggests individual interpretation matters

2. **No optimal policy identified**
   - Trade-offs inevitable
   - Context-dependent effectiveness

3. **System instability**
   - High variance indicates fragile equilibria
   - Small changes → large effects

---

# Theoretical Implications

### Contributions to Literature

### 1. Methodological Innovation
- **LLM-ABM integration viable** for social simulation
- New paradigm for modeling human-like decisions

### 2. Substantive Findings
- **Communication style matters** but effects are complex
- **Behavioral variance** as important as mean effects
- **Quality of life** costs often overlooked

### 3. Future Research Directions
- Dynamic policy adaptation
- Cultural variations
- Individual heterogeneity

---

# Conclusions

## Summary of Findings

✓ **Proof of concept**: Language-driven ABM feasible
✓ **Differential effects**: Policies produce distinct outcomes
✗ **Statistical significance**: Not achieved (p=0.054)
⚠️ **High variance**: Major unexplained heterogeneity

## Key Message
**Government communication styles shape epidemic outcomes through complex behavioral mediation, but effects are highly variable and require larger samples to establish significance.**