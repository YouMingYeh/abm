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

# Load .env file if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Configuration
POLICIES = ["informational", "authoritative", "advisory", "fear_based"]
RUNS_PER_POLICY = 3
SIMULATION_DAYS = 30
SIMULATION_HOURS = SIMULATION_DAYS * 24  # 720 hours (30 days)
SAMPLE_RATE = 0.1  # 10% of agents use LLM per day

# Simulation parameters
BASE_PARAMS = {
    "grid": 25,
    "agents": 100,
    "homes": 20,
    "initial_infected": 3,
    "initial_exposed": 5,
    "transmission_rate": 0.20
}

def run_single_simulation(policy, run_id, output_base_dir, sample_rate=None, simulation_hours=None):
    """Run a single simulation and return the output directory"""
    
    output_dir = os.path.join(output_base_dir, f"{policy}_run_{run_id}")
    
    # Construct command
    cmd = [
        "python3", "main.py",
        "--experiment", policy,
        "--grid", str(BASE_PARAMS["grid"]),
        "--agents", str(BASE_PARAMS["agents"]),
        "--homes", str(BASE_PARAMS["homes"]),
        "--hours", str(simulation_hours if simulation_hours else SIMULATION_HOURS),
        "--initial-infected", str(BASE_PARAMS["initial_infected"]),
        "--initial-exposed", str(BASE_PARAMS["initial_exposed"]),
        "--transmission-rate", str(BASE_PARAMS["transmission_rate"]),
        "--sample-rate", str(sample_rate if sample_rate else SAMPLE_RATE),
        "--output-dir", output_dir,
        "--seed", str(run_id)  # For reproducibility
    ]
    
    # Only print in sequential mode
    if sample_rate is None:  # Sequential mode
        print(f"\n🚀 Running: {policy} (Run {run_id}/{RUNS_PER_POLICY})")
        print(f"   Command: {' '.join(cmd)}")
        print(f"   Output: {output_dir}")
    
    start_time = datetime.now()
    
    try:
        # Run simulation with sampling
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        
        duration = (datetime.now() - start_time).total_seconds()
        
        if result.returncode == 0:
            print(f"   ✅ Completed in {duration:.1f}s")
            return output_dir, True
        else:
            print(f"   ❌ Failed: {result.stderr}")
            return output_dir, False
            
    except subprocess.TimeoutExpired:
        print(f"   ❌ Timeout after 1 hour")
        return output_dir, False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return output_dir, False

def extract_metrics_from_run(output_dir):
    """Extract key metrics from a simulation run"""
    
    metrics = {}
    
    # Load epidemic summary
    summary_file = os.path.join(output_dir, "epidemic_summary.csv")
    if os.path.exists(summary_file):
        try:
            summary_df = pd.read_csv(summary_file)
            if len(summary_df) > 0:
                row = summary_df.iloc[0]
                metrics['attack_rate'] = row.get('attack_rate', 0)
                metrics['total_infected'] = row.get('total_infections', 0)
                metrics['total_deaths'] = row.get('total_deaths', 0)
                metrics['final_infected'] = row.get('final_infected', 0)
                metrics['final_recovered'] = row.get('final_recovered', 0)
        except Exception as e:
            print(f"   ⚠️  Error reading summary: {e}")
    
    # Load daily behavior metrics
    behavior_file = os.path.join(output_dir, "daily_behavior_metrics.csv")
    if os.path.exists(behavior_file):
        try:
            behavior_df = pd.read_csv(behavior_file)
            if len(behavior_df) > 0:
                metrics['avg_go_out_rate'] = behavior_df['go_out_rate'].mean()
                metrics['avg_mask_rate'] = behavior_df['mask_wearing_rate'].mean()
                metrics['final_go_out_rate'] = behavior_df['go_out_rate'].iloc[-1]
                metrics['final_mask_rate'] = behavior_df['mask_wearing_rate'].iloc[-1]
        except Exception as e:
            print(f"   ⚠️  Error reading behavior data: {e}")
    
    # Load quality of life summary metrics
    qol_summary_file = os.path.join(output_dir, "quality_of_life_summary.csv")
    if os.path.exists(qol_summary_file):
        try:
            qol_df = pd.read_csv(qol_summary_file)
            if len(qol_df) > 0:
                row = qol_df.iloc[0]
                metrics['avg_economic_benefit'] = row.get('recent_economic_avg', 0)
                metrics['avg_psychological_benefit'] = row.get('recent_psychological_avg', 0)
                metrics['avg_social_benefit'] = row.get('recent_social_avg', 0)
                metrics['avg_health_benefit'] = row.get('recent_health_avg', 0)
                metrics['avg_total_quality_score'] = row.get('recent_total_avg', 0)
        except Exception as e:
            print(f"   ⚠️  Error reading quality of life data: {e}")
    
    return metrics

def analyze_results(all_results):
    """Calculate mean and variance for each metric across policies"""
    
    # Organize results by policy
    policy_metrics = {policy: [] for policy in POLICIES}
    
    for result in all_results:
        policy = result['policy']
        if result['success'] and result['metrics']:
            policy_metrics[policy].append(result['metrics'])
    
    # Calculate statistics
    statistics = {}
    
    for policy in POLICIES:
        metrics_list = policy_metrics[policy]
        
        if not metrics_list:
            print(f"\n⚠️  No successful runs for {policy}")
            continue
            
        stats = {}
        
        # Get all metric names
        metric_names = set()
        for m in metrics_list:
            metric_names.update(m.keys())
        
        # Calculate mean and variance for each metric
        for metric in metric_names:
            values = [m.get(metric, 0) for m in metrics_list]
            if values:
                stats[metric] = {
                    'mean': np.mean(values),
                    'variance': np.var(values),
                    'std': np.std(values),
                    'min': np.min(values),
                    'max': np.max(values),
                    'values': values
                }
        
        statistics[policy] = stats
    
    return statistics

def generate_report(statistics, output_dir):
    """Generate a comprehensive report with results"""
    
    report_path = os.path.join(output_dir, "experiment_report.md")
    
    with open(report_path, 'w') as f:
        f.write(f"# {SIMULATION_DAYS}-Day Epidemic Simulation Experiment Report\n\n")
        f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## Experiment Configuration\n")
        f.write(f"- **Policies**: {', '.join(POLICIES)}\n")
        f.write(f"- **Runs per policy**: {RUNS_PER_POLICY}\n")
        f.write(f"- **Simulation duration**: {SIMULATION_DAYS} days\n")
        f.write(f"- **Agent sampling**: {SAMPLE_RATE:.0%} ({int(BASE_PARAMS['agents'] * SAMPLE_RATE)} agents per day)\n")
        f.write(f"- **Population**: {BASE_PARAMS['agents']} agents\n")
        f.write(f"- **Initial infected**: {BASE_PARAMS['initial_infected']}\n")
        f.write(f"- **Initial exposed**: {BASE_PARAMS['initial_exposed']}\n")
        f.write(f"- **Transmission rate**: {BASE_PARAMS['transmission_rate']}\n\n")
        
        f.write("## Results Summary\n\n")
        
        # Key metrics to highlight
        key_metrics = [
            ('attack_rate', 'Attack Rate (%)', 100),
            ('avg_go_out_rate', 'Average Go-Out Rate (%)', 100),
            ('avg_mask_rate', 'Average Mask-Wearing Rate (%)', 100),
            ('total_infected', 'Total Infected', 1),
            ('total_deaths', 'Total Deaths', 1),
            ('final_infected', 'Final Infected', 1),
            ('avg_total_quality_score', 'Average Quality of Life Score', 1),
            ('avg_economic_benefit', 'Average Economic Benefit', 1),
            ('avg_psychological_benefit', 'Average Psychological Benefit', 1),
            ('avg_social_benefit', 'Average Social Benefit', 1)
        ]
        
        for metric_key, metric_name, multiplier in key_metrics:
            f.write(f"### {metric_name}\n\n")
            f.write("| Policy | Mean | Std Dev | Variance | Min | Max |\n")
            f.write("|--------|------|---------|----------|-----|-----|\n")
            
            for policy in POLICIES:
                if policy in statistics and metric_key in statistics[policy]:
                    s = statistics[policy][metric_key]
                    f.write(f"| {policy} | ")
                    f.write(f"{s['mean']*multiplier:.2f} | ")
                    f.write(f"{s['std']*multiplier:.2f} | ")
                    f.write(f"{s['variance']*multiplier*multiplier:.2f} | ")
                    f.write(f"{s['min']*multiplier:.2f} | ")
                    f.write(f"{s['max']*multiplier:.2f} |\n")
                else:
                    f.write(f"| {policy} | N/A | N/A | N/A | N/A | N/A |\n")
            
            f.write("\n")
        
        # Statistical significance (if we have scipy)
        try:
            from scipy import stats as scipy_stats
            
            f.write("## Statistical Analysis\n\n")
            
            # ANOVA for go-out rate
            if all(policy in statistics and 'avg_go_out_rate' in statistics[policy] for policy in POLICIES):
                f.write("### One-way ANOVA: Average Go-Out Rate\n\n")
                
                groups = [statistics[p]['avg_go_out_rate']['values'] for p in POLICIES]
                f_stat, p_value = scipy_stats.f_oneway(*groups)
                
                f.write(f"- F-statistic: {f_stat:.4f}\n")
                f.write(f"- p-value: {p_value:.4f}\n")
                f.write(f"- Significant at α=0.05: {'Yes' if p_value < 0.05 else 'No'}\n\n")
                
        except ImportError:
            f.write("\n*Note: Install scipy for statistical tests*\n\n")
        
        # Raw data
        f.write("## Raw Data\n\n")
        f.write("### All Metrics by Policy\n\n")
        
        for policy in POLICIES:
            if policy in statistics:
                f.write(f"#### {policy.title()}\n\n")
                f.write("```json\n")
                # Convert numpy arrays to lists for JSON serialization
                policy_data = {}
                for metric, values in statistics[policy].items():
                    policy_data[metric] = {
                        'mean': float(values['mean']),
                        'variance': float(values['variance']),
                        'std': float(values['std']),
                        'min': float(values['min']),
                        'max': float(values['max'])
                    }
                f.write(json.dumps(policy_data, indent=2))
                f.write("\n```\n\n")
    
    print(f"\n📊 Report generated: {report_path}")
    
    # Also save as CSV for easy analysis
    csv_path = os.path.join(output_dir, "experiment_results.csv")
    rows = []
    
    for policy in POLICIES:
        if policy in statistics:
            for metric, values in statistics[policy].items():
                rows.append({
                    'policy': policy,
                    'metric': metric,
                    'mean': values['mean'],
                    'variance': values['variance'],
                    'std': values['std'],
                    'min': values['min'],
                    'max': values['max']
                })
    
    if rows:
        df = pd.DataFrame(rows)
        df.to_csv(csv_path, index=False)
        print(f"📊 CSV data saved: {csv_path}")

def main():
    parser = argparse.ArgumentParser(description="Run 30-day epidemic simulation experiment with statistical analysis")
    parser.add_argument('--output-dir', default='30day_experiment', help='Output directory')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be run without executing')
    parser.add_argument('--sample-rate', type=float, default=0.1, help='Fraction of agents to use LLM (0.0-1.0, default: 0.1)')
    parser.add_argument('--runs', type=int, default=3, help='Number of runs per policy (default: 3)')
    parser.add_argument('--days', type=int, default=30, help='Number of days to simulate (default: 30)')
    parser.add_argument('--parallel', type=int, default=1, help='Number of parallel simulations to run (default: 1 = sequential)')
    parser.add_argument('--initial-infected', type=int, default=3, help='Number of initially infected agents (default: 3)')
    parser.add_argument('--initial-exposed', type=int, default=5, help='Number of initially exposed agents (default: 5)')
    
    args = parser.parse_args()
    
    # Update global variables from args
    global SAMPLE_RATE, RUNS_PER_POLICY, SIMULATION_DAYS, SIMULATION_HOURS, BASE_PARAMS
    SAMPLE_RATE = args.sample_rate
    RUNS_PER_POLICY = args.runs
    SIMULATION_DAYS = args.days
    SIMULATION_HOURS = SIMULATION_DAYS * 24
    BASE_PARAMS["initial_infected"] = args.initial_infected
    BASE_PARAMS["initial_exposed"] = args.initial_exposed
    
    print(f"🧪 {SIMULATION_DAYS}-Day Epidemic Simulation Experiment")
    print("=" * 50)
    print(f"Policies: {', '.join(POLICIES)}")
    print(f"Runs per policy: {RUNS_PER_POLICY}")
    print(f"Total simulations: {len(POLICIES) * RUNS_PER_POLICY}")
    print(f"Duration per simulation: {SIMULATION_DAYS} days")
    print(f"Agent sampling: {SAMPLE_RATE:.0%} ({int(BASE_PARAMS['agents'] * SAMPLE_RATE)} agents/day)")
    print(f"Initial infected/exposed: {BASE_PARAMS['initial_infected']}/{BASE_PARAMS['initial_exposed']}")
    print(f"Output directory: {args.output_dir}")
    
    if args.dry_run:
        print("\n🔍 DRY RUN - No simulations will be executed")
        print("\nSimulations that would be run:")
        for policy in POLICIES:
            for run_id in range(1, RUNS_PER_POLICY + 1):
                print(f"  - {policy} run {run_id}")
        return
    
    # Check for API key
    if not os.getenv('GOOGLE_API_KEY'):
        print("\n⚠️  Warning: GOOGLE_API_KEY not set")
        print("Set it with: export GOOGLE_API_KEY=your_key_here")
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Estimate cost
    total_agent_days = BASE_PARAMS['agents'] * SIMULATION_DAYS * len(POLICIES) * RUNS_PER_POLICY
    sampled_agent_days = total_agent_days * SAMPLE_RATE
    # Rough estimate: 5 API calls per agent per day (decision, reflection, news, behavior, etc.)
    estimated_api_calls = sampled_agent_days * 5
    estimated_cost = (estimated_api_calls * 150 / 1000) * 0.002  # 150 tokens per call, $0.002 per 1k tokens
    
    print(f"\n💰 Cost Estimate:")
    print(f"   Total agent-days: {total_agent_days:,}")
    print(f"   Sampled agent-days: {sampled_agent_days:,.0f}")
    print(f"   Estimated API calls: {estimated_api_calls:,.0f}")
    print(f"   Estimated cost: ${estimated_cost:.2f}")
    
    if estimated_cost > 10:
        print(f"\n⚠️  Warning: Estimated cost is ${estimated_cost:.2f}")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Run all simulations
    all_results = []
    total = len(POLICIES) * RUNS_PER_POLICY
    completed = 0
    
    print(f"\n🚀 Starting {total} simulations", end="")
    if args.parallel > 1:
        print(f" with {args.parallel} parallel workers...\n")
    else:
        print("...\n")
    
    # Prepare all simulation tasks
    simulation_tasks = []
    for policy in POLICIES:
        for run_id in range(1, RUNS_PER_POLICY + 1):
            simulation_tasks.append((policy, run_id, args.output_dir, SAMPLE_RATE, SIMULATION_HOURS))
    
    if args.parallel > 1:
        # Parallel execution
        with ProcessPoolExecutor(max_workers=args.parallel) as executor:
            # Submit all tasks
            future_to_task = {}
            for task in simulation_tasks:
                future = executor.submit(run_single_simulation, *task)
                future_to_task[future] = task
            
            # Process completed tasks
            for future in as_completed(future_to_task):
                policy, run_id, _, _, _ = future_to_task[future]
                completed += 1
                
                try:
                    output_dir, success = future.result()
                    print(f"[{completed}/{total}] {'✅' if success else '❌'} {policy} (Run {run_id})")
                    
                    # Extract metrics
                    metrics = {}
                    if success:
                        metrics = extract_metrics_from_run(output_dir)
                    
                    all_results.append({
                        'policy': policy,
                        'run_id': run_id,
                        'output_dir': output_dir,
                        'success': success,
                        'metrics': metrics
                    })
                except Exception as e:
                    print(f"[{completed}/{total}] ❌ {policy} (Run {run_id}) - Error: {str(e)[:100]}")
                    all_results.append({
                        'policy': policy,
                        'run_id': run_id,
                        'output_dir': os.path.join(args.output_dir, f"{policy}_run_{run_id}"),
                        'success': False,
                        'metrics': {}
                    })
    else:
        # Sequential execution (original)
        for policy in POLICIES:
            for run_id in range(1, RUNS_PER_POLICY + 1):
                completed += 1
                print(f"\n[{completed}/{total}] ", end="")
                
                output_dir, success = run_single_simulation(policy, run_id, args.output_dir, SAMPLE_RATE, SIMULATION_HOURS)
                
                # Extract metrics
                metrics = {}
                if success:
                    metrics = extract_metrics_from_run(output_dir)
                
                all_results.append({
                    'policy': policy,
                    'run_id': run_id,
                    'output_dir': output_dir,
                    'success': success,
                    'metrics': metrics
                })
    
    # Analyze results
    print("\n\n📊 Analyzing results...")
    statistics = analyze_results(all_results)
    
    # Generate report
    generate_report(statistics, args.output_dir)
    
    # Summary
    successful_runs = sum(1 for r in all_results if r['success'])
    print(f"\n✅ Experiment completed!")
    print(f"   Successful runs: {successful_runs}/{total}")
    print(f"   Results saved to: {args.output_dir}/")

if __name__ == "__main__":
    main()