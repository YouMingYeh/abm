# Quick Start Guide for Brand New Users

## Setup (One-time)
```bash
cd /Users/yeyouming/Desktop/ABM
source abm_env/bin/activate  # If using virtualenv
export GOOGLE_API_KEY=your_key_here  # Or add to .env file
```

## Quick Test (5 minutes, no API costs)
```bash
# Test rule-based simulation
python3 main.py --model rule_based --days 3 --output-dir test_output/rule --seed 42 --report

# Test LLM simulation (dry-run mode - mock API calls)
python3 main.py --model llm --policy advisory --days 3 --output-dir test_output/llm --dry-run --seed 42 --report

# Check outputs
ls test_output/rule/
ls test_output/llm/
```

**What you should see:**
- `epidemic_summary.csv` - overall metrics (infection rate, peak day, etc.)
- `enhanced_metrics.csv` - detailed behavioral data per day
- `memory/` directory - agent memories (LLM only)
- `qol/` directory - quality of life assessments (LLM only)

## Full Research Experiment

### Step 1: Rule-Based Baseline (Establishes what rule-based CAN do)
```bash
# Test 100 parameter combinations (takes ~1 hour)
python3 run_experiment.py parameter_sweep --days 7 --runs 2

# Output: results/parameter_sweep_TIMESTAMP/parameter_lookup_table.csv
```

This creates a lookup table showing: "Given (go_out_prob=0.5, mask_prob=0.3), infection rate = X%"

### Step 2: LLM Experiments (Shows emergent behavior)
```bash
# Test LLM with different policies (takes ~2 hours, costs ~$5-10)
python3 run_experiment.py compare_models --models llm --policies advisory authoritative --days 7 --runs 5

# Output: results/compare_models_TIMESTAMP/
#   - llm_advisory_run0/, llm_advisory_run1/, ...
#   - llm_authoritative_run0/, llm_authoritative_run1/, ...
```

### Step 3: Compare Results
```bash
# Check if LLM results fall OUTSIDE rule-based parameter space
# (Manual comparison for now - need to implement automated comparison)

# 1. Check rule-based range
cat results/parameter_sweep_TIMESTAMP/parameter_lookup_table.csv | cut -d',' -f1-4 | head -20

# 2. Check LLM results
for dir in results/compare_models_TIMESTAMP/llm_*/; do
    echo "=== $dir ==="
    head -2 "$dir/epidemic_summary.csv"
done
```

## Understanding the Results

### Rule-Based Simulation
- Agents use fixed probabilities: `P(go_out) = 0.5`, `P(mask) = 0.3`
- Decisions are INDEPENDENT of policy language
- No memory, no reasoning, just random dice rolls

### LLM Simulation
- ALL 100 agents call LLM every 5 days (Day 0, 5, 10, 15...)
- Between sampling days, they PERSIST previous decisions (cost optimization)
- Agents have 10-day memory window
- Reflections generated day BEFORE sampling (Day 4 → used in Day 5 decisions)
- Quality of Life self-assessment (economic, psychological, social, health)

### Research Question
**Does LLM produce results that NO rule-based parameter combination can replicate?**

Example:
- Rule-based: With any (go_out_prob, mask_prob), infection rate = 20-40%
- LLM: Produces infection rate = 45% OR exhibits behavioral patterns impossible with fixed probabilities
- Conclusion: LLM shows emergent reasoning beyond parameter tuning

## Common Issues

1. **"ModuleNotFoundError: No module named 'pandas'"**
   - Solution: `pip3 install -r requirements.txt`

2. **"GOOGLE_API_KEY not set"**
   - Solution: `export GOOGLE_API_KEY=your_key` or create `.env` file

3. **"Results look identical between rule-based and LLM"**
   - Check QoL assessments (only in LLM): `cat results/llm_*/qol/*.csv`
   - Check memory evolution: `cat results/llm_*/memory/*.csv`
   - LLM behavioral patterns should show coherence over time

4. **"Too expensive to run"**
   - Use `--dry-run` flag for testing (mocks LLM calls)
   - Reduce `--days` (test with 3-7 days before full 30-day runs)
   - Reduce `--runs` (start with 2 runs instead of 10)

## Next Steps After Getting Results

1. **Visualize trends**: (TODO - need to create simple plotting script)
2. **Statistical tests**: (TODO - compare LLM vs rule-based with significance)
3. **Emergent behavior analysis**: (TODO - identify patterns unique to LLM)
