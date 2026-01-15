#!/usr/bin/env python3
"""
MAIN EXPERIMENT RUNNER
======================
This is the ONLY file you need to run experiments.

Three experiment types:
1. compare_models: Compare Rule-based vs LLM across different policies
2. parameter_sweep: Test many rule-based parameter combinations  
3. single_run: Run a single simulation with specific settings

Usage Examples:
--------------
# Compare rule-based vs LLM:
python run_experiment.py compare_models --days 14 --runs 3

# Test rule-based parameter space:
python run_experiment.py parameter_sweep --days 7 

# Single test run:
python run_experiment.py single_run --model llm --policy advisory --days 7
"""

import os
import sys
import subprocess
import json
import pandas as pd
import numpy as np
from datetime import datetime
import argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import itertools
from typing import Dict, List, Optional

# Import centralized constants
from config.constants import (
    BASE_TRANSMISSION_RATE,
    HOUSEHOLD_TRANSMISSION_RATE,
    INITIAL_INFECTED,
    INITIAL_EXPOSED,
    SEED_BASE,
    DEFAULT_GO_OUT_PROBABILITY,
    DEFAULT_MASK_PROBABILITY,
    DEFAULT_SAMPLE_SIZE,
    LLM_MODEL_NAME,
    SIMULATION_TIMEOUT_SECONDS,
    GO_OUT_PROB_RANGE,
    MASK_PROB_RANGE,
)


# ============================================================================
# EXPERIMENT 1: MODEL COMPARISON EXPERIMENT (Rule-based vs LLM)
# ============================================================================

def compare_models_experiment(days=14, runs_per_condition=3, output_dir="results",
                              max_workers=4, models="both", policies=None, resume_from=None):
    """
    Compare Rule-based vs LLM models with different policy types.

    This answers: "How do LLM and rule-based models differ in outcomes and QoL?"

    Args:
        days: How many days to simulate
        runs_per_condition: How many times to repeat each condition
        output_dir: Where to save results
        max_workers: How many parallel simulations
        models: "both", "llm", or "rule_based"
        policies: List of policies or None for default ["advisory"]
        resume_from: Path to existing experiment directory to resume from (e.g., "results/model_comparison_20251106_153705")

    Returns:
        Path to results directory
    """

    # Setup - either resume or create new
    if resume_from:
        results_dir = resume_from
        if not os.path.exists(results_dir):
            raise ValueError(f"Resume directory does not exist: {results_dir}")
        print(f"\n🔄 RESUMING EXPERIMENT from: {results_dir}")

        # Load existing config to maintain consistency
        config_file = f"{results_dir}/experiment_config.json"
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                saved_config = json.load(f)
                # Override parameters with saved config if not explicitly provided
                if policies is None and 'policies' in saved_config:
                    policies = saved_config['policies']
                    print(f"   Using saved policies: {policies}")
                if 'models' in saved_config:
                    saved_models = saved_config['models']
                    print(f"   Saved models: {saved_models}")
    else:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_dir = f"{output_dir}/model_comparison_{timestamp}"
        os.makedirs(results_dir, exist_ok=True)

    # Default to single policy for fair comparison
    if policies is None:
        policies = ["advisory"]

    # Determine which models to test
    if models == "both":
        test_models = ["rule_based", "llm"]
    elif models == "llm":
        test_models = ["llm"]
    elif models == "rule_based":
        test_models = ["rule_based"]
    else:
        raise ValueError(f"Invalid models argument: {models}")

    print("\n" + "="*60)
    print("🔬 MODEL COMPARISON EXPERIMENT")
    print("="*60)
    print(f"Models: {', '.join(test_models)}")
    print(f"Policies: {', '.join(policies)}")
    print(f"Runs per condition: {runs_per_condition}")
    print(f"Simulation days: {days}")
    print(f"Output: {results_dir}")

    if 'rule_based' in test_models:
        print("\n📊 Rule-based parameters:")
        print(f"  • Go-out probability: {DEFAULT_GO_OUT_PROBABILITY:.0%} (fixed)")
        print(f"  • Mask probability: {DEFAULT_MASK_PROBABILITY:.0%} (fixed)")
        print(f"  • Expected attack rate: ~46% ± 21% (from parameter sweep)")

    if 'llm' in test_models:
        print("\n🤖 LLM parameters:")
        print(f"  • Model: {LLM_MODEL_NAME}")
        print(f"  • Sampling strategy: ALL 100 agents every 5 days (Day 0, 5, 10, 15, 20, 25)")
        print(f"  • Total sampling days: 6 days over 30-day simulation")
        print(f"  • Between sampling: Agents maintain previous decisions")

    print("="*60 + "\n")

    # Create all simulation tasks
    tasks = []
    task_id = 0

    for model in test_models:
        if model == 'rule_based':
            # Rule-based: Policy doesn't matter, run ONCE per run_number
            # This is the control - showing policy language doesn't affect mechanical decisions
            print(f"📊 Rule-based: Creating {runs_per_condition} baseline runs (policy-independent)")
            for run in range(runs_per_condition):
                task = {
                    'id': task_id,
                    'model': model,
                    'policy': 'informational',  # Policy doesn't affect rule-based, but need valid value
                    'run': run,
                    'days': days,
                    'output_dir': f"{results_dir}/rule_based_run{run}",
                    'go_out_prob': DEFAULT_GO_OUT_PROBABILITY,
                    'mask_prob': DEFAULT_MASK_PROBABILITY
                }
                tasks.append(task)
                task_id += 1

        elif model == 'llm':
            # LLM: Test each policy - showing policy language DOES matter
            print(f"🤖 LLM: Creating {len(policies)} × {runs_per_condition} = {len(policies) * runs_per_condition} runs across policies")
            for policy in policies:
                for run in range(runs_per_condition):
                    task = {
                        'id': task_id,
                        'model': model,
                        'policy': policy,
                        'run': run,
                        'days': days,
                        'output_dir': f"{results_dir}/llm_{policy}_run{run}"
                    }
                    tasks.append(task)
                    task_id += 1

    # Check for existing results if resuming
    existing_results = []
    completed_tasks = set()
    if resume_from:
        print(f"\n🔍 Checking for completed runs...")
        for task in tasks:
            if _is_task_completed(task):
                # Extract metrics from existing run
                metrics = extract_metrics(task['output_dir'])
                result = {
                    'task_id': task['id'],
                    'model': task['model'],
                    'policy': task.get('policy', 'informational'),
                    'run': task.get('run', 0),
                    'success': True,
                    'infection_rate': metrics.get('infection_rate', 0),
                    'total_infected_rate': metrics.get('total_infected_rate', 0),
                    'peak_infection_rate': metrics.get('peak_infection_rate', 0),
                    'peak_day': metrics.get('peak_day', 0),
                    'num_peaks': metrics.get('num_peaks', 0),
                    'all_peaks': metrics.get('all_peaks', []),
                    'go_out_rate': metrics.get('go_out_rate', 0),
                    'mask_rate': metrics.get('mask_rate', 0),
                    'behavioral_volatility': metrics.get('behavioral_volatility', 0),
                    'go_out_volatility': metrics.get('go_out_volatility', 0),
                    'mask_volatility': metrics.get('mask_volatility', 0),
                    'qol_score': metrics.get('qol_score', None),
                    'go_out_prob': task.get('go_out_prob', DEFAULT_GO_OUT_PROBABILITY),
                    'mask_prob': task.get('mask_prob', DEFAULT_MASK_PROBABILITY)
                }
                existing_results.append(result)
                completed_tasks.add(task['id'])

        if existing_results:
            print(f"✅ Found {len(existing_results)} completed runs")
            print(f"📊 Remaining: {len(tasks) - len(existing_results)} runs to complete\n")

    # Filter out completed tasks
    pending_tasks = [task for task in tasks if task['id'] not in completed_tasks]

    if not pending_tasks:
        print("✅ All simulations already completed! Loading existing results...\n")
        results = existing_results
    else:
        print(f"📊 Running {len(pending_tasks)} simulations ({len(existing_results)} already completed)...\n")

        # Run simulations in parallel
        results = existing_results.copy()
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            future_to_task = {
                executor.submit(run_single_simulation, task): task
                for task in pending_tasks
            }

            completed = len(existing_results)  # Start from number of already completed
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                result = future.result()
                results.append(result)
                completed += 1

                status = "✅" if result['success'] else "❌"
                if result['success']:
                    model_label = f"{task['model']:12}"
                    policy_label = f"{task['policy']:12}"

                    # Build comprehensive metrics display
                    metrics_parts = []
                    metrics_parts.append(f"Attack:{result['infection_rate']:5.1f}%")

                    # Peak metrics (infection rate and timing)
                    if result.get('peak_infection_rate', 0) > 0:
                        metrics_parts.append(f"Peak:{result['peak_infection_rate']:5.1f}% (d{result['peak_day']:.0f})")

                    # Behavioral metrics
                    if result.get('go_out_rate_mean', 0) > 0:
                        metrics_parts.append(f"GoOut:{result['go_out_rate_mean']:4.1f}%")

                    # Behavioral volatility
                    if result.get('behavioral_volatility', 0) > 0:
                        metrics_parts.append(f"Vol:{result['behavioral_volatility']:4.2f}")

                    # QoL
                    if result['qol_score'] is not None:
                        metrics_parts.append(f"QoL:{result['qol_score']:5.1f}")

                    metrics_str = " | ".join(metrics_parts)
                    print(f"{status} [{completed}/{len(tasks)}] {model_label} {policy_label} (run{task['run']}) → {metrics_str}")
                else:
                    error_msg = result.get('error', 'Unknown error')
                    print(f"{status} [{completed}/{len(tasks)}] {task['model']} {task['policy']} (run {task['run']}) → FAILED: {error_msg}")

    # Analyze results
    print("\n" + "="*60)
    print("📊 COMPARATIVE RESULTS")
    print("="*60)

    df = create_comparison_dataframe(results)
    df.to_csv(f"{results_dir}/comparison_results.csv", index=False)

    # Build aggregation dict based on available columns
    agg_dict = {
        'infection_rate': ['mean', 'std'],
        'peak_infection_rate': ['mean', 'std'],
        'peak_day': ['mean', 'std'],
        'behavioral_volatility': ['mean', 'std'],
    }

    # Add new columns if they exist
    if 'go_out_rate_mean' in df.columns:
        agg_dict['go_out_rate_mean'] = ['mean', 'std']
        agg_dict['go_out_rate_peak'] = ['mean', 'std']
        agg_dict['go_out_rate_final'] = ['mean', 'std']
    else:
        # Fallback to old column names
        if 'go_out_rate' in df.columns:
            agg_dict['go_out_rate'] = ['mean', 'std']

    if 'mask_rate_mean' in df.columns:
        agg_dict['mask_rate_mean'] = ['mean', 'std']
        agg_dict['mask_rate_peak'] = ['mean', 'std']
        agg_dict['mask_rate_final'] = ['mean', 'std']
    else:
        if 'mask_rate' in df.columns:
            agg_dict['mask_rate'] = ['mean', 'std']

    if 'isolation_rate_mean' in df.columns:
        agg_dict['isolation_rate_mean'] = ['mean', 'std']
        agg_dict['isolation_rate_peak'] = ['mean', 'std']

    if 'qol_score' in df.columns:
        agg_dict['qol_score'] = ['mean', 'std', 'count']

    # Show summary by model and policy
    summary = df.groupby(['model', 'policy']).agg(agg_dict).round(2)

    print("\n📈 Attack Rate (Total Infected %):")
    print(summary['infection_rate'])

    print("\n🔺 Peak Infection Rate (%):")
    print(summary['peak_infection_rate'])

    print("\n⏰ Peak Timing (Day):")
    print(summary['peak_day'])

    print("\n📊 Behavioral Volatility (Change Magnitude):")
    print(summary['behavioral_volatility'])

    # Show new detailed metrics if available
    if 'go_out_rate_mean' in df.columns:
        print("\n🚶 Go-Out Rates (%):")
        print("  Mean:")
        print(summary['go_out_rate_mean'])
        print("  Peak:")
        print(summary['go_out_rate_peak'])
        print("  Final:")
        print(summary['go_out_rate_final'])
    elif 'go_out_rate' in df.columns:
        print("\n🚶 Go-Out Rates (%):")
        print(summary['go_out_rate'])

    if 'mask_rate_mean' in df.columns:
        print("\n😷 Mask Wearing Rates (%):")
        print("  Mean:")
        print(summary['mask_rate_mean'])
        print("  Peak:")
        print(summary['mask_rate_peak'])
        print("  Final:")
        print(summary['mask_rate_final'])
    elif 'mask_rate' in df.columns:
        print("\n😷 Mask Wearing Rates (%):")
        print(summary['mask_rate'])

    if 'isolation_rate_mean' in df.columns:
        print("\n🏠 Self-Isolation Rates (%):")
        print("  Mean:")
        print(summary['isolation_rate_mean'])
        print("  Peak:")
        print(summary['isolation_rate_peak'])

    if 'qol_score' in df.columns:
        print("\n💚 Quality of Life Scores:")
        print(summary['qol_score'])

    # Statistical comparison if both models tested
    if len(test_models) == 2:
        print("\n" + "="*60)
        print("📊 MODEL COMPARISON (Rule-based vs LLM)")
        print("="*60)

        for policy in policies:
            rule_data = df[(df['model'] == 'rule_based') & (df['policy'] == policy)]
            llm_data = df[(df['model'] == 'llm') & (df['policy'] == policy)]

            if len(rule_data) > 0 and len(llm_data) > 0:
                print(f"\n📋 Policy: {policy}")

                # Attack rate
                print(f"  Attack Rate:")
                print(f"    Rule-based: {rule_data['infection_rate'].mean():.1f}% ± {rule_data['infection_rate'].std():.1f}%")
                print(f"    LLM:        {llm_data['infection_rate'].mean():.1f}% ± {llm_data['infection_rate'].std():.1f}%")

                # Peak metrics
                print(f"  Peak Infection:")
                print(f"    Rule-based: {rule_data['peak_infection_rate'].mean():.1f}% at day {rule_data['peak_day'].mean():.1f}")
                print(f"    LLM:        {llm_data['peak_infection_rate'].mean():.1f}% at day {llm_data['peak_day'].mean():.1f}")

                # Behavioral volatility
                print(f"  Behavioral Volatility:")
                print(f"    Rule-based: {rule_data['behavioral_volatility'].mean():.3f} ± {rule_data['behavioral_volatility'].std():.3f}")
                print(f"    LLM:        {llm_data['behavioral_volatility'].mean():.3f} ± {llm_data['behavioral_volatility'].std():.3f}")

                # QoL comparison (LLM only)
                llm_qol = llm_data['qol_score'].dropna()
                if len(llm_qol) > 0:
                    print(f"  Quality of Life:")
                    print(f"    LLM:        {llm_qol.mean():.2f} ± {llm_qol.std():.2f}")
                    print(f"    Rule-based: N/A (cannot self-assess)")
                    print(f"  → LLM reveals subjective well-being that rule-based cannot capture")

    # Save configuration
    config = {
        'experiment': 'model_comparison',
        'models': test_models,
        'policies': policies,
        'runs_per_condition': runs_per_condition,
        'days': days,
        'rule_based_params': {
            'go_out_prob': DEFAULT_GO_OUT_PROBABILITY,
            'mask_prob': DEFAULT_MASK_PROBABILITY
        },
        'epidemic_params': {
            'transmission_rate': BASE_TRANSMISSION_RATE,
            'household_transmission_rate': HOUSEHOLD_TRANSMISSION_RATE,
            'initial_infected': INITIAL_INFECTED,
            'initial_exposed': INITIAL_EXPOSED
        },
        'timestamp': timestamp
    }

    with open(f"{results_dir}/experiment_config.json", 'w') as f:
        json.dump(config, f, indent=2)

    print(f"\n✅ Results saved to: {results_dir}")
    return results_dir


# Legacy function name for backward compatibility
def llm_policy_experiment(days=14, runs_per_condition=3, output_dir="results", max_workers=4):
    """Legacy: Test LLM with different policies (now wraps compare_models_experiment)"""
    return compare_models_experiment(
        days=days,
        runs_per_condition=runs_per_condition,
        output_dir=output_dir,
        max_workers=max_workers,
        models="llm",
        policies=["authoritative", "advisory", "fear_based"]
    )


# ============================================================================
# EXPERIMENT 2: PARAMETER SWEEP (Rule-based only)
# ============================================================================

def parameter_sweep_experiment(days=7, runs_per_combo=2, output_dir="results", max_workers=4):
    """
    Test ALL possible rule-based parameter combinations to create complete baseline.
    
    This answers: "What are ALL possible outcomes with rule-based decisions?"
    
    Args:
        days: How many days to simulate
        runs_per_combo: How many times to test each parameter combination
        output_dir: Where to save results
        max_workers: How many parallel simulations
    
    Returns:
        Path to results directory with complete lookup table
    """
    
    # Setup
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_dir = f"{output_dir}/parameter_sweep_{timestamp}"
    os.makedirs(results_dir, exist_ok=True)
    
    # Test ALL parameter combinations (from constants)
    GO_OUT_PROBS = GO_OUT_PROB_RANGE
    MASK_PROBS = MASK_PROB_RANGE
    
    print("\n" + "="*60)
    print("🔍 PARAMETER SWEEP EXPERIMENT")
    print("="*60)
    print(f"Go-out probabilities: {GO_OUT_PROBS}")
    print(f"Mask probabilities: {MASK_PROBS}")
    print(f"Total combinations: {len(GO_OUT_PROBS) * len(MASK_PROBS)}")
    print(f"Runs per combination: {runs_per_combo}")
    print(f"Total simulations: {len(GO_OUT_PROBS) * len(MASK_PROBS) * runs_per_combo}")
    print(f"Output: {results_dir}")
    print("\n🔧 EPIDEMIC PARAMETERS:")
    print(f"  • Transmission rate (β_outside): 0.15 (15% per contact - contacts are rare)")
    print(f"  • Household transmission (β_home): 0.01 (1% per hour - continuous exposure)")
    print(f"  • Initial infected: 0 agents (start with exposed only)")
    print(f"  • Initial exposed: 5 agents (with variable incubation)")
    print(f"  • Incubation: 1.5-2.5 days (variable) | Infectious: 2-4 days (variable)")
    print(f"  • Immunity: 7 days (allows multiple waves)")
    print(f"  • Asymptomatic rate: 30% | Isolation compliance: 70%")
    print(f"  • Mask effectiveness: 50% source, 40% target reduction")
    print("="*60 + "\n")
    
    # Create ALL parameter combinations
    tasks = []
    task_id = 0
    for go_prob, mask_prob in itertools.product(GO_OUT_PROBS, MASK_PROBS):
        for run in range(runs_per_combo):
            task = {
                'id': task_id,
                'model': 'rule_based',
                'go_out_prob': go_prob,
                'mask_prob': mask_prob,
                'run': run,
                'days': days,
                'output_dir': f"{results_dir}/go{int(go_prob*100)}_mask{int(mask_prob*100)}_run{run}"
            }
            tasks.append(task)
            task_id += 1
    
    print(f"📊 Running {len(tasks)} simulations...\n")
    
    # Run simulations in parallel
    results = []
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        future_to_task = {
            executor.submit(run_single_simulation, task): task 
            for task in tasks
        }
        
        completed = 0
        infection_rates = []
        infection_min = float('inf')
        infection_max = 0
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            result = future.result()
            results.append(result)
            completed += 1

            status = "✅" if result['success'] else "❌"
            if result['success']:
                infection_rates.append(result['infection_rate'])
                infection_min = min(infection_min, result['infection_rate'])
                infection_max = max(infection_max, result['infection_rate'])

                # Calculate statistics
                avg_infection = sum(infection_rates) / len(infection_rates)
                if len(infection_rates) > 1:
                    variance = sum((x - avg_infection) ** 2 for x in infection_rates) / len(infection_rates)
                    std_dev = variance ** 0.5
                else:
                    variance = 0
                    std_dev = 0

                # Display comprehensive metrics
                info_parts = []

                # Total infected (attack rate)
                if 'infection_rate' in result:
                    info_parts.append(f"Attack:{result['infection_rate']:4.1f}%")

                # Show ALL peaks, not just the highest
                if 'all_peaks' in result and result['all_peaks']:
                    all_peaks = result.get('all_peaks', [])

                    if len(all_peaks) == 1:
                        # Single peak - show it simply
                        peak = all_peaks[0]
                        info_parts.append(f"Peak:{peak['rate']:4.1f}% (d{peak['day']:2.0f})")
                    else:
                        # Multiple peaks - show all of them
                        peak_strs = [f"{p['rate']:.0f}%(d{p['day']})" for p in all_peaks[:3]]  # Show max 3 peaks
                        if len(all_peaks) > 3:
                            peak_strs.append(f"+{len(all_peaks)-3}more")
                        info_parts.append(f"Peaks[{len(all_peaks)}]: {','.join(peak_strs)}")

                # Show wave count separately
                if 'num_peaks' in result:
                    if result['num_peaks'] > 1:
                        info_parts.append(f"Waves:{result['num_peaks']}")
                    # Don't show "Waves:1" as it's redundant

                # Behavioral volatility
                if result.get('behavioral_volatility', 0) > 0:
                    info_parts.append(f"Vol:{result['behavioral_volatility']:.3f}")

                info_str = " | ".join(info_parts) if info_parts else "No data"

                print(f"{status} [{completed}/{len(tasks)}] Go:{int(task['go_out_prob']*100):3}% Mask:{int(task['mask_prob']*100):3}% (r{task['run']}) → {info_str}")

                # Show summary every 50 simulations
                if completed % 50 == 0:
                    print(f"\n📈 Progress Summary [{completed}/{len(tasks)}]:")
                    print(f"   Infection range: {infection_min:.1f}% - {infection_max:.1f}%")
                    print(f"   Average: {avg_infection:.1f}% ± {std_dev:.1f}% (variance: {variance:.1f})")
                    print(f"   Estimated time remaining: {(len(tasks)-completed)*0.5:.0f} seconds\n")
            else:
                error_msg = result.get('error', 'Unknown error')
                print(f"{status} [{completed}/{len(tasks)}] Go:{int(task['go_out_prob']*100):3}% Mask:{int(task['mask_prob']*100):3}% (run {task['run']}) → FAILED: {error_msg}")
    
    # Create lookup table
    print("\n" + "="*60)
    print("📊 CREATING LOOKUP TABLE")
    print("="*60)
    
    df = create_parameter_dataframe(results)
    df.to_csv(f"{results_dir}/all_results.csv", index=False)
    
    # Group by parameters to create comprehensive lookup table
    agg_dict = {
        'infection_rate': ['mean', 'std', 'min', 'max'],
        'go_out_rate': ['mean', 'std'],
        'mask_rate': ['mean', 'std']
    }

    # Add peak metrics if available
    if 'peak_infection_rate' in df.columns:
        agg_dict['peak_infection_rate'] = ['mean', 'std', 'min', 'max']
        agg_dict['peak_day'] = ['mean', 'std', 'min', 'max']

    if 'num_peaks' in df.columns:
        agg_dict['num_peaks'] = ['mean', 'std', 'min', 'max']

    lookup = df.groupby(['go_out_prob', 'mask_prob']).agg(agg_dict).round(2)
    
    lookup.to_csv(f"{results_dir}/parameter_lookup_table.csv")
    
    # Show ranges and statistics
    print(f"\n📊 FINAL STATISTICS:")

    # Peak infection metrics if available
    if 'peak_infection_rate' in df.columns:
        print(f"🔺 Peak infection: {df['peak_infection_rate'].mean():.1f}% ± {df['peak_infection_rate'].std():.1f}%")
        print(f"   Range: {df['peak_infection_rate'].min():.1f}% - {df['peak_infection_rate'].max():.1f}%")
        print(f"   Peak day: {df['peak_day'].mean():.1f} ± {df['peak_day'].std():.1f}")

    # Multiple waves analysis
    if 'num_peaks' in df.columns:
        avg_peaks = df['num_peaks'].mean()
        multi_wave_pct = (df['num_peaks'] > 1).sum() / len(df) * 100
        print(f"🌊 Epidemic waves: {avg_peaks:.1f} average peaks")
        print(f"   Multi-wave scenarios: {multi_wave_pct:.1f}% of simulations")

    print(f"📈 Attack rate (total infected): {df['infection_rate'].mean():.1f}% ± {df['infection_rate'].std():.1f}%")
    print(f"   Range: {df['infection_rate'].min():.1f}% - {df['infection_rate'].max():.1f}%")
    print(f"   Variance: {df['infection_rate'].var():.2f}")

    print(f"🚶 Go-out rate: {df['go_out_rate'].mean():.1f}% ± {df['go_out_rate'].std():.1f}%")
    print(f"😷 Mask rate: {df['mask_rate'].mean():.1f}% ± {df['mask_rate'].std():.1f}%")
    
    # Save configuration
    config = {
        'experiment': 'parameter_sweep',
        'go_out_probs': GO_OUT_PROBS,
        'mask_probs': MASK_PROBS,
        'runs_per_combination': runs_per_combo,
        'days': days,
        'timestamp': timestamp
    }
    
    with open(f"{results_dir}/experiment_config.json", 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✅ Lookup table saved to: {results_dir}/parameter_lookup_table.csv")

    # Show example of variability across runs
    print("\n📊 PARAMETER COMBINATION ANALYSIS (Sample):")
    print("Showing mean ± std across runs for selected combinations:")

    sample_params = [(0.1, 0.1), (0.5, 0.5), (0.9, 0.9)]
    for go_prob, mask_prob in sample_params:
        if (go_prob, mask_prob) in lookup.index:
            stats = lookup.loc[(go_prob, mask_prob)]
            print(f"\nGo-out: {go_prob:.0%}, Mask: {mask_prob:.0%}:")
            print(f"  Attack rate: {stats[('infection_rate', 'mean')]:.1f}% ± {stats[('infection_rate', 'std')]:.1f}%")
            if ('peak_infection_rate', 'mean') in stats:
                print(f"  Peak rate: {stats[('peak_infection_rate', 'mean')]:.1f}% ± {stats[('peak_infection_rate', 'std')]:.1f}%")
                print(f"  Peak day: {stats[('peak_day', 'mean')]:.1f} ± {stats[('peak_day', 'std')]:.1f}")
            if ('num_peaks', 'mean') in stats:
                print(f"  Avg waves: {stats[('num_peaks', 'mean')]:.1f} ± {stats[('num_peaks', 'std')]:.1f}")

    return results_dir


# ============================================================================
# EXPERIMENT 3: SINGLE RUN (For testing)
# ============================================================================

def single_run_experiment(model="llm", policy="advisory", days=7, output_dir="results"):
    """
    Run a single simulation for testing.
    
    Args:
        model: "rule_based" or "llm"
        policy: "authoritative", "advisory", or "fear_based"
        days: How many days to simulate
        output_dir: Where to save results
    
    Returns:
        Simulation results
    """
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_dir = f"{output_dir}/single_run_{model}_{policy}_{timestamp}"
    
    print("\n" + "="*60)
    print("🧪 SINGLE SIMULATION")
    print("="*60)
    print(f"Model: {model}")
    print(f"Policy: {policy}")
    print(f"Days: {days}")
    print(f"Output: {results_dir}")
    print("="*60 + "\n")
    
    task = {
        'id': 0,
        'model': model,
        'policy': policy,
        'run': 0,
        'days': days,
        'output_dir': results_dir
    }
    
    result = run_single_simulation(task)
    
    if result['success']:
        print("\n✅ Simulation completed successfully!")
        print("\n📊 EPIDEMIC METRICS:")
        print(f"  Attack Rate (Total Infected): {result['infection_rate']:.1f}%")
        print(f"  Peak Infection Rate: {result['peak_infection_rate']:.1f}% at day {result['peak_day']:.0f}")

        print("\n👥 BEHAVIORAL METRICS:")
        print(f"  Go-out rate (mean/peak/final): {result.get('go_out_rate_mean', 0):.1f}% / {result.get('go_out_rate_peak', 0):.1f}% / {result.get('go_out_rate_final', 0):.1f}%")
        print(f"  Mask rate (mean/peak/final): {result.get('mask_rate_mean', 0):.1f}% / {result.get('mask_rate_peak', 0):.1f}% / {result.get('mask_rate_final', 0):.1f}%")
        print(f"  Isolation rate (mean/peak): {result.get('isolation_rate_mean', 0):.1f}% / {result.get('isolation_rate_peak', 0):.1f}%")
        print(f"  Behavioral Volatility: {result['behavioral_volatility']:.3f}")

        if result['qol_score'] is not None:
            print("\n💚 QUALITY OF LIFE:")
            print(f"  QoL Score: {result['qol_score']:.2f}")
    else:
        print(f"\n❌ Simulation failed: {result.get('error', 'Unknown error')}")
    
    return result


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _is_task_completed(task: Dict) -> bool:
    """
    Check if a task has already been completed by looking for output files.

    Args:
        task: Task configuration dict

    Returns:
        True if task is completed (has valid output files)
    """
    output_dir = task['output_dir']

    # Check if output directory exists
    if not os.path.exists(output_dir):
        return False

    # Check for required output files
    required_files = ['epidemic_summary.csv']

    # LLM models should have QoL files (directly in output_dir, not in qol/ subdirectory)
    if task['model'] == 'llm':
        # Check for at least one QoL file
        qol_files = list(Path(output_dir).glob('quality_of_life*.csv'))
        if not qol_files:
            return False

    # Check all required files exist and are non-empty
    for filename in required_files:
        filepath = os.path.join(output_dir, filename)
        if not os.path.exists(filepath):
            return False
        # Check file is not empty
        if os.path.getsize(filepath) == 0:
            return False

    return True


def _build_simulation_command(task: Dict) -> List[str]:
    """
    Build command-line arguments for simulation (DRY helper).

    Args:
        task: Task configuration dict

    Returns:
        List of command-line arguments
    """
    # Common epidemic parameters (no duplication!)
    epidemic_params = [
        "--transmission-rate", str(BASE_TRANSMISSION_RATE),
        "--household-transmission-rate", str(HOUSEHOLD_TRANSMISSION_RATE),
        "--initial-infected", str(INITIAL_INFECTED),
        "--initial-exposed", str(INITIAL_EXPOSED),
    ]

    # Generate unique seed based on task_id (ensures every simulation has different seed)
    # For parameter sweep: different (go_prob, mask_prob, run) → different seed
    # For model comparison: different (model, policy, run) → different seed
    seed = SEED_BASE + task.get('id', task.get('run', 0))

    # Base command
    cmd = [
        sys.executable, "main.py",
        "--ablation-mode", "llm_with_reflection" if task['model'] == 'llm' else "rule_based",
        "--policy-style", task.get('policy', 'informational'),
        "--hours", str(task['days'] * 24),
        "--output-dir", task['output_dir'],
        "--seed", str(seed),
        "--no-clear",
    ]

    # Add epidemic parameters
    cmd.extend(epidemic_params)

    # Add sampling interval for LLM models
    if task['model'] == 'llm':
        sampling_interval = task.get('sampling_interval', 5)  # Default 5 days
        cmd.extend(["--sampling-interval", str(sampling_interval)])

    # Add rule-based probabilities if specified
    if task['model'] == 'rule_based':
        if 'go_out_prob' in task:
            cmd.extend(["--go-out-prob", str(task['go_out_prob'])])
        if 'mask_prob' in task:
            cmd.extend(["--mask-prob", str(task['mask_prob'])])

    return cmd


def run_single_simulation(task: Dict) -> Dict:
    """
    Run a single simulation based on task parameters.

    Args:
        task: Dictionary with simulation parameters

    Returns:
        Dictionary with results
    """
    # Validate model type
    if task['model'] not in ['llm', 'rule_based']:
        return {'task_id': task['id'], 'success': False, 'error': f"Unknown model: {task['model']}"}

    # Build command (no duplication!)
    cmd = _build_simulation_command(task)

    # Run simulation
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=SIMULATION_TIMEOUT_SECONDS
        )

        success = result.returncode == 0

        # If failed, return error info
        if not success:
            error_msg = result.stderr[-500:] if result.stderr else "Unknown error (no stderr)"
            return {
                'task_id': task['id'],
                'success': False,
                'error': f"Exit code {result.returncode}: {error_msg}"
            }

        # Extract metrics from output files
        metrics = extract_metrics(task['output_dir'])

        return {
            'task_id': task['id'],
            'model': task['model'],
            'policy': task.get('policy', 'informational'),
            'run': task.get('run', 0),
            'success': success,
            'infection_rate': metrics.get('infection_rate', 0),
            'total_infected_rate': metrics.get('total_infected_rate', 0),
            'peak_infection_rate': metrics.get('peak_infection_rate', 0),
            'peak_day': metrics.get('peak_day', 0),
            'num_peaks': metrics.get('num_peaks', 0),
            'all_peaks': metrics.get('all_peaks', []),
            'go_out_rate': metrics.get('go_out_rate', 0),
            'mask_rate': metrics.get('mask_rate', 0),
            'behavioral_volatility': metrics.get('behavioral_volatility', 0),
            'go_out_volatility': metrics.get('go_out_volatility', 0),
            'mask_volatility': metrics.get('mask_volatility', 0),
            'qol_score': metrics.get('qol_score', None),
            'go_out_prob': task.get('go_out_prob', DEFAULT_GO_OUT_PROBABILITY),
            'mask_prob': task.get('mask_prob', DEFAULT_MASK_PROBABILITY)
        }

    except subprocess.TimeoutExpired:
        return {'task_id': task['id'], 'success': False, 'error': 'Timeout'}
    except Exception as e:
        return {'task_id': task['id'], 'success': False, 'error': str(e)}


def extract_metrics(output_dir):
    """
    Extract key metrics from simulation output files.

    Args:
        output_dir: Directory containing simulation results

    Returns:
        Dictionary with extracted metrics
    """
    metrics = {}

    # Try to read epidemic dynamics for peak metrics
    dynamics_file = f"{output_dir}/epidemic_seird_dynamics.csv"
    if not os.path.exists(dynamics_file):
        # Try alternative name
        dynamics_file = f"{output_dir}/epidemic_dynamics.csv"

    if os.path.exists(dynamics_file):
        try:
            df = pd.read_csv(dynamics_file)
            if len(df) > 0:
                # Find ALL peaks (not just the highest)
                if 'infected' in df.columns:
                    infected_col = 'infected'
                elif 'I' in df.columns:
                    infected_col = 'I'
                else:
                    infected_col = None

                if infected_col:
                    # Group by day and get max infected per day
                    df['day'] = df['hour'] // 24
                    daily_max = df.groupby('day')[infected_col].max()

                    # Find peaks (local maxima) with better detection
                    peaks = []
                    min_peak_height = 5  # Minimum 5 infected to count as a peak
                    min_peak_distance = 3  # Peaks must be at least 3 days apart

                    for i in range(1, len(daily_max) - 1):
                        # Check if it's a local maximum
                        if daily_max.iloc[i] > daily_max.iloc[i-1] and daily_max.iloc[i] > daily_max.iloc[i+1]:
                            # Check if it's high enough to be meaningful
                            if daily_max.iloc[i] >= min_peak_height:
                                # Check if it's far enough from previous peak
                                current_day = daily_max.index[i]
                                if not peaks or (current_day - peaks[-1]['day']) >= min_peak_distance:
                                    peaks.append({
                                        'day': current_day,
                                        'value': daily_max.iloc[i],
                                        'rate': (daily_max.iloc[i] / 100.0) * 100
                                    })

                    # Sort peaks by value (highest first) for display
                    peaks_sorted = sorted(peaks, key=lambda x: x['value'], reverse=True)

                    # Store peak information
                    if peaks:
                        metrics['num_peaks'] = len(peaks)
                        # Primary peak (highest)
                        primary_peak = peaks_sorted[0]  # Already sorted by value
                        metrics['peak_infection_rate'] = primary_peak['rate']
                        metrics['peak_day'] = primary_peak['day']
                        # All peaks for display (keep chronological order)
                        metrics['all_peaks'] = sorted(peaks, key=lambda x: x['day'])  # Sort by day for display
                    else:
                        # No clear local maxima peaks, use global maximum
                        metrics['num_peaks'] = 1  # At least one peak (the maximum)
                        metrics['peak_infected'] = df[infected_col].max()
                        metrics['peak_infection_rate'] = (df[infected_col].max() / 100.0) * 100
                        metrics['peak_day'] = df[infected_col].idxmax() // 24
                        metrics['all_peaks'] = [{
                            'day': metrics['peak_day'],
                            'value': metrics['peak_infected'],
                            'rate': metrics['peak_infection_rate']
                        }]

                # Calculate total ever infected (cumulative)
                if 'recovered' in df.columns and 'dead' in df.columns:
                    metrics['total_infected'] = df[['recovered', 'dead']].sum(axis=1).max()
                    metrics['total_infected_rate'] = (metrics['total_infected'] / 100.0) * 100

                # Calculate daily incidence (new infections)
                if 'exposed' in df.columns:
                    daily_new = df['exposed'].diff().fillna(0)
                    daily_new[daily_new < 0] = 0
                    metrics['max_daily_incidence'] = daily_new.max()
                    metrics['mean_daily_incidence'] = daily_new.mean()

                # Epidemic duration
                if infected_col:
                    metrics['epidemic_duration_days'] = (df[infected_col] > 0).sum() / 24
        except:
            pass

    # Try to read epidemic summary
    summary_file = f"{output_dir}/epidemic_summary.csv"
    if os.path.exists(summary_file):
        try:
            df = pd.read_csv(summary_file)
            if len(df) > 0:
                # Use total_infections for true attack rate (people who lost immunity still count)
                if 'total_infections' in df.columns:
                    total_infections = df.iloc[0]['total_infections']
                    total_agents = df.iloc[0]['total_agents'] if 'total_agents' in df.columns else 100
                    metrics['infection_rate'] = (total_infections / total_agents) * 100
                else:
                    # Fallback to attack_rate field (may be wrong with short immunity)
                    metrics['infection_rate'] = float(df.iloc[0]['attack_rate'])
        except (pd.errors.EmptyDataError, KeyError, IndexError, ValueError):
            pass

    # Try to read behavior metrics
    behavior_file = f"{output_dir}/daily_behavior_metrics.csv"
    if os.path.exists(behavior_file):
        try:
            df = pd.read_csv(behavior_file)
            if len(df) > 0:
                # Go-out rate statistics (peak, mean, final)
                metrics['go_out_rate_mean'] = df['go_out_rate'].mean()
                metrics['go_out_rate_peak'] = df['go_out_rate'].max()
                metrics['go_out_rate_min'] = df['go_out_rate'].min()
                metrics['go_out_rate_final'] = df['go_out_rate'].iloc[-1]
                metrics['go_out_rate'] = df['go_out_rate'].mean()  # Keep for backwards compatibility

                # Mask wearing statistics (peak, mean, final)
                metrics['mask_rate_mean'] = df['mask_wearing_rate'].mean()
                metrics['mask_rate_peak'] = df['mask_wearing_rate'].max()
                metrics['mask_rate_min'] = df['mask_wearing_rate'].min()
                metrics['mask_rate_final'] = df['mask_wearing_rate'].iloc[-1]
                metrics['mask_rate'] = df['mask_wearing_rate'].mean()  # Keep for backwards compatibility

                # Self-isolation statistics (peak, mean, final)
                metrics['isolation_rate_mean'] = df['self_isolation_rate'].mean()
                metrics['isolation_rate_peak'] = df['self_isolation_rate'].max()
                metrics['isolation_rate_min'] = df['self_isolation_rate'].min()
                metrics['isolation_rate_final'] = df['self_isolation_rate'].iloc[-1]

                # Behavioral Volatility: std of day-to-day changes (measures behavior change magnitude)
                # Higher volatility = more erratic behavior changes
                if len(df) > 1:
                    go_out_changes = df['go_out_rate'].diff().dropna()
                    mask_changes = df['mask_wearing_rate'].diff().dropna()
                    metrics['go_out_volatility'] = go_out_changes.std() if len(go_out_changes) > 0 else 0
                    metrics['mask_volatility'] = mask_changes.std() if len(mask_changes) > 0 else 0
                    # Combined volatility (average of both)
                    metrics['behavioral_volatility'] = (metrics['go_out_volatility'] + metrics['mask_volatility']) / 2
                else:
                    metrics['go_out_volatility'] = 0
                    metrics['mask_volatility'] = 0
                    metrics['behavioral_volatility'] = 0
        except (pd.errors.EmptyDataError, KeyError, IndexError, ValueError):
            pass

    # Try to read QoL summary
    qol_file = f"{output_dir}/quality_of_life_summary.csv"
    if os.path.exists(qol_file):
        try:
            df = pd.read_csv(qol_file)
            if len(df) > 0 and df.iloc[0]['agent_type'] == 'llm':
                metrics['qol_score'] = float(df.iloc[0]['recent_total_avg'])
        except (pd.errors.EmptyDataError, KeyError, IndexError, ValueError):
            pass

    return metrics


def create_comparison_dataframe(results):
    """Convert results list to pandas DataFrame for analysis."""
    successful = [r for r in results if r['success']]
    return pd.DataFrame(successful)


def create_parameter_dataframe(results):
    """Convert parameter sweep results to DataFrame."""
    successful = [r for r in results if r['success']]
    return pd.DataFrame(successful)


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point with command-line interface."""
    
    parser = argparse.ArgumentParser(
        description="Run ABM experiments",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compare both models (recommended):
  python run_experiment.py compare_models --days 30 --runs 5 --models both

  # Test LLM only with all policies:
  python run_experiment.py compare_models --models llm --policy all --runs 3

  # Parameter sweep (rule-based baseline):
  python run_experiment.py parameter_sweep --days 7

  # Single run for testing:
  python run_experiment.py single_run --model llm --policy advisory
        """
    )
    
    subparsers = parser.add_subparsers(dest='experiment', help='Experiment type')
    
    # Model comparison experiment
    compare_parser = subparsers.add_parser('compare_models',
                                          help='Compare rule-based vs LLM models')
    compare_parser.add_argument('--days', type=int, default=14,
                               help='Simulation days (default: 14)')
    compare_parser.add_argument('--runs', type=int, default=3,
                               help='Runs per condition (default: 3)')
    compare_parser.add_argument('--models', type=str, default='both',
                               choices=['both', 'llm', 'rule_based'],
                               help='Which models to test (default: both)')
    compare_parser.add_argument('--policy', type=str, default=None,
                               help='Single policy to test (default: advisory). Use "all" for all policies.')
    compare_parser.add_argument('--output', type=str, default='results',
                               help='Output directory (default: results)')
    compare_parser.add_argument('--workers', type=int, default=4,
                               help='Parallel workers (default: 4)')
    compare_parser.add_argument('--resume', type=str, default=None,
                               help='Resume from existing experiment directory (e.g., results/model_comparison_20251106_153705)')
    
    # Parameter sweep experiment
    sweep_parser = subparsers.add_parser('parameter_sweep',
                                        help='Test rule-based parameter space')
    sweep_parser.add_argument('--days', type=int, default=7,
                            help='Simulation days (default: 7)')
    sweep_parser.add_argument('--runs', type=int, default=2,
                            help='Runs per combination (default: 2)')
    sweep_parser.add_argument('--output', type=str, default='results',
                            help='Output directory (default: results)')
    sweep_parser.add_argument('--workers', type=int, default=4,
                            help='Parallel workers (default: 4)')
    
    # Single run experiment
    single_parser = subparsers.add_parser('single_run',
                                         help='Run single simulation')
    single_parser.add_argument('--model', type=str, default='llm',
                              choices=['rule_based', 'llm'],
                              help='Model type (default: llm)')
    single_parser.add_argument('--policy', type=str, default='advisory',
                              choices=['authoritative', 'advisory', 'fear_based'],
                              help='Policy type (default: advisory)')
    single_parser.add_argument('--days', type=int, default=7,
                              help='Simulation days (default: 7)')
    single_parser.add_argument('--output', type=str, default='results',
                              help='Output directory (default: results)')
    
    args = parser.parse_args()
    
    if not args.experiment:
        parser.print_help()
        return
    
    # Run selected experiment
    if args.experiment == 'compare_models':
        # Handle policy argument
        if args.policy == 'all':
            policies = ['authoritative', 'advisory', 'fear_based']
        elif args.policy:
            policies = [args.policy]
        else:
            policies = None  # Use default

        compare_models_experiment(
            days=args.days,
            runs_per_condition=args.runs,
            output_dir=args.output,
            max_workers=args.workers,
            models=args.models,
            policies=policies,
            resume_from=args.resume
        )
    elif args.experiment == 'parameter_sweep':
        parameter_sweep_experiment(
            days=args.days,
            runs_per_combo=args.runs,
            output_dir=args.output,
            max_workers=args.workers
        )
    elif args.experiment == 'single_run':
        single_run_experiment(
            model=args.model,
            policy=args.policy,
            days=args.days,
            output_dir=args.output
        )


if __name__ == "__main__":
    main()