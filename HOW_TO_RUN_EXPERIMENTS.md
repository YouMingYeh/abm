# How to Run Experiments

## 🎯 ONE FILE FOR EVERYTHING: `run_experiment.py`

You only need this ONE file to run all experiments. No more confusion!

---

## 📊 Three Types of Experiments

### 1. **Compare Models** (Rule-based vs LLM)
Tests how rule-based and LLM models differ across policies.

```bash
# Quick test (7 days, 2 runs each)
python run_experiment.py compare_models --days 7 --runs 2

# Full experiment (14 days, 5 runs each)  
python run_experiment.py compare_models --days 14 --runs 5
```

**What you get:**
- Infection rates for each model+policy combination
- Quality of Life scores (LLM only)
- Behavioral patterns (go-out rate, mask rate)
- Results saved in `results/model_comparison_[timestamp]/`

---

### 2. **Parameter Sweep** (Test ALL possible rule-based behaviors)
Tests ALL parameter combinations to create a complete baseline lookup table.

```bash
# Quick sweep (7 days)
python run_experiment.py parameter_sweep --days 7

# Detailed sweep (14 days, more runs)
python run_experiment.py parameter_sweep --days 14 --runs 3
```

**What you get:**
- Lookup table showing all possible rule-based outcomes
- Ranges of infection/behavior rates 
- Use this to check if LLM shows unique behavior
- Results saved in `results/parameter_sweep_[timestamp]/`

---

### 3. **Single Run** (For testing)
Run one simulation to test settings.

```bash
# Test LLM with advisory policy
python run_experiment.py single_run --model llm --policy advisory

# Test rule-based with fear policy
python run_experiment.py single_run --model rule_based --policy fear_based
```

**Options:**
- `--model`: Choose `llm` or `rule_based`
- `--policy`: Choose `advisory`, `authoritative`, or `fear_based`
- `--days`: How many days to simulate

---

## 📁 Output Structure

All results go to the `results/` folder:

```
results/
├── model_comparison_20250908_143022/
│   ├── comparison_results.csv       # Main results table
│   ├── experiment_config.json       # Settings used
│   ├── llm_advisory_run0/          # Individual simulation data
│   └── ...
│
├── parameter_sweep_20250908_150133/
│   ├── parameter_lookup_table.csv   # THE IMPORTANT FILE!
│   ├── all_results.csv             # Raw data
│   └── ...
│
└── single_run_llm_advisory_20250908_151244/
    └── [simulation files]
```

---

## 🔍 Understanding Results

### Model Comparison Results
Look at `comparison_results.csv`:
- **infection_rate**: Final percentage infected
- **go_out_rate**: Average percentage going out daily
- **mask_rate**: Average mask compliance
- **qol_score**: Quality of life (-10 to +10, LLM only)

### Parameter Sweep Results  
Look at `parameter_lookup_table.csv`:
- Shows what outcomes are possible with rule-based
- If LLM results fall outside these ranges = unique behavior!

---

## 💡 Quick Start Examples

### "I want to test if LLM is different from rule-based"
```bash
python run_experiment.py compare_models --days 14 --runs 3
```

### "I want to see all possible rule-based behaviors"
```bash
python run_experiment.py parameter_sweep --days 7
```

### "I just want to test if everything works"
```bash
python run_experiment.py single_run --model llm --policy advisory --days 3
```

---

## ⚙️ Advanced Options

- `--workers`: Number of parallel simulations (default: 4)
- `--output`: Change output directory (default: results)

Example with all options:
```bash
python run_experiment.py compare_models --days 30 --runs 10 --workers 8 --output my_results
```

---

## 🐛 Troubleshooting

1. **"No module named..."** 
   - Run: `source abm_env/bin/activate`

2. **"API quota exceeded"**
   - LLM experiments hit API limits
   - Wait a bit or reduce `--runs`

3. **Takes too long**
   - Reduce `--days` or `--runs`
   - Increase `--workers` for more parallelism

---

## 📈 Next Steps

1. Run model comparison to see basic differences
2. Run parameter sweep to establish baseline
3. Compare LLM results against parameter sweep table
4. If LLM shows unique patterns = research breakthrough!