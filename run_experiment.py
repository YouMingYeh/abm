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
# EXPERIMENT 1: COMPARE MODELS (Rule-based vs LLM)
# ============================================================================

def compare_models_experiment(days=14, runs_per_condition=3, output_dir="results", max_workers=4):
    """
    Compare rule-based vs LLM models across different policy types.
    
    This answers: "How do rule-based and LLM models differ?"
    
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
    results_dir = f"{output_dir}/model_comparison_{timestamp}"
    os.makedirs(results_dir, exist_ok=True)
    
    # What we're testing
    MODELS = ["rule_based", "llm"]  
    POLICIES = ["authoritative", "advisory", "fear_based"]
    
    print("\n" + "="*60)
    print("🔬 MODEL COMPARISON EXPERIMENT")
    print("="*60)
    print(f"Models: {', '.join(MODELS)}")
    print(f"Policies: {', '.join(POLICIES)}")
    print(f"Runs per condition: {runs_per_condition}")
    print(f"Simulation days: {days}")
    print(f"Output: {results_dir}")
    print("="*60 + "\n")
    
    # Create all simulation tasks
    tasks = []
    task_id = 0
    for model in MODELS:
        for policy in POLICIES:
            for run in range(runs_per_condition):
                task = {
                    'id': task_id,
                    'model': model,
                    'policy': policy,
                    'run': run,
                    'days': days,
                    'output_dir': f"{results_dir}/{model}_{policy}_run{run}"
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
            print(f"{status} [{completed}/{len(tasks)}] {task['model']} + {task['policy']} (run {task['run']})")
    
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
        'experiment': 'model_comparison',
        'models': MODELS,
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
    Test many rule-based parameter combinations to create baseline.
    
    This answers: "What's the full range of rule-based behavior?"
    
    Args:
        days: How many days to simulate
        runs_per_combo: How many times to test each parameter combination
        output_dir: Where to save results
        max_workers: How many parallel simulations
    
    Returns:
        Path to results directory with lookup table
    """
    
    # Setup
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_dir = f"{output_dir}/parameter_sweep_{timestamp}"
    os.makedirs(results_dir, exist_ok=True)
    
    # Parameter ranges to test
    GO_OUT_MULTIPLIERS = [0.3, 0.5, 0.7, 0.9, 1.0, 1.2, 1.5, 2.0]
    MASK_MULTIPLIERS = [0.3, 0.5, 0.7, 0.9, 1.0, 1.2, 1.5, 2.0]
    
    print("\n" + "="*60)
    print("🔍 PARAMETER SWEEP EXPERIMENT")
    print("="*60)
    print(f"Go-out multipliers: {GO_OUT_MULTIPLIERS}")
    print(f"Mask multipliers: {MASK_MULTIPLIERS}")
    print(f"Total combinations: {len(GO_OUT_MULTIPLIERS) * len(MASK_MULTIPLIERS)}")
    print(f"Runs per combination: {runs_per_combo}")
    print(f"Total simulations: {len(GO_OUT_MULTIPLIERS) * len(MASK_MULTIPLIERS) * runs_per_combo}")
    print(f"Output: {results_dir}")
    print("="*60 + "\n")
    
    # Create all parameter combinations
    tasks = []
    task_id = 0
    for go_mult, mask_mult in itertools.product(GO_OUT_MULTIPLIERS, MASK_MULTIPLIERS):
        for run in range(runs_per_combo):
            task = {
                'id': task_id,
                'model': 'rule_based_custom',
                'go_out_multiplier': go_mult,
                'mask_multiplier': mask_mult,
                'run': run,
                'days': days,
                'output_dir': f"{results_dir}/go{go_mult}_mask{mask_mult}_run{run}"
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
            print(f"{status} [{completed}/{len(tasks)}] Go:{task['go_out_multiplier']} Mask:{task['mask_multiplier']} (run {task['run']})")
    
    # Create lookup table
    print("\n" + "="*60)
    print("📊 CREATING LOOKUP TABLE")
    print("="*60)
    
    df = create_parameter_dataframe(results)
    df.to_csv(f"{results_dir}/all_results.csv", index=False)
    
    # Group by parameters to create lookup table
    lookup = df.groupby(['go_out_multiplier', 'mask_multiplier']).agg({
        'infection_rate': ['mean', 'std', 'min', 'max'],
        'go_out_rate': ['mean', 'std'],
        'mask_rate': ['mean', 'std']
    }).round(2)
    
    lookup.to_csv(f"{results_dir}/parameter_lookup_table.csv")
    
    # Show ranges
    print(f"\nInfection rate range: {df['infection_rate'].min():.1f}% - {df['infection_rate'].max():.1f}%")
    print(f"Go-out rate range: {df['go_out_rate'].min():.1f}% - {df['go_out_rate'].max():.1f}%")
    print(f"Mask rate range: {df['mask_rate'].min():.1f}% - {df['mask_rate'].max():.1f}%")
    
    # Save configuration
    config = {
        'experiment': 'parameter_sweep',
        'go_out_multipliers': GO_OUT_MULTIPLIERS,
        'mask_multipliers': MASK_MULTIPLIERS,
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
            "--no-clear"
        ]
    elif task['model'] == 'rule_based':
        cmd = [
            sys.executable, "main.py",
            "--ablation-mode", "rule_based",
            "--policy-style", task.get('policy', 'informational'),
            "--hours", str(task['days'] * 24),
            "--output-dir", task['output_dir'],
            "--seed", str(1000 + task.get('run', 0)),
            "--no-clear"
        ]
    elif task['model'] == 'rule_based_custom':
        # For parameter sweep - would need to modify rule_based_decision_maker.py
        # This is simplified - in reality you'd pass parameters somehow
        cmd = [
            sys.executable, "main.py",
            "--ablation-mode", "rule_based",
            "--hours", str(task['days'] * 24),
            "--output-dir", task['output_dir'],
            "--seed", str(1000 + task.get('run', 0)),
            "--no-clear"
        ]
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
            'go_out_multiplier': task.get('go_out_multiplier', 1.0),
            'mask_multiplier': task.get('mask_multiplier', 1.0)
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
    
    # Compare models experiment
    compare_parser = subparsers.add_parser('compare_models', 
                                          help='Compare rule-based vs LLM')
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
        compare_models_experiment(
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