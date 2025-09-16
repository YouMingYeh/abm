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


# ============================================================================
# EXPERIMENT 1: LLM POLICY EXPERIMENT (Test different policies)
# ============================================================================

def llm_policy_experiment(days=14, runs_per_condition=3, output_dir="results", max_workers=4):
    """
    Test LLM-based model with different policy types.

    This answers: "How do different policies affect LLM decisions and QoL?"

    Args:
        days: How many days to simulate
        runs_per_condition: How many times to repeat each condition
        output_dir: Where to save results
        max_workers: How many parallel simulations

    Returns:
        Path to results directory
    """

    # Setup
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_dir = f"{output_dir}/llm_policy_experiment_{timestamp}"
    os.makedirs(results_dir, exist_ok=True)

    # What we're testing - ONLY LLM with different policies
    POLICIES = ["authoritative", "advisory", "fear_based"]
    
    print("\n" + "="*60)
    print("🤖 LLM POLICY EXPERIMENT")
    print("="*60)
    print(f"Model: LLM with reflection")
    print(f"Policies: {', '.join(POLICIES)}")
    print(f"Runs per condition: {runs_per_condition}")
    print(f"Simulation days: {days}")
    print(f"Output: {results_dir}")
    print("="*60 + "\n")

    # Create all simulation tasks - ONLY LLM
    tasks = []
    task_id = 0
    for policy in POLICIES:
        for run in range(runs_per_condition):
            task = {
                'id': task_id,
                'model': 'llm',
                'policy': policy,
                'run': run,
                'days': days,
                'output_dir': f"{results_dir}/llm_{policy}_run{run}"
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
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            result = future.result()
            results.append(result)
            completed += 1
            
            status = "✅" if result['success'] else "❌"
            # Show detailed statistics for each completed run
            if result['success']:
                print(f"{status} [{completed}/{len(tasks)}] Go:{task['go_out_prob']*100:.0f}% Mask:{task['mask_prob']*100:.0f}% (run {task['run']}) → Infection:{result['infection_rate']:.1f}% GoOut:{result['go_out_rate']:.1f}% Mask:{result['mask_rate']:.1f}%")
            else:
                print(f"{status} [{completed}/{len(tasks)}] Go:{task['go_out_prob']*100:.0f}% Mask:{task['mask_prob']*100:.0f}% (run {task['run']}) → FAILED")
    
    # Analyze results
    print("\n" + "="*60)
    print("📊 RESULTS SUMMARY")
    print("="*60)
    
    df = create_comparison_dataframe(results)
    df.to_csv(f"{results_dir}/comparison_results.csv", index=False)
    
    # Show summary by model and policy
    summary = df.groupby(['model', 'policy']).agg({
        'infection_rate': ['mean', 'std'],
        'go_out_rate': ['mean', 'std'],
        'mask_rate': ['mean', 'std'],
        'qol_score': ['mean', 'std']
    }).round(2)
    
    print("\nInfection Rates (%):")
    print(summary['infection_rate'])
    
    print("\nQuality of Life Scores:")
    print(summary['qol_score'])
    
    # Save configuration
    config = {
        'experiment': 'llm_policy_experiment',
        'model': 'llm_with_reflection',
        'policies': POLICIES,
        'runs_per_condition': runs_per_condition,
        'days': days,
        'timestamp': timestamp
    }
    
    with open(f"{results_dir}/experiment_config.json", 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✅ Results saved to: {results_dir}")
    return results_dir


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
    
    # Test ALL parameter combinations (10x10 = 100 combinations)
    # From 10% to 100% in 10% increments (skip 0% as unrealistic)
    GO_OUT_PROBS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    MASK_PROBS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    
    print("\n" + "="*60)
    print("🔍 PARAMETER SWEEP EXPERIMENT")
    print("="*60)
    print(f"Go-out probabilities: {GO_OUT_PROBS}")
    print(f"Mask probabilities: {MASK_PROBS}")
    print(f"Total combinations: {len(GO_OUT_PROBS) * len(MASK_PROBS)}")
    print(f"Runs per combination: {runs_per_combo}")
    print(f"Total simulations: {len(GO_OUT_PROBS) * len(MASK_PROBS) * runs_per_combo}")
    print(f"Output: {results_dir}")
    print("\n🔧 EPIDEMIC PARAMETERS (NEW):")
    print(f"  • Transmission rate (β_outside): 0.25")
    print(f"  • Household transmission (β_home): 0.025 (10% of outside)")
    print(f"  • Incubation period: 96 hours (4 days)")
    print(f"  • Infectious period: 144 hours (6 days)")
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

                print(f"{status} [{completed}/{len(tasks)}] Go:{int(task['go_out_prob']*100):3}% Mask:{int(task['mask_prob']*100):3}% (run {task['run']}) → Infection:{result['infection_rate']:5.1f}% | Avg:{avg_infection:5.1f}% | Std:{std_dev:5.1f}%")

                # Show summary every 50 simulations
                if completed % 50 == 0:
                    print(f"\n📈 Progress Summary [{completed}/{len(tasks)}]:")
                    print(f"   Infection range: {infection_min:.1f}% - {infection_max:.1f}%")
                    print(f"   Average: {avg_infection:.1f}% ± {std_dev:.1f}% (variance: {variance:.1f})")
                    print(f"   Estimated time remaining: {(len(tasks)-completed)*0.5:.0f} seconds\n")
            else:
                print(f"{status} [{completed}/{len(tasks)}] Go:{int(task['go_out_prob']*100):3}% Mask:{int(task['mask_prob']*100):3}% (run {task['run']}) → FAILED")
    
    # Create lookup table
    print("\n" + "="*60)
    print("📊 CREATING LOOKUP TABLE")
    print("="*60)
    
    df = create_parameter_dataframe(results)
    df.to_csv(f"{results_dir}/all_results.csv", index=False)
    
    # Group by parameters to create lookup table
    lookup = df.groupby(['go_out_prob', 'mask_prob']).agg({
        'infection_rate': ['mean', 'std', 'min', 'max'],
        'go_out_rate': ['mean', 'std'],
        'mask_rate': ['mean', 'std']
    }).round(2)
    
    lookup.to_csv(f"{results_dir}/parameter_lookup_table.csv")
    
    # Show ranges and statistics
    print(f"\n📊 FINAL STATISTICS:")
    print(f"Infection rate: {df['infection_rate'].mean():.1f}% ± {df['infection_rate'].std():.1f}% (range: {df['infection_rate'].min():.1f}% - {df['infection_rate'].max():.1f}%)")
    print(f"   Variance: {df['infection_rate'].var():.2f}")
    print(f"Go-out rate: {df['go_out_rate'].mean():.1f}% ± {df['go_out_rate'].std():.1f}% (range: {df['go_out_rate'].min():.1f}% - {df['go_out_rate'].max():.1f}%)")
    print(f"Mask rate: {df['mask_rate'].mean():.1f}% ± {df['mask_rate'].std():.1f}% (range: {df['mask_rate'].min():.1f}% - {df['mask_rate'].max():.1f}%)")
    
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
        print(f"Infection rate: {result['infection_rate']:.1f}%")
        print(f"Go-out rate: {result['go_out_rate']:.1f}%")
        print(f"Mask rate: {result['mask_rate']:.1f}%")
        if result['qol_score'] is not None:
            print(f"Quality of Life: {result['qol_score']:.2f}")
    else:
        print(f"\n❌ Simulation failed: {result.get('error', 'Unknown error')}")
    
    return result


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def run_single_simulation(task):
    """
    Run a single simulation based on task parameters.
    
    Args:
        task: Dictionary with simulation parameters
    
    Returns:
        Dictionary with results
    """
    
    # Build command based on model type
    if task['model'] == 'llm':
        cmd = [
            sys.executable, "main.py",
            "--ablation-mode", "llm_with_reflection",
            "--policy-style", task.get('policy', 'informational'),
            "--hours", str(task['days'] * 24),
            "--output-dir", task['output_dir'],
            "--seed", str(1000 + task.get('run', 0)),
            "--no-clear",
            # ALWAYS pass the new transmission parameters
            "--transmission-rate", "0.05",
            "--household-transmission-rate", "0.005"
        ]
    elif task['model'] == 'rule_based':
        cmd = [
            sys.executable, "main.py",
            "--ablation-mode", "rule_based",
            "--policy-style", task.get('policy', 'informational'),
            "--hours", str(task['days'] * 24),
            "--output-dir", task['output_dir'],
            "--seed", str(1000 + task.get('run', 0)),
            "--no-clear",
            # ALWAYS pass the new transmission parameters
            "--transmission-rate", "0.05",
            "--household-transmission-rate", "0.005"
        ]
        # Add probability parameters if specified (for parameter sweep)
        if 'go_out_prob' in task:
            cmd.extend(["--go-out-prob", str(task['go_out_prob'])])
        if 'mask_prob' in task:
            cmd.extend(["--mask-prob", str(task['mask_prob'])])
    else:
        return {'success': False, 'error': f"Unknown model: {task['model']}"}
    
    # Run simulation
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes max
        )
        
        success = result.returncode == 0
        
        # Extract metrics from output files
        metrics = extract_metrics(task['output_dir'])
        
        return {
            'task_id': task['id'],
            'model': task['model'],
            'policy': task.get('policy', 'informational'),
            'run': task.get('run', 0),
            'success': success,
            'infection_rate': metrics.get('infection_rate', 0),
            'go_out_rate': metrics.get('go_out_rate', 0),
            'mask_rate': metrics.get('mask_rate', 0),
            'qol_score': metrics.get('qol_score', None),
            'go_out_prob': task.get('go_out_prob', 0.6),
            'mask_prob': task.get('mask_prob', 0.3)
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
    
    # Try to read epidemic summary
    summary_file = f"{output_dir}/epidemic_summary.csv"
    if os.path.exists(summary_file):
        try:
            df = pd.read_csv(summary_file)
            if len(df) > 0:
                metrics['infection_rate'] = float(df.iloc[0]['attack_rate'])
                # Verify we're using new parameters
                if 'transmission_rate' in df.columns:
                    trans_rate = float(df.iloc[0]['transmission_rate'])
                    if trans_rate != 0.25:
                        print(f"  ⚠️ WARNING: Using transmission_rate={trans_rate} instead of 0.25")
                if 'household_transmission_rate' in df.columns:
                    house_rate = float(df.iloc[0]['household_transmission_rate'])
                    if house_rate != 0.025:
                        print(f"  ⚠️ WARNING: Using household_rate={house_rate} instead of 0.025")
        except:
            pass
    
    # Try to read behavior metrics
    behavior_file = f"{output_dir}/daily_behavior_metrics.csv"
    if os.path.exists(behavior_file):
        try:
            df = pd.read_csv(behavior_file)
            if len(df) > 0:
                metrics['go_out_rate'] = df['go_out_rate'].mean()
                metrics['mask_rate'] = df['mask_wearing_rate'].mean()
        except:
            pass
    
    # Try to read QoL summary
    qol_file = f"{output_dir}/quality_of_life_summary.csv"
    if os.path.exists(qol_file):
        try:
            df = pd.read_csv(qol_file)
            if len(df) > 0 and df.iloc[0]['agent_type'] == 'llm':
                metrics['qol_score'] = float(df.iloc[0]['recent_total_avg'])
        except:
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
  # Compare models:
  python run_experiment.py compare_models --days 14 --runs 3
  
  # Parameter sweep:
  python run_experiment.py parameter_sweep --days 7
  
  # Single run:
  python run_experiment.py single_run --model llm --policy advisory
        """
    )
    
    subparsers = parser.add_subparsers(dest='experiment', help='Experiment type')
    
    # LLM policy experiment
    compare_parser = subparsers.add_parser('compare_models',
                                          help='Test LLM with different policies')
    compare_parser.add_argument('--days', type=int, default=14,
                               help='Simulation days (default: 14)')
    compare_parser.add_argument('--runs', type=int, default=3,
                               help='Runs per condition (default: 3)')
    compare_parser.add_argument('--output', type=str, default='results',
                               help='Output directory (default: results)')
    compare_parser.add_argument('--workers', type=int, default=4,
                               help='Parallel workers (default: 4)')
    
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
        llm_policy_experiment(
            days=args.days,
            runs_per_condition=args.runs,
            output_dir=args.output,
            max_workers=args.workers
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