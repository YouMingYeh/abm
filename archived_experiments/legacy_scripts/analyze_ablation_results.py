#!/usr/bin/env python3
"""
Ablation Study Analysis Script
Analyzes results from ablation experiment comparing three conditions:
1. Rule-based (traditional ABM)
2. LLM without reflection
3. LLM with reflection
"""

import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from pathlib import Path
import argparse
import json
from datetime import datetime

# Set style for publication-quality figures
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

def load_ablation_data(data_dir: str):
    """Load ablation experiment results"""
    
    # Load raw results
    raw_results_file = os.path.join(data_dir, "ablation_raw_results.csv")
    if not os.path.exists(raw_results_file):
        print(f"❌ Could not find raw results file: {raw_results_file}")
        return None
    
    df = pd.read_csv(raw_results_file)
    
    # Load experiment configuration
    config_file = os.path.join(data_dir, "experiment_config.json")
    config = {}
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            config = json.load(f)
    
    return df, config

def perform_statistical_tests(df):
    """Perform statistical tests between conditions"""
    
    results = {}
    conditions = df['condition'].unique()
    
    # Key metrics to test
    metrics = [
        'attack_rate',
        'peak_infected',
        'peak_day',
        'avg_go_out_rate',
        'avg_mask_rate',
        'qol_total',
        'go_out_volatility',
        'mask_volatility'
    ]
    
    for metric in metrics:
        if metric not in df.columns:
            continue
            
        # Remove NaN values
        metric_data = {}
        for condition in conditions:
            data = df[df['condition'] == condition][metric].dropna()
            if len(data) > 0:
                metric_data[condition] = data
        
        if len(metric_data) < 2:
            continue
        
        # Perform ANOVA if we have all three conditions
        if len(metric_data) == 3:
            f_stat, p_value = stats.f_oneway(*metric_data.values())
            results[f"{metric}_anova"] = {
                'f_statistic': f_stat,
                'p_value': p_value,
                'significant': p_value < 0.05
            }
        
        # Perform pairwise t-tests
        condition_pairs = [
            ('rule_based', 'llm_no_reflection'),
            ('llm_no_reflection', 'llm_with_reflection'),
            ('rule_based', 'llm_with_reflection')
        ]
        
        for cond1, cond2 in condition_pairs:
            if cond1 in metric_data and cond2 in metric_data:
                t_stat, p_value = stats.ttest_ind(metric_data[cond1], metric_data[cond2])
                results[f"{metric}_{cond1}_vs_{cond2}"] = {
                    't_statistic': t_stat,
                    'p_value': p_value,
                    'significant': p_value < 0.05,
                    'mean_diff': metric_data[cond1].mean() - metric_data[cond2].mean()
                }
    
    return results

def create_comparison_plots(df, output_dir):
    """Create comprehensive comparison visualizations"""
    
    # Create output directory for plots
    plots_dir = os.path.join(output_dir, "ablation_plots")
    os.makedirs(plots_dir, exist_ok=True)
    
    # 1. Box plots for key metrics
    fig, axes = plt.subplots(2, 4, figsize=(16, 8))
    metrics = [
        ('attack_rate', 'Attack Rate', '%'),
        ('peak_infected', 'Peak Infected', 'count'),
        ('avg_go_out_rate', 'Avg Go-Out Rate', '%'),
        ('avg_mask_rate', 'Avg Mask Rate', '%'),
        ('qol_total', 'Quality of Life', 'score'),
        ('go_out_volatility', 'Go-Out Volatility', 'std'),
        ('mask_volatility', 'Mask Volatility', 'std'),
        ('peak_day', 'Peak Day', 'day')
    ]
    
    for idx, (metric, label, unit) in enumerate(metrics):
        ax = axes[idx // 4, idx % 4]
        if metric in df.columns:
            data_to_plot = []
            labels_to_plot = []
            
            for condition in ['rule_based', 'llm_no_reflection', 'llm_with_reflection']:
                condition_data = df[df['condition'] == condition][metric].dropna()
                if len(condition_data) > 0:
                    data_to_plot.append(condition_data)
                    # Shorten labels for better display
                    label_map = {
                        'rule_based': 'Rule-Based',
                        'llm_no_reflection': 'LLM-NoRef',
                        'llm_with_reflection': 'LLM+Ref'
                    }
                    labels_to_plot.append(label_map[condition])
            
            if data_to_plot:
                bp = ax.boxplot(data_to_plot, labels=labels_to_plot, patch_artist=True)
                
                # Color boxes
                colors = ['lightcoral', 'lightskyblue', 'lightgreen']
                for patch, color in zip(bp['boxes'], colors[:len(bp['boxes'])]):
                    patch.set_facecolor(color)
                
                ax.set_ylabel(f'{label} ({unit})')
                ax.set_title(label)
                ax.grid(True, alpha=0.3)
    
    plt.suptitle('Ablation Study: Comparison of Decision-Making Approaches', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, 'ablation_boxplots.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. Time series comparison (if individual run data available)
    create_time_series_comparison(df, output_dir, plots_dir)
    
    # 3. Statistical significance heatmap
    create_significance_heatmap(df, plots_dir)
    
    # 4. Behavioral coherence analysis
    create_behavioral_coherence_plot(df, plots_dir)
    
    print(f"📊 Plots saved to: {plots_dir}")

def create_time_series_comparison(df, data_dir, plots_dir):
    """Create time series comparison if individual run data is available"""
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    conditions_data = {}
    condition_map = {
        'rule_based': 'Rule-Based',
        'llm_no_reflection': 'LLM-NoRef',
        'llm_with_reflection': 'LLM+Ref'
    }
    
    for condition in ['rule_based', 'llm_no_reflection', 'llm_with_reflection']:
        condition_runs = df[df['condition'] == condition]
        
        all_epidemics = []
        all_behaviors = []
        
        for _, run in condition_runs.iterrows():
            run_dir = os.path.join(data_dir, f"{condition}_run_{run['run_id']}")
            
            # Load epidemic dynamics
            epidemic_file = os.path.join(run_dir, "epidemic_dynamics.csv")
            if os.path.exists(epidemic_file):
                epi_df = pd.read_csv(epidemic_file)
                all_epidemics.append(epi_df)
            
            # Load behavior metrics
            behavior_file = os.path.join(run_dir, "daily_behavior_metrics.csv")
            if os.path.exists(behavior_file):
                beh_df = pd.read_csv(behavior_file)
                all_behaviors.append(beh_df)
        
        conditions_data[condition] = {
            'epidemics': all_epidemics,
            'behaviors': all_behaviors
        }
    
    # Plot epidemic curves
    ax = axes[0, 0]
    for condition, data in conditions_data.items():
        if data['epidemics']:
            # Calculate mean and std across runs
            days = data['epidemics'][0]['day'].values
            infected_runs = np.array([df['infected'].values for df in data['epidemics']])
            mean_infected = infected_runs.mean(axis=0)
            std_infected = infected_runs.std(axis=0)
            
            label = condition_map[condition]
            ax.plot(days, mean_infected, label=label, linewidth=2)
            ax.fill_between(days, mean_infected - std_infected, mean_infected + std_infected, alpha=0.2)
    
    ax.set_xlabel('Day')
    ax.set_ylabel('Infected Count')
    ax.set_title('Epidemic Curves')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot go-out rates
    ax = axes[0, 1]
    for condition, data in conditions_data.items():
        if data['behaviors']:
            days = data['behaviors'][0]['day'].values
            go_out_runs = np.array([df['go_out_rate'].values for df in data['behaviors']])
            mean_go_out = go_out_runs.mean(axis=0)
            std_go_out = go_out_runs.std(axis=0)
            
            label = condition_map[condition]
            ax.plot(days, mean_go_out, label=label, linewidth=2)
            ax.fill_between(days, mean_go_out - std_go_out, mean_go_out + std_go_out, alpha=0.2)
    
    ax.set_xlabel('Day')
    ax.set_ylabel('Go-Out Rate')
    ax.set_title('Daily Go-Out Rates')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot mask-wearing rates
    ax = axes[1, 0]
    for condition, data in conditions_data.items():
        if data['behaviors']:
            days = data['behaviors'][0]['day'].values
            mask_runs = np.array([df['mask_wearing_rate'].values for df in data['behaviors']])
            mean_mask = mask_runs.mean(axis=0)
            std_mask = mask_runs.std(axis=0)
            
            label = condition_map[condition]
            ax.plot(days, mean_mask, label=label, linewidth=2)
            ax.fill_between(days, mean_mask - std_mask, mean_mask + std_mask, alpha=0.2)
    
    ax.set_xlabel('Day')
    ax.set_ylabel('Mask-Wearing Rate')
    ax.set_title('Daily Mask-Wearing Rates')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot R0 over time (if available)
    ax = axes[1, 1]
    for condition, data in conditions_data.items():
        if data['epidemics'] and 'R0' in data['epidemics'][0].columns:
            days = data['epidemics'][0]['day'].values
            r0_runs = np.array([df['R0'].values for df in data['epidemics']])
            mean_r0 = r0_runs.mean(axis=0)
            std_r0 = r0_runs.std(axis=0)
            
            label = condition_map[condition]
            ax.plot(days, mean_r0, label=label, linewidth=2)
            ax.fill_between(days, mean_r0 - std_r0, mean_r0 + std_r0, alpha=0.2)
    
    ax.set_xlabel('Day')
    ax.set_ylabel('R0')
    ax.set_title('Effective Reproduction Number')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.axhline(y=1, color='red', linestyle='--', alpha=0.5)
    
    plt.suptitle('Time Series Comparison Across Conditions', fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, 'ablation_timeseries.png'), dpi=300, bbox_inches='tight')
    plt.close()

def create_significance_heatmap(df, plots_dir):
    """Create heatmap of statistical significance between conditions"""
    
    stat_results = perform_statistical_tests(df)
    
    # Extract p-values for pairwise comparisons
    metrics = ['attack_rate', 'avg_go_out_rate', 'avg_mask_rate', 'qol_total']
    conditions = ['rule_based', 'llm_no_reflection', 'llm_with_reflection']
    
    # Create p-value matrix
    p_matrix = np.ones((len(metrics), 3))  # 3 pairwise comparisons
    comparison_labels = [
        'Rule vs NoRef',
        'NoRef vs Ref',
        'Rule vs Ref'
    ]
    
    for i, metric in enumerate(metrics):
        comparisons = [
            f"{metric}_rule_based_vs_llm_no_reflection",
            f"{metric}_llm_no_reflection_vs_llm_with_reflection",
            f"{metric}_rule_based_vs_llm_with_reflection"
        ]
        
        for j, comp in enumerate(comparisons):
            if comp in stat_results:
                p_matrix[i, j] = stat_results[comp]['p_value']
    
    # Create heatmap
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # Use diverging colormap centered at 0.05
    mask = p_matrix > 0.05  # Mask non-significant values
    
    im = ax.imshow(p_matrix, cmap='RdYlGn_r', vmin=0, vmax=0.1, aspect='auto')
    
    # Add text annotations
    for i in range(len(metrics)):
        for j in range(3):
            text = ax.text(j, i, f'{p_matrix[i, j]:.3f}',
                          ha="center", va="center",
                          color="white" if p_matrix[i, j] < 0.05 else "black",
                          fontweight='bold' if p_matrix[i, j] < 0.05 else 'normal')
    
    ax.set_xticks(np.arange(3))
    ax.set_yticks(np.arange(len(metrics)))
    ax.set_xticklabels(comparison_labels)
    ax.set_yticklabels([m.replace('_', ' ').title() for m in metrics])
    
    plt.colorbar(im, ax=ax, label='p-value')
    plt.title('Statistical Significance of Pairwise Comparisons\n(Green = p < 0.05)', fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, 'ablation_significance.png'), dpi=300, bbox_inches='tight')
    plt.close()

def create_behavioral_coherence_plot(df, plots_dir):
    """Analyze behavioral coherence across conditions"""
    
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    conditions = ['rule_based', 'llm_no_reflection', 'llm_with_reflection']
    condition_labels = ['Rule-Based', 'LLM-NoRef', 'LLM+Ref']
    
    for idx, (condition, label) in enumerate(zip(conditions, condition_labels)):
        ax = axes[idx]
        
        condition_data = df[df['condition'] == condition]
        
        if 'go_out_volatility' in condition_data.columns and 'mask_volatility' in condition_data.columns:
            go_out_vol = condition_data['go_out_volatility'].dropna()
            mask_vol = condition_data['mask_volatility'].dropna()
            
            if len(go_out_vol) > 0 and len(mask_vol) > 0:
                ax.scatter(go_out_vol, mask_vol, alpha=0.6, s=100)
                
                # Add mean point
                ax.scatter(go_out_vol.mean(), mask_vol.mean(), 
                          color='red', s=200, marker='*', 
                          label=f'Mean', edgecolor='black', linewidth=2)
                
                # Add correlation if meaningful
                if len(go_out_vol) > 2:
                    corr = np.corrcoef(go_out_vol, mask_vol)[0, 1]
                    ax.text(0.05, 0.95, f'Corr: {corr:.2f}', 
                           transform=ax.transAxes, fontsize=10,
                           bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        ax.set_xlabel('Go-Out Volatility')
        ax.set_ylabel('Mask Volatility')
        ax.set_title(f'{label}')
        ax.grid(True, alpha=0.3)
        ax.legend()
    
    plt.suptitle('Behavioral Coherence Analysis\n(Lower volatility = More coherent behavior)', 
                fontsize=12, fontweight='bold')
    plt.tight_layout()
    plt.savefig(os.path.join(plots_dir, 'ablation_coherence.png'), dpi=300, bbox_inches='tight')
    plt.close()

def generate_summary_report(df, stat_results, output_dir):
    """Generate comprehensive text report"""
    
    report_path = os.path.join(output_dir, 'ablation_analysis_report.txt')
    
    with open(report_path, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("ABLATION STUDY ANALYSIS REPORT\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n\n")
        
        # Summary statistics by condition
        f.write("SUMMARY STATISTICS BY CONDITION\n")
        f.write("-" * 40 + "\n\n")
        
        conditions = df['condition'].unique()
        metrics = ['attack_rate', 'peak_infected', 'avg_go_out_rate', 'avg_mask_rate', 'qol_total']
        
        for condition in conditions:
            f.write(f"\n{condition.upper()}:\n")
            condition_data = df[df['condition'] == condition]
            
            for metric in metrics:
                if metric in condition_data.columns:
                    values = condition_data[metric].dropna()
                    if len(values) > 0:
                        f.write(f"  {metric:20s}: {values.mean():8.3f} ± {values.std():6.3f}\n")
        
        # Statistical test results
        f.write("\n" + "=" * 80 + "\n")
        f.write("STATISTICAL SIGNIFICANCE TESTS\n")
        f.write("-" * 40 + "\n\n")
        
        # ANOVA results
        f.write("ANOVA Results (across all three conditions):\n")
        for key, value in stat_results.items():
            if 'anova' in key:
                metric = key.replace('_anova', '')
                sig = "***" if value['significant'] else ""
                f.write(f"  {metric:20s}: F={value['f_statistic']:6.3f}, p={value['p_value']:6.4f} {sig}\n")
        
        # Pairwise comparisons
        f.write("\nPairwise T-Test Results:\n")
        comparisons = [
            ('rule_based', 'llm_no_reflection', 'Rule-Based vs LLM-NoRef'),
            ('llm_no_reflection', 'llm_with_reflection', 'LLM-NoRef vs LLM+Ref'),
            ('rule_based', 'llm_with_reflection', 'Rule-Based vs LLM+Ref')
        ]
        
        for cond1, cond2, label in comparisons:
            f.write(f"\n  {label}:\n")
            for key, value in stat_results.items():
                if f"{cond1}_vs_{cond2}" in key and 'anova' not in key:
                    metric = key.split('_')[0]
                    sig = "***" if value['significant'] else ""
                    f.write(f"    {metric:18s}: Δ={value['mean_diff']:7.3f}, p={value['p_value']:6.4f} {sig}\n")
        
        # Key findings
        f.write("\n" + "=" * 80 + "\n")
        f.write("KEY FINDINGS\n")
        f.write("-" * 40 + "\n\n")
        
        # Find significant differences
        significant_findings = []
        for key, value in stat_results.items():
            if value.get('significant', False) and 'vs' in key:
                parts = key.split('_')
                metric = parts[0]
                comparison = '_'.join(parts[1:])
                significant_findings.append((metric, comparison, value['mean_diff']))
        
        if significant_findings:
            f.write("Statistically significant differences (p < 0.05):\n")
            for metric, comparison, diff in significant_findings:
                f.write(f"  • {metric} in {comparison}: Δ = {diff:.3f}\n")
        else:
            f.write("No statistically significant differences found.\n")
        
        f.write("\n" + "=" * 80 + "\n")
    
    print(f"📝 Analysis report saved to: {report_path}")

def main():
    parser = argparse.ArgumentParser(description='Analyze ablation study results')
    parser.add_argument('--data-dir', type=str, required=True,
                       help='Directory containing ablation experiment results')
    parser.add_argument('--no-plots', action='store_true',
                       help='Skip generating plots')
    
    args = parser.parse_args()
    
    # Validate data directory
    if not os.path.exists(args.data_dir):
        print(f"❌ Data directory not found: {args.data_dir}")
        return 1
    
    print(f"📊 Analyzing ablation results from: {args.data_dir}")
    
    # Load data
    result = load_ablation_data(args.data_dir)
    if result is None:
        return 1
    
    df, config = result
    
    print(f"✅ Loaded {len(df)} runs across {df['condition'].nunique()} conditions")
    
    # Perform statistical analysis
    print("\n🔬 Performing statistical tests...")
    stat_results = perform_statistical_tests(df)
    
    # Generate plots
    if not args.no_plots:
        print("\n📈 Creating visualizations...")
        create_comparison_plots(df, args.data_dir)
    
    # Generate summary report
    print("\n📝 Generating summary report...")
    generate_summary_report(df, stat_results, args.data_dir)
    
    print("\n✅ Analysis complete!")
    
    # Print key findings to console
    print("\n" + "=" * 60)
    print("KEY FINDINGS:")
    print("-" * 60)
    
    # Summarize main differences
    conditions = ['rule_based', 'llm_no_reflection', 'llm_with_reflection']
    for metric in ['attack_rate', 'avg_go_out_rate', 'qol_total']:
        if metric in df.columns:
            print(f"\n{metric.replace('_', ' ').title()}:")
            for condition in conditions:
                values = df[df['condition'] == condition][metric].dropna()
                if len(values) > 0:
                    print(f"  {condition:20s}: {values.mean():.3f} ± {values.std():.3f}")

if __name__ == "__main__":
    main()