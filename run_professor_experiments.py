#!/usr/bin/env python3
"""
Run experiments for professor's requirements:
1. Rule-based parameter sweep for baseline
2. LLM-based experiments with policies
3. Compare behavior curves and QoL
"""

import subprocess
import sys
import os
from datetime import datetime

def run_rule_based_sweep():
    """Run parameter sweep for rule-based baseline."""
    print("="*60)
    print("📊 PHASE 1: Rule-based Parameter Sweep")
    print("="*60)
    print("Testing 100 combinations (10x10 grid)")
    print("This will establish baseline behavior patterns")
    
    cmd = [
        sys.executable, "run_experiment.py",
        "parameter_sweep",
        "--days", "7",
        "--runs", "2",  # 2 runs per combination for reliability
        "--workers", "4"  # Parallel processing
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ Parameter sweep complete!")
        # Extract output directory from stdout
        for line in result.stdout.split('\n'):
            if 'results/parameter_sweep_' in line:
                return line.strip()
    else:
        print(f"❌ Parameter sweep failed: {result.stderr}")
        return None

def run_llm_experiments():
    """Run LLM experiments with different policies."""
    print("\n" + "="*60)
    print("🤖 PHASE 2: LLM-based Experiments")
    print("="*60)
    print("Testing 3 policy types with LLM decision making")
    
    cmd = [
        sys.executable, "run_experiment.py",
        "compare_models",
        "--days", "7",
        "--runs", "3",  # 3 runs per condition
        "--workers", "2"  # Less parallel due to API limits
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ LLM experiments complete!")
        for line in result.stdout.split('\n'):
            if 'results/model_comparison_' in line:
                return line.strip()
    else:
        print(f"❌ LLM experiments failed: {result.stderr}")
        return None

def main():
    """Run all experiments for professor."""
    print("\n🚀 Starting Experiments for Professor")
    print("="*60)
    print("Goal: Show behavior curves + QoL differences")
    print("Focus: Rule-based vs LLM-based comparison")
    print("="*60)
    
    # Check API key for LLM
    if not os.getenv('GOOGLE_API_KEY'):
        print("⚠️  Warning: GOOGLE_API_KEY not set, LLM experiments will fail")
        print("   Run: export GOOGLE_API_KEY=your_key_here")
    
    # Phase 1: Rule-based sweep
    print("\nStarting Phase 1...")
    rule_dir = run_rule_based_sweep()
    
    if rule_dir:
        print(f"\n📁 Rule-based results: {rule_dir}")
        print("   - parameter_lookup_table.csv: All combinations")
        print("   - all_results.csv: Detailed metrics")
    
    # Phase 2: LLM experiments  
    print("\nStarting Phase 2...")
    llm_dir = run_llm_experiments()
    
    if llm_dir:
        print(f"\n📁 LLM results: {llm_dir}")
        print("   - comparison_results.csv: All conditions")
        print("   - QoL data in each sub-directory")
    
    # Summary
    print("\n" + "="*60)
    print("📈 NEXT STEPS:")
    print("="*60)
    print("1. Analyze behavior proportion curves:")
    print(f"   python analysis/analyze_behavior_curves.py {rule_dir} {llm_dir}")
    print("\n2. Compare QoL metrics:")
    print(f"   python analysis/analyze_qol_differences.py {llm_dir}")
    print("\n3. Generate visualizations:")
    print(f"   python analysis/create_professor_plots.py {rule_dir} {llm_dir}")
    print("\nRemember: Show infection rate + behavior curves + QoL together!")

if __name__ == "__main__":
    main()