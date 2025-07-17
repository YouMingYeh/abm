#!/usr/bin/env python3
"""
Cost-optimized analysis for budget-conscious research
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from analysis.batch_experiment import BatchExperiment

class CostOptimizedAnalysis(BatchExperiment):
    """Cost-optimized version of batch experiment"""
    
    def __init__(self, base_results_dir: str = "results"):
        super().__init__(base_results_dir)
        
        # COST-OPTIMIZED PARAMETERS
        self.default_params = {
            "grid_size": 20,           # Reduced from 25
            "num_agents": 50,          # Reduced from 100 (50% cost cut)
            "num_homes": 15,           # Reduced proportionally
            "simulation_hours": 7 * 24,  # 7 days instead of 28 (75% cost cut)
            "initial_infected": 2,     # Reduced proportionally
            "transmission_rate": 0.20
        }
        
        # Reduced policy set for testing
        self.policy_styles = ["informational", "authoritative", "fear_based"]  # 3 instead of 4
        
        print("🎯 Cost-Optimized Analysis Settings:")
        print(f"   Agents: {self.default_params['num_agents']} (50% reduction)")
        print(f"   Days: {self.default_params['simulation_hours']//24} (75% reduction)")
        print(f"   Policies: {len(self.policy_styles)} (25% reduction)")
        print(f"   Total cost reduction: ~85%")

def main():
    """Run cost-optimized analysis"""
    
    import argparse
    parser = argparse.ArgumentParser(description="Cost-Optimized Analysis")
    parser.add_argument('--runs', type=int, default=5, help='Runs per policy (default: 5)')
    parser.add_argument('--workers', type=int, default=2, help='Workers (default: 2)')
    parser.add_argument('--output-dir', type=str, default='cost_optimized_analysis')
    
    args = parser.parse_args()
    
    # Calculate estimated cost
    agents = 50
    days = 7 
    runs = args.runs
    policies = 3
    calls_per_agent_day = 3  # Morning plan + evening reflection + occasional decisions
    
    total_calls = agents * days * calls_per_agent_day * runs * policies
    estimated_cost = total_calls * 400 * 1e-6  # $1 per 1M tokens, ~400 tokens per call
    
    print(f"\n💰 Estimated Cost Analysis:")
    print(f"   Total LLM calls: {total_calls:,}")
    print(f"   Estimated cost: ${estimated_cost:.2f} USD")
    print(f"   Cost per policy: ${estimated_cost/policies:.2f} USD")
    
    if estimated_cost > 10:
        print(f"⚠️  Warning: Cost exceeds $10. Consider reducing --runs to {max(1, int(10*runs/estimated_cost))}")
        return
    
    # Run analysis
    analyzer = CostOptimizedAnalysis(args.output_dir)
    results = analyzer.run_batch_experiment(args.runs, args.workers)
    
    print(f"\n✅ Cost-optimized analysis complete!")
    print(f"   Results saved to: {args.output_dir}")

if __name__ == "__main__":
    main()