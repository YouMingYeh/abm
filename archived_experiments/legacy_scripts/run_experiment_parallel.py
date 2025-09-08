#!/usr/bin/env python3
"""
Parallel 30-Day Epidemic Simulation Experiment Runner
Runs 4 policies × 3 runs each = 12 simulations in parallel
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
POLICIES = ["informational", "authoritative", "advisory", "fear_based"]
DEFAULT_RUNS_PER_POLICY = 3
DEFAULT_SIMULATION_DAYS = 30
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
    """Run a single simulation and return results"""
    policy, run_id, output_dir, hours, sample_rate, base_params = args
    
    sim_output_dir = os.path.join(output_dir, f"{policy}_run_{run_id}")
    
    # Construct command
    cmd = [
        sys.executable, "main.py",
        "--experiment", policy,
        "--grid", str(base_params["grid"]),
        "--agents", str(base_params["agents"]),
        "--homes", str(base_params["homes"]),
        "--hours", str(hours),
        "--initial-infected", str(base_params["initial_infected"]),
        "--initial-exposed", str(base_params["initial_exposed"]),
        "--transmission-rate", str(base_params["transmission_rate"]),
        "--sample-rate", str(sample_rate),
        "--output-dir", sim_output_dir,
        "--seed", str(42 + run_id + POLICIES.index(policy) * 10)  # Unique seed per run
        # Removed --report flag to ensure data files are generated
    ]
    
    start_time = datetime.now()
    
    try:
        # Run simulation
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=14400)  # 4 hour timeout
        
        duration = (datetime.now() - start_time).total_seconds()
        
        if result.returncode == 0:
            return {
                'policy': policy,
                'run_id': run_id,
                'output_dir': sim_output_dir,
                'success': True,
                'duration': duration,
                'metrics': extract_metrics_from_run(sim_output_dir)
            }
        else:
            return {
                'policy': policy,
                'run_id': run_id,
                'output_dir': sim_output_dir,
                'success': False,
                'duration': duration,
                'error': result.stderr[-500:]  # Last 500 chars of error
            }
            
    except subprocess.TimeoutExpired:
        return {
            'policy': policy,
            'run_id': run_id,
            'output_dir': sim_output_dir,
            'success': False,
            'error': 'Timeout after 4 hours'
        }
    except Exception as e:
        return {
            'policy': policy,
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
                metrics['final_infected'] = row.get('final_infected', 0)
                metrics['peak_infected'] = row.get('peak_infected', metrics['final_infected'])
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
    
    # Count reflections
    language_file = os.path.join(output_dir, "enhanced_language_data.json")
    if os.path.exists(language_file):
        try:
            with open(language_file, 'r') as f:
                language_data = json.load(f)
                total_reflections = sum(day.get('reflection_count', 0) for day in language_data)
                metrics['total_reflections'] = total_reflections
                metrics['days_with_reflections'] = len(language_data)
        except:
            pass
    
    return metrics

def analyze_results(results):
    """Analyze results across all runs"""
    # Group by policy
    policy_results = {policy: [] for policy in POLICIES}
    
    for result in results:
        if result['success'] and result.get('metrics'):
            policy_results[result['policy']].append(result['metrics'])
    
    # Calculate statistics
    statistics = {}
    
    for policy, runs in policy_results.items():
        if not runs:
            continue
            
        stats = {}
        
        # Get all metric names
        all_metrics = set()
        for run in runs:
            all_metrics.update(run.keys())
        
        # Calculate stats for each metric
        for metric in all_metrics:
            values = [run.get(metric, 0) for run in runs]
            stats[metric] = {
                'mean': float(np.mean(values)),
                'std': float(np.std(values)),
                'min': float(np.min(values)),
                'max': float(np.max(values)),
                'values': [float(v) for v in values]
            }
        
        statistics[policy] = stats
    
    return statistics

def generate_report(results, statistics, output_dir, args):
    """Generate comprehensive report"""
    report_path = os.path.join(output_dir, "parallel_experiment_report.md")
    
    with open(report_path, 'w') as f:
        f.write(f"# {args.days}-Day Parallel Epidemic Simulation Results\n\n")
        f.write(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Configuration
        f.write("## Configuration\n\n")
        f.write(f"- **Policies**: {', '.join(POLICIES)}\n")
        f.write(f"- **Runs per policy**: {args.runs}\n")
        f.write(f"- **Simulation duration**: {args.days} days ({args.days * 24} hours)\n")
        f.write(f"- **Population**: {BASE_PARAMS['agents']} agents\n")
        f.write(f"- **LLM sampling**: {args.sample_rate:.0%} ({int(BASE_PARAMS['agents'] * args.sample_rate)} agents/day)\n")
        f.write(f"- **Initial infected/exposed**: {BASE_PARAMS['initial_infected']}/{BASE_PARAMS['initial_exposed']}\n")
        f.write(f"- **Parallel workers**: {args.workers}\n\n")
        
        # Execution summary
        successful = sum(1 for r in results if r['success'])
        f.write("## Execution Summary\n\n")
        f.write(f"- **Total simulations**: {len(results)}\n")
        f.write(f"- **Successful**: {successful}\n")
        f.write(f"- **Failed**: {len(results) - successful}\n\n")
        
        if successful < len(results):
            f.write("### Failed Runs\n\n")
            for r in results:
                if not r['success']:
                    f.write(f"- {r['policy']} run {r['run_id']}: {r.get('error', 'Unknown error')[:100]}\n")
            f.write("\n")
        
        # Key metrics comparison
        f.write("## Key Metrics Comparison\n\n")
        
        metrics_to_show = [
            ('attack_rate', 'Attack Rate (%)', 1),
            ('total_infections', 'Total Infections', 1),
            ('avg_go_out_rate', 'Avg Go-Out Rate (%)', 1),
            ('avg_mask_rate', 'Avg Mask Rate (%)', 1),
            ('qol_total', 'Quality of Life Score', 1),
            ('total_reflections', 'Total Reflections', 1)
        ]
        
        for metric_key, metric_name, scale in metrics_to_show:
            f.write(f"### {metric_name}\n\n")
            f.write("| Policy | Mean ± Std | Min | Max |\n")
            f.write("|--------|------------|-----|-----|\n")
            
            for policy in POLICIES:
                if policy in statistics and metric_key in statistics[policy]:
                    s = statistics[policy][metric_key]
                    f.write(f"| {policy} | {s['mean']*scale:.2f} ± {s['std']*scale:.2f} | ")
                    f.write(f"{s['min']*scale:.2f} | {s['max']*scale:.2f} |\n")
                else:
                    f.write(f"| {policy} | N/A | N/A | N/A |\n")
            f.write("\n")
        
        # Quality of Life Breakdown
        f.write("## Quality of Life Components\n\n")
        f.write("| Policy | Economic | Psychological | Social | Health | Total |\n")
        f.write("|--------|----------|---------------|--------|--------|-------|\n")
        
        for policy in POLICIES:
            if policy in statistics:
                s = statistics[policy]
                f.write(f"| {policy} | ")
                
                for component in ['qol_economic', 'qol_psychological', 'qol_social', 'qol_health', 'qol_total']:
                    if component in s:
                        f.write(f"{s[component]['mean']:.2f} ± {s[component]['std']:.2f} | ")
                    else:
                        f.write("N/A | ")
                f.write("\n")
        
        f.write("\n## Language Data Summary\n\n")
        
        # Check for meaningful reflections
        for policy in POLICIES:
            if policy in statistics and 'total_reflections' in statistics[policy]:
                f.write(f"### {policy.title()}\n")
                f.write(f"- Total reflections across runs: {sum(statistics[policy]['total_reflections']['values'])}\n")
                f.write(f"- Average per run: {statistics[policy]['total_reflections']['mean']:.0f}\n\n")
    
    print(f"\n📊 Report saved: {report_path}")
    
    # Save raw data as JSON
    json_path = os.path.join(output_dir, "experiment_results.json")
    with open(json_path, 'w') as f:
        json.dump({
            'configuration': {
                'policies': POLICIES,
                'runs_per_policy': args.runs,
                'days': args.days,
                'sample_rate': args.sample_rate,
                'workers': args.workers,
                'base_params': BASE_PARAMS
            },
            'results': results,
            'statistics': {
                policy: {
                    metric: {k: v for k, v in stats.items() if k != 'values'}
                    for metric, stats in policy_stats.items()
                }
                for policy, policy_stats in statistics.items()
            }
        }, f, indent=2)
    
    print(f"📊 Raw data saved: {json_path}")

def main():
    parser = argparse.ArgumentParser(
        description="Run parallel 30-day epidemic simulation experiment"
    )
    parser.add_argument('--output-dir', default='parallel_30day_experiment',
                        help='Output directory for results')
    parser.add_argument('--runs', type=int, default=DEFAULT_RUNS_PER_POLICY,
                        help=f'Runs per policy (default: {DEFAULT_RUNS_PER_POLICY})')
    parser.add_argument('--days', type=int, default=DEFAULT_SIMULATION_DAYS,
                        help=f'Simulation days (default: {DEFAULT_SIMULATION_DAYS})')
    parser.add_argument('--sample-rate', type=float, default=DEFAULT_SAMPLE_RATE,
                        help=f'LLM sampling rate (default: {DEFAULT_SAMPLE_RATE})')
    parser.add_argument('--workers', type=int, default=None,
                        help='Number of parallel workers (default: CPU count)')
    parser.add_argument('--dry-run', action='store_true',
                        help='Show what would run without executing')
    
    args = parser.parse_args()
    
    # Set workers to CPU count if not specified
    if args.workers is None:
        args.workers = min(multiprocessing.cpu_count(), len(POLICIES) * args.runs)
    
    print(f"🧪 Parallel {args.days}-Day Epidemic Simulation Experiment")
    print("=" * 60)
    print(f"Policies: {', '.join(POLICIES)}")
    print(f"Runs per policy: {args.runs}")
    print(f"Total simulations: {len(POLICIES) * args.runs}")
    print(f"Simulation duration: {args.days} days")
    print(f"LLM sampling: {args.sample_rate:.0%} ({int(BASE_PARAMS['agents'] * args.sample_rate)} agents/day)")
    print(f"Parallel workers: {args.workers}")
    print(f"Output directory: {args.output_dir}")
    
    if args.dry_run:
        print("\n🔍 DRY RUN - No simulations will be executed")
        print("\nWould run:")
        for policy in POLICIES:
            for run_id in range(1, args.runs + 1):
                print(f"  - {policy} run {run_id}")
        return
    
    # Check API key
    if not os.getenv('GOOGLE_API_KEY'):
        print("\n⚠️  Warning: GOOGLE_API_KEY not set")
        print("The simulation will run but without LLM features")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Estimate time and cost
    total_agent_days = BASE_PARAMS['agents'] * args.days * len(POLICIES) * args.runs
    sampled_agent_days = total_agent_days * args.sample_rate
    estimated_api_calls = sampled_agent_days * 2  # Decisions + reflections
    # Gemini 2.5 Flash Lite pricing: ~$0.00005 per 1K tokens average
    estimated_cost = (estimated_api_calls * 150 / 1000) * 0.00005
    
    print(f"\n💰 Estimates:")
    print(f"   Total agent-days: {total_agent_days:,}")
    print(f"   Sampled agent-days: {sampled_agent_days:,.0f}")
    print(f"   Estimated API calls: {estimated_api_calls:,.0f}")
    print(f"   Estimated cost: ${estimated_cost:.2f}")
    # Without rate limiting: Fast API calls, estimated ~5-10 minutes per 30-day simulation
    min_time_per_sim = args.days * 0.2 / 60  # hours (much faster without rate limiting)
    print(f"   Estimated time per simulation: ~{min_time_per_sim*60:.0f} minutes (no rate limiting)")
    print(f"   Total time (parallel): ~{min_time_per_sim*60:.0f} minutes")
    
    response = input("\nProceed? (y/n): ")
    if response.lower() != 'y':
        return
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Prepare all tasks
    tasks = []
    for policy in POLICIES:
        for run_id in range(1, args.runs + 1):
            tasks.append((
                policy,
                run_id,
                args.output_dir,
                args.days * 24,  # hours
                args.sample_rate,
                BASE_PARAMS
            ))
    
    print(f"\n🚀 Starting {len(tasks)} simulations with {args.workers} workers...\n")
    
    results = []
    completed = 0
    
    # Run simulations in parallel
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        # Submit all tasks
        future_to_task = {executor.submit(run_single_simulation, task): task for task in tasks}
        
        # Process as they complete
        for future in as_completed(future_to_task):
            completed += 1
            result = future.result()
            results.append(result)
            
            status = "✅" if result['success'] else "❌"
            print(f"[{completed}/{len(tasks)}] {status} {result['policy']} run {result['run_id']}", end="")
            
            if result['success']:
                print(f" ({result['duration']:.1f}s)")
                if 'metrics' in result and result['metrics']:
                    m = result['metrics']
                    print(f"     → Attack rate: {m.get('attack_rate', 'N/A')}%, "
                          f"QoL: {m.get('qol_total', 'N/A'):.2f}, "
                          f"Reflections: {m.get('total_reflections', 'N/A')}")
            else:
                print(f" - {result.get('error', 'Unknown error')[:50]}")
    
    print("\n\n📊 Analyzing results...")
    
    # Analyze results
    statistics = analyze_results(results)
    
    # Generate report
    generate_report(results, statistics, args.output_dir, args)
    
    # Summary
    successful = sum(1 for r in results if r['success'])
    print(f"\n✅ Experiment completed!")
    print(f"   Successful runs: {successful}/{len(tasks)}")
    print(f"   Results saved to: {args.output_dir}/")
    
    if successful < len(tasks):
        print(f"\n⚠️  {len(tasks) - successful} simulations failed. Check the report for details.")

if __name__ == "__main__":
    main()