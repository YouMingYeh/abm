# ABM Epidemic Simulation - Policy Context Comparison

## Research context

Research project exploring policy communication in agent-based epidemic simulation. The implementation compares rule-based and LLM decision makers across authoritative, advisory, and fear-based policy contexts. Draft manuscripts in this repository do not establish peer-reviewed publication. Simulated outcomes and agent self-assessments are not evidence of real-world clinical or policy effects.

[Author portfolio](https://yym.vercel.app) · [CV](https://github.com/YouMingYeh/CV)

## Overview
Enhanced Agent-Based Model demonstrating how **policy language context** affects decision-making:

### **2 Decision Makers × 3 Policy Contexts = 6 Conditions**
- **Rule-based** (traditional ABM) - No QoL, same decisions regardless of policy language
- **LLM with reflection** (generative ABM) - Self-assessed QoL, responds to policy nuances

### **3 Policy Language Styles:**
- **Authoritative**: "You must stay home..." (firm, commanding)
- **Advisory**: "We recommend considering..." (suggestions, flexibility)  
- **Fear-based**: "Rising deaths threaten..." (warnings, urgency)

## Quick Start

### Run Ablation Experiment
```bash
# Set up environment
pip install -r requirements.txt
pip install -r analysis_requirements.txt

# Set Google API key (for LLM conditions)
export GOOGLE_API_KEY="your-gemini-api-key"

# Run 6-condition comparison (2 runs, 7 days each = 12 simulations total)  
python experiments/run_ablation_experiment.py --runs 2 --days 7

# Analyze results
python analysis/analyze_experiment_results.py --input-dir policy_comparison_*
python analysis/create_professor_plots.py --data-dir policy_comparison_*
```

### Expected Results
**Professor's Key Insight**: Traditional ABM can't distinguish between policy contexts, but Generative ABM can!

```
POLICY COMPARISON TABLE
=======================
Attack Rate (%) by Decision Maker and Policy:
                   authoritative  advisory  fear_based
rule_based              26.0       26.1       25.9     <- Same!
llm_with_reflection     24.8       25.2       26.1     <- Similar range

Quality of Life by Decision Maker and Policy:  
                   authoritative  advisory  fear_based
rule_based               NaN        NaN        NaN     <- Can't assess
llm_with_reflection     -1.2       +0.8       -2.1     <- Different!
```

**The Breakthrough**: Even with similar infection rates (~25-26%), only LLM agents reveal:
- **Authoritative policy** → Lower QoL (stress from commands)
- **Advisory policy** → Higher QoL (balanced autonomy) 
- **Fear-based policy** → Lowest QoL (anxiety from warnings)

This demonstrates what traditional ABM **cannot capture**: the subjective impact of policy communication styles!

## Core Research Value
**Traditional metrics miss subjective experience.** When epidemic outcomes are similar, LLM-based ABM captures Quality of Life differences that traditional rule-based ABM cannot.

## Project Structure
```
├── main.py                    # Entry point
├── experiments/
│   └── run_ablation_experiment.py
├── analysis/                  # Statistical analysis
├── models/                    # Agents, memory, metrics
├── llm/                       # Decision makers
├── simulation/                # Core simulation
├── epidemic/                  # Disease transmission
├── config/                    # Configuration
└── CLAUDE.md                  # Detailed instructions
```