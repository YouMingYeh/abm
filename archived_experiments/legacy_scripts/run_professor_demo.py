#!/usr/bin/env python3
"""
Professor Demo Script - Quick Ablation Study Demonstration
Shows the difference between Traditional ABM, LLM without reflection, and LLM with reflection
"""

import os
import sys
import subprocess
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from pathlib import Path
import json
import time

# Set style for publication-quality figures
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

def print_header():
    """Print demo header"""
    print("=" * 80)
    print("🔬 ABM ABLATION STUDY DEMONSTRATION")
    print("Comparing Traditional vs LLM-based Agent Decision Making")
    print("=" * 80)
    print()
    print("This demo will show three conditions:")
    print("1. 📊 Traditional ABM (Rule-based)")
    print("   - Fixed behavioral rules based on infection thresholds")
    print("   - No memory, no learning")
    print()
    print("2. 🧠 LLM without Reflection")
    print("   - Language-based decisions using agent memories")
    print("   - No daily reflection/introspection")
    print()
    print("3. 🤔 LLM with Reflection")
    print("   - Full model with memory and daily reflection")
    print("   - Agents reflect on their experiences")
    print()
    print("=" * 80)

def run_quick_demo(num_runs=3, num_days=7, sample_rate=0.1):
    """Run a quick ablation demonstration"""
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"professor_demo_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"\n📁 Output directory: {output_dir}")
    print(f"⚙️  Configuration: {num_runs} runs × {num_days} days × 3 conditions")
    print(f"💡 Sample rate for LLM: {sample_rate:.0%} of agents")
    print()
    
    conditions = [
        ("rule_based", "Traditional ABM"),
        ("llm_no_reflection", "LLM without Reflection"),
        ("llm_with_reflection", "LLM with Reflection")
    ]
    
    all_results = {}
    
    # Run each condition
    for condition_id, condition_name in conditions:
        print(f"\n{'='*60}")
        print(f"🚀 Running: {condition_name}")
        print(f"{'='*60}")
        
        condition_results = []
        
        for run_id in range(num_runs):
            print(f"  Run {run_id + 1}/{num_runs}...", end="", flush=True)
            
            # Prepare output directory
            run_output_dir = os.path.join(output_dir, f"{condition_id}_run_{run_id}")
            
            # Construct command
            cmd = [
                sys.executable, "main.py",
                "--ablation-mode", condition_id,
                "--hours", str(num_days * 24),
                "--seed", str(42 + run_id),
                "--output-dir", run_output_dir,
                "--sample-rate", str(sample_rate),
                "--experiment", "informational"  # Use informational as baseline
            ]
            
            # Run simulation
            start_time = time.time()
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
                duration = time.time() - start_time
                
                if result.returncode == 0:
                    # Extract metrics
                    metrics = extract_metrics(run_output_dir)
                    metrics['duration'] = duration
                    condition_results.append(metrics)
                    print(f" ✅ ({duration:.1f}s)")
                else:
                    print(f" ❌ (failed)")
                    print(f"     Error: {result.stderr[:200]}")
            except subprocess.TimeoutExpired:
                print(f" ❌ (timeout)")
            except Exception as e:
                print(f" ❌ ({str(e)[:50]})")
        
        all_results[condition_id] = condition_results
        
        # Print condition summary
        if condition_results:
            df = pd.DataFrame(condition_results)
            print(f"\n  📊 {condition_name} Summary:")
            print(f"     Attack rate: {df['attack_rate'].mean():.1%} ± {df['attack_rate'].std():.1%}")
            print(f"     Peak infected: {df['peak_infected'].mean():.1f} ± {df['peak_infected'].std():.1f}")
            print(f"     Avg go-out rate: {df['avg_go_out_rate'].mean():.1%} ± {df['avg_go_out_rate'].std():.1%}")
            print(f"     Avg mask rate: {df['avg_mask_rate'].mean():.1%} ± {df['avg_mask_rate'].std():.1%}")
    
    return all_results, output_dir

def extract_metrics(output_dir):
    """Extract key metrics from simulation output"""
    metrics = {}
    
    # Extract epidemic summary
    summary_file = os.path.join(output_dir, "epidemic_summary.csv")
    if os.path.exists(summary_file):
        try:
            df = pd.read_csv(summary_file)
            if len(df) > 0:
                metrics['attack_rate'] = df.iloc[0]['attack_rate']
                metrics['peak_infected'] = df.iloc[0]['peak_infected']
                metrics['peak_day'] = df.iloc[0]['peak_day']
        except:
            pass
    
    # Extract behavior metrics
    behavior_file = os.path.join(output_dir, "daily_behavior_metrics.csv")
    if os.path.exists(behavior_file):
        try:
            df = pd.read_csv(behavior_file)
            if len(df) > 0:
                metrics['avg_go_out_rate'] = df['go_out_rate'].mean()
                metrics['avg_mask_rate'] = df['mask_wearing_rate'].mean()
                metrics['behavior_volatility'] = df['go_out_rate'].std()
        except:
            pass
    
    # Extract QoL metrics
    qol_file = os.path.join(output_dir, "quality_of_life_summary.csv")
    if os.path.exists(qol_file):
        try:
            df = pd.read_csv(qol_file)
            if len(df) > 0:
                metrics['qol_total'] = df.iloc[0]['recent_total_avg']
        except:
            pass
    
    # Fill missing values with defaults
    for key in ['attack_rate', 'peak_infected', 'avg_go_out_rate', 'avg_mask_rate']:
        if key not in metrics:
            metrics[key] = 0
    
    return metrics

def create_comparison_plots(all_results, output_dir):
    """Create visualization comparing the three conditions"""
    
    print("\n📊 Creating comparison visualizations...")
    
    # Prepare data for plotting
    plot_data = []
    for condition, results in all_results.items():
        for result in results:
            result['condition'] = condition
            plot_data.append(result)
    
    if not plot_data:
        print("  ⚠️  No data to plot")
        return
    
    df = pd.DataFrame(plot_data)
    
    # Create figure with subplots
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    
    # Define condition labels
    condition_labels = {
        'rule_based': 'Traditional\nABM',
        'llm_no_reflection': 'LLM\n(No Reflection)',
        'llm_with_reflection': 'LLM\n(With Reflection)'
    }
    
    # Define metrics to plot
    metrics = [
        ('attack_rate', 'Attack Rate (%)', 100),
        ('peak_infected', 'Peak Infected', 1),
        ('avg_go_out_rate', 'Avg Go-Out Rate (%)', 100),
        ('avg_mask_rate', 'Avg Mask Rate (%)', 100),
        ('behavior_volatility', 'Behavior Volatility', 1),
        ('qol_total', 'Quality of Life', 1)
    ]
    
    # Create box plots
    for idx, (metric, label, scale) in enumerate(metrics):
        ax = axes[idx // 3, idx % 3]
        
        if metric in df.columns:
            # Prepare data for each condition
            data_to_plot = []
            labels_to_plot = []
            
            for condition in ['rule_based', 'llm_no_reflection', 'llm_with_reflection']:
                if condition in df['condition'].values:
                    data = df[df['condition'] == condition][metric].dropna() * scale
                    if len(data) > 0:
                        data_to_plot.append(data)
                        labels_to_plot.append(condition_labels[condition])
            
            if data_to_plot:
                bp = ax.boxplot(data_to_plot, labels=labels_to_plot, patch_artist=True)
                
                # Color the boxes
                colors = ['lightcoral', 'lightskyblue', 'lightgreen']
                for patch, color in zip(bp['boxes'], colors[:len(bp['boxes'])]):
                    patch.set_facecolor(color)
                
                ax.set_ylabel(label)
                ax.grid(True, alpha=0.3)
                
                # Add significance markers if differences are large
                if len(data_to_plot) == 3:
                    means = [d.mean() for d in data_to_plot]
                    if max(means) - min(means) > 0.1 * max(means):  # >10% difference
                        ax.text(0.5, 0.95, '***', transform=ax.transAxes, 
                               ha='center', fontsize=12, color='red')
    
    plt.suptitle('Ablation Study: Traditional ABM vs LLM-based Decision Making', 
                fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    # Save figure
    plot_file = os.path.join(output_dir, "ablation_comparison.png")
    plt.savefig(plot_file, dpi=150, bbox_inches='tight')
    print(f"  ✅ Saved to: {plot_file}")
    plt.close()

def generate_summary_report(all_results, output_dir):
    """Generate a concise summary report"""
    
    print("\n📝 Generating summary report...")
    
    report_file = os.path.join(output_dir, "professor_demo_summary.txt")
    
    with open(report_file, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("ABLATION STUDY SUMMARY REPORT\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n\n")
        
        f.write("EXPERIMENT SETUP\n")
        f.write("-" * 40 + "\n")
        f.write("• Controlled Variables:\n")
        f.write("  - Grid: 25×25, Agents: 100, Homes: 20\n")
        f.write("  - Initial infected: 3, Initial exposed: 5\n")
        f.write("  - Transmission rate: 0.20\n")
        f.write("  - Policy style: Informational\n\n")
        
        f.write("• Independent Variable (Manipulated):\n")
        f.write("  - Decision mechanism:\n")
        f.write("    1. Traditional ABM (rule-based)\n")
        f.write("    2. LLM without reflection\n")
        f.write("    3. LLM with reflection\n\n")
        
        f.write("• Dependent Variables (Measured):\n")
        f.write("  - Attack rate, Peak infections\n")
        f.write("  - Behavioral patterns (go-out, mask)\n")
        f.write("  - Behavioral volatility\n")
        f.write("  - Quality of life\n\n")
        
        f.write("=" * 80 + "\n")
        f.write("RESULTS SUMMARY\n")
        f.write("-" * 40 + "\n\n")
        
        # Calculate statistics for each condition
        for condition_id, condition_name in [
            ("rule_based", "Traditional ABM"),
            ("llm_no_reflection", "LLM without Reflection"),
            ("llm_with_reflection", "LLM with Reflection")
        ]:
            if condition_id in all_results and all_results[condition_id]:
                df = pd.DataFrame(all_results[condition_id])
                
                f.write(f"{condition_name}:\n")
                f.write(f"  Attack rate:      {df['attack_rate'].mean():.1%} ± {df['attack_rate'].std():.1%}\n")
                f.write(f"  Peak infected:    {df['peak_infected'].mean():.1f} ± {df['peak_infected'].std():.1f}\n")
                f.write(f"  Go-out rate:      {df['avg_go_out_rate'].mean():.1%} ± {df['avg_go_out_rate'].std():.1%}\n")
                f.write(f"  Mask rate:        {df['avg_mask_rate'].mean():.1%} ± {df['avg_mask_rate'].std():.1%}\n")
                
                if 'behavior_volatility' in df.columns:
                    f.write(f"  Volatility:       {df['behavior_volatility'].mean():.3f} ± {df['behavior_volatility'].std():.3f}\n")
                f.write("\n")
        
        f.write("=" * 80 + "\n")
        f.write("KEY FINDINGS\n")
        f.write("-" * 40 + "\n\n")
        
        # Analyze differences
        if all(k in all_results for k in ['rule_based', 'llm_with_reflection']):
            rule_df = pd.DataFrame(all_results['rule_based'])
            llm_df = pd.DataFrame(all_results['llm_with_reflection'])
            
            if len(rule_df) > 0 and len(llm_df) > 0:
                attack_diff = (llm_df['attack_rate'].mean() - rule_df['attack_rate'].mean()) * 100
                behavior_diff = (llm_df['avg_go_out_rate'].mean() - rule_df['avg_go_out_rate'].mean()) * 100
                
                f.write("Comparing Traditional ABM vs Full LLM Model:\n")
                f.write(f"• Attack rate difference: {attack_diff:+.1f} percentage points\n")
                f.write(f"• Go-out rate difference: {behavior_diff:+.1f} percentage points\n")
                
                if attack_diff < 0:
                    f.write("• LLM model shows BETTER epidemic control\n")
                else:
                    f.write("• Traditional model shows better epidemic control\n")
                
                if 'behavior_volatility' in rule_df.columns and 'behavior_volatility' in llm_df.columns:
                    vol_ratio = llm_df['behavior_volatility'].mean() / rule_df['behavior_volatility'].mean()
                    f.write(f"• Behavior volatility ratio (LLM/Traditional): {vol_ratio:.2f}x\n")
        
        f.write("\n" + "=" * 80 + "\n")
    
    print(f"  ✅ Report saved to: {report_file}")
    
    # Also print key findings to console
    print("\n🎯 KEY FINDINGS:")
    print("-" * 40)
    
    if all(k in all_results for k in ['rule_based', 'llm_with_reflection']):
        rule_df = pd.DataFrame(all_results['rule_based'])
        llm_df = pd.DataFrame(all_results['llm_with_reflection'])
        
        if len(rule_df) > 0 and len(llm_df) > 0:
            print(f"Attack rate: Traditional {rule_df['attack_rate'].mean():.1%} vs LLM {llm_df['attack_rate'].mean():.1%}")
            print(f"Go-out rate: Traditional {rule_df['avg_go_out_rate'].mean():.1%} vs LLM {llm_df['avg_go_out_rate'].mean():.1%}")
            print(f"Mask rate: Traditional {rule_df['avg_mask_rate'].mean():.1%} vs LLM {llm_df['avg_mask_rate'].mean():.1%}")

def main():
    """Main demo function"""
    
    # Check for API key
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key or api_key == 'YOUR_API_KEY_HERE':
        print("⚠️  Warning: No Google API key found.")
        print("   LLM conditions will fail without API key.")
        print("   Set GOOGLE_API_KEY environment variable to enable LLM conditions.")
        response = input("\nRun demo with rule-based only? (y/n): ")
        if response.lower() != 'y':
            return
    
    # Print header
    print_header()
    
    # Ask for demo configuration
    print("\nDemo Configuration:")
    print("1. Quick demo (3 runs × 7 days) - ~5 minutes")
    print("2. Standard demo (5 runs × 14 days) - ~15 minutes")
    print("3. Full demo (10 runs × 30 days) - ~60 minutes")
    
    choice = input("\nSelect option (1-3, default=1): ").strip() or "1"
    
    if choice == "1":
        num_runs, num_days = 3, 7
    elif choice == "2":
        num_runs, num_days = 5, 14
    elif choice == "3":
        num_runs, num_days = 10, 30
    else:
        print("Invalid choice, using quick demo")
        num_runs, num_days = 3, 7
    
    print(f"\n🚀 Starting demo with {num_runs} runs × {num_days} days...")
    input("Press Enter to begin...")
    
    # Run the demo
    start_time = time.time()
    all_results, output_dir = run_quick_demo(num_runs, num_days, sample_rate=0.1)
    
    # Create visualizations
    create_comparison_plots(all_results, output_dir)
    
    # Generate report
    generate_summary_report(all_results, output_dir)
    
    # Final summary
    total_time = time.time() - start_time
    print("\n" + "=" * 80)
    print("✅ DEMO COMPLETE!")
    print(f"   Total time: {total_time/60:.1f} minutes")
    print(f"   Results saved to: {output_dir}/")
    print(f"   View plots: {output_dir}/ablation_comparison.png")
    print(f"   Read report: {output_dir}/professor_demo_summary.txt")
    print("=" * 80)

if __name__ == "__main__":
    main()