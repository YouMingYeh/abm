#!/usr/bin/env python3
"""
Rule-based Parameter Sweep Experiment
Creates a comprehensive lookup table of different rule-based parameter combinations
to establish baseline ranges for comparing against LLM results.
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

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def create_custom_rule_based(go_out_multiplier, mask_multiplier, output_file):
    """Create a custom rule-based decision maker with specific parameters."""
    
    template = f'''"""
Custom Rule-Based Decision Maker - Parameter Sweep Version
Go-out multiplier: {go_out_multiplier}
Mask multiplier: {mask_multiplier}
"""

from typing import Dict, List, Optional
import random
from models.memory import MemoryItem

class RuleBasedDecisionMaker:
    def __init__(self, policy_style=None, **kwargs):
        """Initialize with fixed parameter multipliers."""
        self.policy_style = policy_style or 'informational'
        
        # Base risk thresholds
        self.risk_thresholds = {{
            'very_low': 0.02,
            'low': 0.05,
            'medium': 0.10,
            'high': 0.20,
            'very_high': 1.0
        }}
        
        # Fixed parameter combinations for this sweep
        base_go_out = {{
            'very_low': 0.80,
            'low': 0.65,
            'medium': 0.50,
            'high': 0.35,
            'very_high': 0.20
        }}
        
        base_mask = {{
            'very_low': 0.30,
            'low': 0.50,
            'medium': 0.70,
            'high': 0.85,
            'very_high': 0.95
        }}
        
        # Apply multipliers
        self.go_out_prob = {{k: max(0.05, min(0.95, v * {go_out_multiplier})) for k, v in base_go_out.items()}}
        self.mask_prob = {{k: max(0.05, min(0.98, v * {mask_multiplier})) for k, v in base_mask.items()}}
        
        # Constraints
        self.MIN_ACTIVITY = 0.10
        self.MAX_ACTIVITY = 0.90
        
        # Track epidemic context
        self.current_infection_rate = 0.0
        self.current_day = 0
        self.daily_decisions = {{}}
        self.previous_infection_rate = 0.0
        self.trend_multiplier = 1.0
    
    def _get_risk_level(self) -> str:
        """Determine current risk level."""
        if self.current_infection_rate < self.risk_thresholds['very_low']:
            return 'very_low'
        elif self.current_infection_rate < self.risk_thresholds['low']:
            return 'low'
        elif self.current_infection_rate < self.risk_thresholds['medium']:
            return 'medium'
        elif self.current_infection_rate < self.risk_thresholds['high']:
            return 'high'
        else:
            return 'very_high'
    
    def update_epidemic_context(self, infection_rate: float, day: int):
        """Update epidemic context."""
        self.current_infection_rate = infection_rate
        if day != self.current_day:
            self.current_day = day
            self.daily_decisions = {{}}
    
    def make_daily_plans_batch(self, agents_data: List[Dict], num_memories: int = None) -> List[Dict[str, bool]]:
        """Batch process decisions."""
        plans = []
        risk_level = self._get_risk_level()
        
        # Calculate target rates
        go_out_rate = self.go_out_prob[risk_level]
        mask_rate = self.mask_prob[risk_level]
        
        target_go_out = max(self.MIN_ACTIVITY, min(self.MAX_ACTIVITY, go_out_rate))
        num_go_out = max(int(len(agents_data) * target_go_out), 1)
        
        # Randomly select who goes out
        go_out_indices = set(random.sample(range(len(agents_data)), num_go_out))
        
        for i, data in enumerate(agents_data):
            go_out = i in go_out_indices
            wear_mask = random.random() < mask_rate if go_out else False
            
            plans.append({{
                'go_out': go_out,
                'wear_mask': wear_mask,
                'stay_home': not go_out
            }})
        
        return plans
    
    def process_news(self, news_content: str, current_day: int) -> str:
        """No news processing for rule-based."""
        return "Rule-based agents do not process news content."
    
    def generate_reflection(self, agent_id: int, memories: List[MemoryItem], current_day: int) -> str:
        """No reflection for rule-based."""
        return "Rule-based agents do not reflect."
'''
    
    with open(output_file, 'w') as f:
        f.write(template)

def run_single_simulation(params):
    """Run a single simulation with specific parameters."""
    go_out_mult, mask_mult, run_id, base_params = params
    
    # Create custom rule-based file
    custom_file = f"llm/custom_rule_based_{go_out_mult}_{mask_mult}.py"
    create_custom_rule_based(go_out_mult, mask_mult, custom_file)
    
    # Modify main.py temporarily to use custom rule-based
    output_dir = f"{base_params['output_base']}/params_go{go_out_mult}_mask{mask_mult}_run{run_id}"
    
    cmd = [
        "python3", "main.py",
        "--ablation-mode", "rule_based",
        "--hours", str(base_params['hours']),
        "--agents", str(base_params['agents']),
        "--homes", str(base_params['homes']),
        "--seed", str(base_params['seed_base'] + run_id),
        "--output-dir", output_dir,
        "--policy-style", "informational",  # Fixed for parameter sweep
        "--no-clear"
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=base_params['timeout'],
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        
        success = result.returncode == 0
        
        # Extract metrics if successful
        metrics = {}
        if success and os.path.exists(f"{output_dir}/epidemic_summary.csv"):
            try:
                df = pd.read_csv(f"{output_dir}/epidemic_summary.csv")
                if len(df) > 0:
                    metrics = {
                        'attack_rate': float(df.iloc[0]['final_infected']) / float(df.iloc[0]['total_agents']) * 100,
                        'total_infections': int(df.iloc[0]['total_infections']),
                        'final_infected': int(df.iloc[0]['final_infected']),
                        'transmission_rate': float(df.iloc[0]['transmission_rate'])
                    }
                    
                    # Get behavioral metrics if available
                    behavior_file = f"{output_dir}/daily_behavior_metrics.csv"
                    if os.path.exists(behavior_file):
                        behavior_df = pd.read_csv(behavior_file)
                        if len(behavior_df) > 0:
                            metrics.update({
                                'avg_go_out_rate': behavior_df['go_out_rate'].mean(),
                                'avg_mask_rate': behavior_df['mask_wearing_rate'].mean(),
                                'final_go_out_rate': behavior_df['go_out_rate'].iloc[-1],
                                'final_mask_rate': behavior_df['mask_wearing_rate'].iloc[-1]
                            })
            except Exception as e:
                print(f"Error extracting metrics: {e}")
                success = False
        
        # Cleanup custom file
        try:
            os.remove(custom_file)
        except:
            pass
        
        return {
            'go_out_multiplier': go_out_mult,
            'mask_multiplier': mask_mult,
            'run_id': run_id,
            'success': success,
            'metrics': metrics,
            'output_dir': output_dir
        }
        
    except subprocess.TimeoutExpired:
        try:
            os.remove(custom_file)
        except:
            pass
        return {
            'go_out_multiplier': go_out_mult,
            'mask_multiplier': mask_mult,
            'run_id': run_id,
            'success': False,
            'metrics': {},
            'error': 'Timeout'
        }
    except Exception as e:
        try:
            os.remove(custom_file)
        except:
            pass
        return {
            'go_out_multiplier': go_out_mult,
            'mask_multiplier': mask_mult,
            'run_id': run_id,
            'success': False,
            'metrics': {},
            'error': str(e)
        }

def create_parameter_combinations():
    """Create all parameter combinations to test."""
    # Go-out multipliers: from very conservative to very liberal
    go_out_multipliers = [0.3, 0.5, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.5, 2.0]
    
    # Mask multipliers: from low compliance to high compliance  
    mask_multipliers = [0.3, 0.5, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.5, 2.0]
    
    return list(itertools.product(go_out_multipliers, mask_multipliers))

def run_parameter_sweep(output_dir, runs_per_combination=3, days=7, max_workers=4):
    """Run comprehensive parameter sweep."""
    
    # Create output directory
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    full_output_dir = f"{output_dir}/rule_based_parameter_sweep_{timestamp}"
    os.makedirs(full_output_dir, exist_ok=True)
    
    # Get parameter combinations
    param_combinations = create_parameter_combinations()
    
    # Base simulation parameters
    base_params = {
        'output_base': full_output_dir,
        'hours': days * 24,
        'agents': 100,
        'homes': 30,
        'seed_base': 1000,
        'timeout': 120  # 2 minutes per simulation
    }
    
    print(f"🧪 Rule-based Parameter Sweep")
    print(f"   Parameter combinations: {len(param_combinations)}")
    print(f"   Runs per combination: {runs_per_combination}")
    print(f"   Total simulations: {len(param_combinations) * runs_per_combination}")
    print(f"   Simulation days: {days}")
    print(f"   Output directory: {full_output_dir}")
    print(f"   Max parallel workers: {max_workers}")
    print("=" * 70)
    
    # Create all tasks
    tasks = []
    for go_out_mult, mask_mult in param_combinations:
        for run_id in range(runs_per_combination):
            tasks.append((go_out_mult, mask_mult, run_id, base_params))
    
    # Run simulations in parallel
    results = []
    completed = 0
    
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        future_to_task = {executor.submit(run_single_simulation, task): task for task in tasks}
        
        for future in as_completed(future_to_task):
            result = future.result()
            results.append(result)
            completed += 1
            
            status = "✅" if result['success'] else "❌"
            print(f"{status} [{completed}/{len(tasks)}] Go:{result['go_out_multiplier']} Mask:{result['mask_multiplier']} Run:{result['run_id']}")
    
    # Save results
    results_df = pd.DataFrame(results)
    results_file = f"{full_output_dir}/parameter_sweep_results.csv"
    results_df.to_csv(results_file, index=False)
    
    # Create summary analysis
    successful_results = [r for r in results if r['success']]
    create_parameter_lookup_table(successful_results, full_output_dir)
    
    print(f"\n📊 Parameter Sweep Complete!")
    print(f"   Successful: {len(successful_results)}/{len(results)}")
    print(f"   Results saved to: {results_file}")
    
    return full_output_dir

def create_parameter_lookup_table(results, output_dir):
    """Create a lookup table showing parameter ranges and outcomes."""
    
    if not results:
        print("No successful results to create lookup table")
        return
    
    # Extract metrics from successful results
    data = []
    for result in results:
        if result['metrics']:
            row = {
                'go_out_multiplier': result['go_out_multiplier'],
                'mask_multiplier': result['mask_multiplier'],
                'run_id': result['run_id']
            }
            row.update(result['metrics'])
            data.append(row)
    
    if not data:
        print("No valid metrics to create lookup table")
        return
    
    df = pd.DataFrame(data)
    
    # Group by parameter combinations
    grouped = df.groupby(['go_out_multiplier', 'mask_multiplier']).agg({
        'attack_rate': ['mean', 'std', 'min', 'max'],
        'avg_go_out_rate': ['mean', 'std'],
        'avg_mask_rate': ['mean', 'std'],
        'total_infections': ['mean', 'std']
    }).round(2)
    
    # Flatten column names
    grouped.columns = ['_'.join(col).strip() for col in grouped.columns]
    grouped = grouped.reset_index()
    
    # Save lookup table
    lookup_file = f"{output_dir}/parameter_lookup_table.csv"
    grouped.to_csv(lookup_file, index=False)
    
    # Create summary statistics
    summary = {
        'parameter_ranges': {
            'go_out_multiplier': {'min': df['go_out_multiplier'].min(), 'max': df['go_out_multiplier'].max()},
            'mask_multiplier': {'min': df['mask_multiplier'].min(), 'max': df['mask_multiplier'].max()}
        },
        'outcome_ranges': {
            'attack_rate': {'min': df['attack_rate'].min(), 'max': df['attack_rate'].max()},
            'avg_go_out_rate': {'min': df['avg_go_out_rate'].min(), 'max': df['avg_go_out_rate'].max()},
            'avg_mask_rate': {'min': df['avg_mask_rate'].min(), 'max': df['avg_mask_rate'].max()}
        },
        'total_combinations': len(grouped),
        'successful_runs': len(df)
    }
    
    # Save summary
    summary_file = f"{output_dir}/parameter_sweep_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"📊 Lookup table saved: {lookup_file}")
    print(f"📊 Summary saved: {summary_file}")
    
    # Print key findings
    print(f"\n🔍 Parameter Sweep Summary:")
    print(f"   Tested {len(grouped)} parameter combinations")
    print(f"   Attack rate range: {df['attack_rate'].min():.1f}% - {df['attack_rate'].max():.1f}%")
    print(f"   Go-out rate range: {df['avg_go_out_rate'].min():.1f}% - {df['avg_go_out_rate'].max():.1f}%")
    print(f"   Mask rate range: {df['avg_mask_rate'].min():.1f}% - {df['avg_mask_rate'].max():.1f}%")

def main():
    parser = argparse.ArgumentParser(description="Run rule-based parameter sweep experiment")
    parser.add_argument('--output-dir', type=str, default='parameter_sweep_results',
                       help='Output directory for results')
    parser.add_argument('--runs', type=int, default=3,
                       help='Number of runs per parameter combination')
    parser.add_argument('--days', type=int, default=7,
                       help='Number of simulation days')
    parser.add_argument('--max-workers', type=int, default=4,
                       help='Maximum parallel workers')
    
    args = parser.parse_args()
    
    # Run parameter sweep
    output_dir = run_parameter_sweep(
        args.output_dir,
        runs_per_combination=args.runs,
        days=args.days,
        max_workers=args.max_workers
    )
    
    print(f"\n🎯 Use this lookup table to compare LLM results!")
    print(f"   If LLM results fall within the parameter ranges, they're achievable by rule-based")
    print(f"   If LLM results are outside ranges, they show unique capabilities")

if __name__ == "__main__":
    main()