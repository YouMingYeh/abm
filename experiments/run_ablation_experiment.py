#!/usr/bin/env python3
"""
Ablation Study Experiment Runner
Compares three decision-making approaches:
1. Rule-based (traditional ABM baseline)
2. LLM without reflection
3. LLM with reflection (full model)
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
import multiprocessing

# Load .env file if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configuration
DECISION_MAKERS = ["rule_based", "llm_with_reflection"]  # 2 decision making approaches
POLICY_CONTEXTS = ["authoritative", "advisory", "fear_based"]  # 3 policy language styles
DEFAULT_RUNS_PER_CONDITION = 5
DEFAULT_SIMULATION_DAYS = 14  # Shorter for more experiments
DEFAULT_SAMPLE_RATE = 0.1  # 10% of agents use LLM per day

# Simulation parameters
BASE_PARAMS = {
    "grid": 25,
    "agents": 100,
    "homes": 20,
    "initial_infected": 3,
    "initial_exposed": 5,
    "transmission_rate": 0.20
}

def run_single_simulation(args):
    """Run a single simulation with specified decision maker and policy"""
    decision_maker, policy_style, run_id, output_dir, hours, sample_rate, base_params = args
    
    condition_name = f"{decision_maker}_{policy_style}"
    sim_output_dir = os.path.join(output_dir, f"{condition_name}_run_{run_id}")
    
    # Construct command based on condition
    cmd = [
        sys.executable, "main.py",
        "--experiment", policy_style,  # Use specific policy for this condition
        "--grid", str(base_params["grid"]),
        "--agents", str(base_params["agents"]),
        "--homes", str(base_params["homes"]),
        "--hours", str(hours),
        "--initial-infected", str(base_params["initial_infected"]),
        "--initial-exposed", str(base_params["initial_exposed"]),
        "--transmission-rate", str(base_params["transmission_rate"]),
        "--output-dir", sim_output_dir,
        "--seed", str(42 + run_id),  # Unique seed per run but same across conditions
        "--ablation-mode", decision_maker  # Decision maker type
    ]
    
    # Add sample rate for LLM condition
    if decision_maker == "llm_with_reflection":
        cmd.extend(["--sample-rate", str(sample_rate)])
    
    start_time = datetime.now()
    
    try:
        # Run simulation
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)  # 2 hour timeout
        
        duration = (datetime.now() - start_time).total_seconds()
        
        if result.returncode == 0:
            return {
                'decision_maker': decision_maker,
                'policy_style': policy_style,
                'condition': condition_name,
                'run_id': run_id,
                'output_dir': sim_output_dir,
                'success': True,
                'duration': duration,
                'metrics': extract_metrics_from_run(sim_output_dir)
            }
        else:
            return {
                'decision_maker': decision_maker,
                'policy_style': policy_style,
                'condition': condition_name,
                'run_id': run_id,
                'output_dir': sim_output_dir,
                'success': False,
                'duration': duration,
                'error': result.stderr[-500:]  # Last 500 chars of error
            }
            
    except subprocess.TimeoutExpired:
        return {
            'decision_maker': decision_maker,
            'policy_style': policy_style,
            'condition': condition_name,
            'run_id': run_id,
            'output_dir': sim_output_dir,
            'success': False,
            'error': 'Timeout after 2 hours'
        }
    except Exception as e:
        return {
            'condition': condition,
            'run_id': run_id,
            'output_dir': sim_output_dir,
            'success': False,
            'error': str(e)
        }

def extract_metrics_from_run(output_dir):
    """Extract key metrics from a simulation run"""
    metrics = {}
    
    # Load epidemic summary
    summary_file = os.path.join(output_dir, "epidemic_summary.csv")
    if os.path.exists(summary_file):
        try:
            df = pd.read_csv(summary_file)
            if len(df) > 0:
                row = df.iloc[0]
                metrics['attack_rate'] = row.get('attack_rate', 0)
                metrics['total_infections'] = row.get('total_infections', 0)
                metrics['peak_infected'] = row.get('peak_infected', 0)
                metrics['peak_day'] = row.get('peak_day', 0)
                metrics['final_infected'] = row.get('final_infected', 0)
                metrics['final_deaths'] = row.get('final_deaths', 0)
        except:
            pass
    
    # Load behavior metrics
    behavior_file = os.path.join(output_dir, "daily_behavior_metrics.csv")
    if os.path.exists(behavior_file):
        try:
            df = pd.read_csv(behavior_file)
            if len(df) > 0:
                metrics['avg_go_out_rate'] = df['go_out_rate'].mean()
                metrics['avg_mask_rate'] = df['mask_wearing_rate'].mean()
                metrics['final_go_out_rate'] = df['go_out_rate'].iloc[-1]
                metrics['final_mask_rate'] = df['mask_wearing_rate'].iloc[-1]
                
                # Calculate behavior volatility (standard deviation)
                metrics['go_out_volatility'] = df['go_out_rate'].std()
                metrics['mask_volatility'] = df['mask_wearing_rate'].std()
        except:
            pass
    
    # Load quality of life summary
    qol_file = os.path.join(output_dir, "quality_of_life_summary.csv")
    if os.path.exists(qol_file):
        try:
            df = pd.read_csv(qol_file)
            if len(df) > 0:
                row = df.iloc[0]
                metrics['qol_total'] = row.get('recent_total_avg', 0)
                metrics['qol_economic'] = row.get('recent_economic_avg', 0)
                metrics['qol_psychological'] = row.get('recent_psychological_avg', 0)
                metrics['qol_social'] = row.get('recent_social_avg', 0)
                metrics['qol_health'] = row.get('recent_health_avg', 0)
        except:
            pass
    
    # Load memory diversity metrics (for LLM conditions)
    memory_file = os.path.join(output_dir, "memory", "agent_memories.csv")
    if os.path.exists(memory_file):
        try:
            df = pd.read_csv(memory_file)
            if len(df) > 0:
                # Calculate unique memory patterns
                thought_memories = df[df['type'] == 'thought']['content']
                if len(thought_memories) > 0:
                    metrics['memory_diversity'] = len(thought_memories.unique()) / len(thought_memories)
                else:
                    metrics['memory_diversity'] = 0
        except:
            pass
    
    return metrics

def run_ablation_experiment(output_base_dir: str, runs_per_condition: int, 
                          simulation_days: int, sample_rate: float, max_workers: int):
    """Run the complete enhanced experiment with policy contexts"""
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = os.path.join(output_base_dir, f"policy_comparison_{timestamp}_{runs_per_condition}runs_{simulation_days}days")
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"🧪 Enhanced Policy Context Experiment")
    print(f"   Decision makers: {', '.join(DECISION_MAKERS)}")
    print(f"   Policy contexts: {', '.join(POLICY_CONTEXTS)}")
    print(f"   Total conditions: {len(DECISION_MAKERS) * len(POLICY_CONTEXTS)}")
    print(f"   Runs per condition: {runs_per_condition}")
    print(f"   Simulation days: {simulation_days}")
    print(f"   Sample rate (for LLM): {sample_rate:.1%}")
    print(f"   Output directory: {output_dir}")
    print(f"   Max parallel workers: {max_workers}")
    print("=" * 70)
    
    # Prepare all simulation tasks
    tasks = []
    hours = simulation_days * 24
    
    # Generate all combinations of decision makers and policy contexts
    for decision_maker in DECISION_MAKERS:
        for policy_style in POLICY_CONTEXTS:
            for run_id in range(runs_per_condition):
                tasks.append((decision_maker, policy_style, run_id, output_dir, hours, sample_rate, BASE_PARAMS))
    
    total_tasks = len(tasks)
    print(f"📊 Total simulations to run: {total_tasks}")
    
    # Run simulations in parallel
    results = []
    completed = 0
    
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_task = {executor.submit(run_single_simulation, task): task for task in tasks}
        
        # Process completed tasks
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            try:
                result = future.result()
                results.append(result)
                completed += 1
                
                status = "✅" if result['success'] else "❌"
                print(f"{status} [{completed}/{total_tasks}] {result['condition']} run {result['run_id']} "
                      f"(duration: {result.get('duration', 0):.1f}s)")
                
                if not result['success']:
                    print(f"   Error: {result.get('error', 'Unknown')[:100]}")
                    
            except Exception as exc:
                completed += 1
                print(f"❌ [{completed}/{total_tasks}] Task {task[0]} run {task[1]} generated exception: {exc}")
    
    # Aggregate results
    print("\n" + "=" * 60)
    print("📈 Aggregating Results...")
    
    aggregate_results(results, output_dir)
    
    # Print summary
    print_experiment_summary(results)
    
    return output_dir

def aggregate_results(results: list, output_dir: str):
    """Aggregate results across all runs and conditions"""
    
    # Convert results to DataFrame
    rows = []
    for result in results:
        if result['success'] and 'metrics' in result:
            row = {
                'decision_maker': result['decision_maker'],
                'policy_style': result['policy_style'], 
                'condition': result['condition'],
                'run_id': result['run_id']
            }
            row.update(result['metrics'])
            rows.append(row)
    
    if not rows:
        print("⚠️  No successful runs to aggregate")
        return
    
    df = pd.DataFrame(rows)
    
    # Save raw results
    raw_file = os.path.join(output_dir, "policy_comparison_raw_results.csv")
    df.to_csv(raw_file, index=False)
    print(f"💾 Raw results saved to: {raw_file}")
    
    # Calculate summary statistics by condition (decision maker + policy)
    summary = df.groupby(['decision_maker', 'policy_style']).agg({
        'attack_rate': ['mean', 'std', 'min', 'max'],
        'peak_infected': ['mean', 'std'],
        'peak_day': ['mean', 'std'],
        'avg_go_out_rate': ['mean', 'std'],
        'avg_mask_rate': ['mean', 'std'],
        'qol_total': ['mean', 'std'],
        'go_out_volatility': ['mean', 'std'],
        'mask_volatility': ['mean', 'std']
    }).round(4)
    
    summary_file = os.path.join(output_dir, "policy_comparison_summary.csv")
    summary.to_csv(summary_file)
    print(f"💾 Summary statistics saved to: {summary_file}")
    
    # Create policy comparison table
    pivot_attack = df.pivot_table(values='attack_rate', index='decision_maker', 
                                 columns='policy_style', aggfunc='mean').round(1)
    pivot_qol = df.pivot_table(values='qol_total', index='decision_maker', 
                              columns='policy_style', aggfunc='mean').round(2)
    
    print("\n📊 POLICY COMPARISON TABLE")
    print("=" * 60)
    print("Attack Rate (%) by Decision Maker and Policy:")
    print(pivot_attack)
    print("\nQuality of Life by Decision Maker and Policy:")
    print(pivot_qol)
    
    # Save pivot tables
    pivot_attack.to_csv(os.path.join(output_dir, "attack_rate_by_policy.csv"))
    pivot_qol.to_csv(os.path.join(output_dir, "qol_by_policy.csv"))
    
    # Save configuration
    config = {
        'decision_makers': DECISION_MAKERS,
        'policy_contexts': POLICY_CONTEXTS,
        'runs_per_condition': len(df[df['decision_maker'] == DECISION_MAKERS[0]]) // len(POLICY_CONTEXTS),
        'simulation_days': int(df['peak_day'].max()) if 'peak_day' in df else 14,
        'base_params': BASE_PARAMS,
        'timestamp': datetime.now().isoformat()
    }
    
    config_file = os.path.join(output_dir, "experiment_config.json")
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"💾 Configuration saved to: {config_file}")

def print_experiment_summary(results: list):
    """Print summary of experiment results"""
    
    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]
    
    print("\n🎯 Experiment Summary")
    print("=" * 60)
    print(f"Total runs: {len(results)}")
    print(f"Successful: {len(successful)} ({len(successful)/len(results)*100:.1f}%)")
    print(f"Failed: {len(failed)} ({len(failed)/len(results)*100:.1f}%)")
    
    # Success rate by condition
    for decision_maker in DECISION_MAKERS:
        for policy_style in POLICY_CONTEXTS:
            condition = f"{decision_maker}_{policy_style}"
            condition_runs = [r for r in results if r['condition'] == condition]
            condition_success = [r for r in condition_runs if r['success']]
            print(f"\n{condition}:")
            print(f"  Success rate: {len(condition_success)}/{len(condition_runs)}")
        
        if condition_success:
            # Calculate average metrics
            avg_attack_rate = np.mean([r['metrics'].get('attack_rate', 0) for r in condition_success])
            avg_qol = np.mean([r['metrics'].get('qol_total', 0) for r in condition_success])
            avg_go_out = np.mean([r['metrics'].get('avg_go_out_rate', 0) for r in condition_success])
            
            print(f"  Avg attack rate: {avg_attack_rate:.1f}%")
            print(f"  Avg QoL score: {avg_qol:.2f}")
            print(f"  Avg go-out rate: {avg_go_out:.1f}%")

def main():
    parser = argparse.ArgumentParser(description='Run ablation study experiment')
    
    parser.add_argument('--runs', type=int, default=DEFAULT_RUNS_PER_CONDITION,
                       help=f'Number of runs per condition (default: {DEFAULT_RUNS_PER_CONDITION})')
    parser.add_argument('--days', type=int, default=DEFAULT_SIMULATION_DAYS,
                       help=f'Number of simulation days (default: {DEFAULT_SIMULATION_DAYS})')
    parser.add_argument('--sample-rate', type=float, default=DEFAULT_SAMPLE_RATE,
                       help=f'Fraction of agents to use LLM (default: {DEFAULT_SAMPLE_RATE})')
    parser.add_argument('--output-dir', type=str, default='ablation_results',
                       help='Base output directory (default: ablation_results)')
    parser.add_argument('--max-workers', type=int, default=multiprocessing.cpu_count() // 2,
                       help='Maximum parallel workers (default: half of CPU cores)')
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.runs <= 0:
        parser.error("Number of runs must be positive")
    if args.days <= 0:
        parser.error("Number of days must be positive")
    if not 0 < args.sample_rate <= 1:
        parser.error("Sample rate must be between 0 and 1")
    if args.max_workers <= 0:
        parser.error("Max workers must be positive")
    
    # Check for API key (needed for LLM conditions)
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key or api_key == 'YOUR_API_KEY_HERE':
        print("⚠️  Warning: No Google API key found. LLM conditions may fail.")
        print("   Set GOOGLE_API_KEY environment variable to enable LLM conditions.")
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Run experiment
    output_dir = run_ablation_experiment(
        args.output_dir,
        args.runs,
        args.days,
        args.sample_rate,
        args.max_workers
    )
    
    print(f"\n✅ Experiment complete!")
    print(f"📁 Results saved to: {output_dir}")
    print(f"📊 Run 'python analyze_ablation_results.py --data-dir {output_dir}' to analyze results")

if __name__ == "__main__":
    main()