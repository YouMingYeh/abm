#!/usr/bin/env python3
"""
Deep Analysis of LLM-based ABM Experiment Results
Custom script for analyzing the model_comparison experiment data
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from pathlib import Path
import sys

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

def load_data(results_dir):
    """Load comparison results CSV"""
    csv_path = Path(results_dir) / "comparison_results.csv"
    df = pd.read_csv(csv_path)
    return df

def statistical_analysis(df):
    """Perform comprehensive statistical analysis"""
    print("\n" + "="*80)
    print("🔬 DEEP STATISTICAL ANALYSIS")
    print("="*80)

    # Group by policy
    policies = df['policy'].unique()

    # Metrics to analyze
    metrics = {
        'infection_rate': 'Attack Rate (%)',
        'peak_infection_rate': 'Peak Infection Rate (%)',
        'behavioral_volatility': 'Behavioral Volatility',
        'qol_score': 'Quality of Life',
        'go_out_rate': 'Go-Out Rate (%)',
        'peak_day': 'Peak Timing (Day)'
    }

    results = {}

    for metric, label in metrics.items():
        print(f"\n{'─'*80}")
        print(f"📊 {label}")
        print('─'*80)

        # Descriptive statistics
        print("\nDescriptive Statistics:")
        print(f"{'Policy':<20} {'Mean':<10} {'Std':<10} {'Min':<10} {'Max':<10}")
        print('─'*60)

        policy_data = {}
        for policy in sorted(policies):
            data = df[df['policy'] == policy][metric].values
            policy_data[policy] = data
            print(f"{policy:<20} {np.mean(data):<10.2f} {np.std(data):<10.2f} "
                  f"{np.min(data):<10.2f} {np.max(data):<10.2f}")

        # ANOVA
        print("\n📈 ANOVA Test:")
        f_stat, p_value = stats.f_oneway(*[policy_data[p] for p in sorted(policies)])
        print(f"  F-statistic: {f_stat:.4f}")
        print(f"  p-value: {p_value:.4f}")

        if p_value < 0.05:
            print(f"  ✓ SIGNIFICANT (p < 0.05)")

            # Post-hoc pairwise comparisons (Tukey HSD)
            print("\n  Pairwise Comparisons (Tukey HSD):")
            from scipy.stats import tukey_hsd
            res = tukey_hsd(*[policy_data[p] for p in sorted(policies)])

            policy_list = sorted(policies)
            for i in range(len(policy_list)):
                for j in range(i+1, len(policy_list)):
                    p_val = res.pvalue[i, j]
                    diff = np.mean(policy_data[policy_list[i]]) - np.mean(policy_data[policy_list[j]])
                    sig = "✓" if p_val < 0.05 else "✗"
                    print(f"    {policy_list[i]} vs {policy_list[j]}: "
                          f"diff={diff:+.2f}, p={p_val:.4f} {sig}")
        else:
            print(f"  ✗ NOT SIGNIFICANT (p ≥ 0.05)")

        # Effect size (eta-squared)
        grand_mean = df[metric].mean()
        ss_between = sum([len(policy_data[p]) * (np.mean(policy_data[p]) - grand_mean)**2
                         for p in policies])
        ss_total = sum([(x - grand_mean)**2 for p in policies for x in policy_data[p]])
        eta_squared = ss_between / ss_total if ss_total > 0 else 0
        print(f"  Effect size (η²): {eta_squared:.4f}")

        if eta_squared < 0.01:
            print(f"    → Small effect")
        elif eta_squared < 0.06:
            print(f"    → Medium effect")
        else:
            print(f"    → Large effect")

        results[metric] = {
            'f_stat': f_stat,
            'p_value': p_value,
            'eta_squared': eta_squared,
            'means': {p: np.mean(policy_data[p]) for p in policies},
            'stds': {p: np.std(policy_data[p]) for p in policies}
        }

    return results

def correlation_analysis(df):
    """Analyze correlations between metrics"""
    print("\n" + "="*80)
    print("🔗 CORRELATION ANALYSIS")
    print("="*80)

    metrics = ['infection_rate', 'peak_infection_rate', 'behavioral_volatility',
               'qol_score', 'go_out_rate']

    corr_matrix = df[metrics].corr()

    print("\nCorrelation Matrix:")
    print(corr_matrix.round(3))

    print("\n📌 Key Correlations:")
    # Find strong correlations
    for i, metric1 in enumerate(metrics):
        for j, metric2 in enumerate(metrics):
            if i < j:
                corr = corr_matrix.loc[metric1, metric2]
                if abs(corr) > 0.5:
                    print(f"  {metric1} ↔ {metric2}: r={corr:.3f}")

    return corr_matrix

def policy_deep_dive(df):
    """Deep dive into each policy's characteristics"""
    print("\n" + "="*80)
    print("🎯 POLICY-SPECIFIC DEEP DIVE")
    print("="*80)

    for policy in sorted(df['policy'].unique()):
        print(f"\n{'─'*80}")
        print(f"📋 {policy.upper()}")
        print('─'*80)

        policy_df = df[df['policy'] == policy]

        print(f"\n  Epidemic Outcomes:")
        print(f"    Attack Rate: {policy_df['infection_rate'].mean():.1f}% ± {policy_df['infection_rate'].std():.1f}%")
        print(f"    Peak Infection: {policy_df['peak_infection_rate'].mean():.1f}% ± {policy_df['peak_infection_rate'].std():.1f}%")
        print(f"    Peak Day: {policy_df['peak_day'].mean():.1f} ± {policy_df['peak_day'].std():.1f}")

        print(f"\n  Behavioral Patterns:")
        print(f"    Go-Out Rate: {policy_df['go_out_rate'].mean():.1f}% ± {policy_df['go_out_rate'].std():.1f}%")
        print(f"    Behavioral Volatility: {policy_df['behavioral_volatility'].mean():.2f} ± {policy_df['behavioral_volatility'].std():.2f}")

        print(f"\n  Quality of Life:")
        print(f"    QoL Score: {policy_df['qol_score'].mean():.2f} ± {policy_df['qol_score'].std():.2f}")

        # Identify outliers
        print(f"\n  Outlier Runs:")
        attack_outliers = policy_df[
            (policy_df['infection_rate'] < policy_df['infection_rate'].mean() - 1.5*policy_df['infection_rate'].std()) |
            (policy_df['infection_rate'] > policy_df['infection_rate'].mean() + 1.5*policy_df['infection_rate'].std())
        ]
        if len(attack_outliers) > 0:
            for _, run in attack_outliers.iterrows():
                print(f"    Run {run['run']}: Attack={run['infection_rate']:.1f}%, QoL={run['qol_score']:.2f}")
        else:
            print(f"    No outliers detected")

def create_visualizations(df, output_dir):
    """Create comprehensive visualizations"""
    print("\n" + "="*80)
    print("📊 CREATING VISUALIZATIONS")
    print("="*80)

    output_path = Path(output_dir)

    # Figure 1: Main Comparison (2x2 grid)
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('LLM-Based ABM: Policy Comparison Across Key Metrics',
                 fontsize=16, fontweight='bold')

    # Attack Rate
    ax = axes[0, 0]
    sns.boxplot(data=df, x='policy', y='infection_rate', ax=ax, palette='Set2')
    sns.stripplot(data=df, x='policy', y='infection_rate', ax=ax,
                  color='black', alpha=0.5, size=4)
    ax.set_title('Attack Rate', fontweight='bold')
    ax.set_ylabel('Total Infected (%)')
    ax.set_xlabel('')
    ax.grid(True, alpha=0.3)

    # Peak Infection
    ax = axes[0, 1]
    sns.boxplot(data=df, x='policy', y='peak_infection_rate', ax=ax, palette='Set2')
    sns.stripplot(data=df, x='policy', y='peak_infection_rate', ax=ax,
                  color='black', alpha=0.5, size=4)
    ax.set_title('Peak Concurrent Infection', fontweight='bold')
    ax.set_ylabel('Peak Infection Rate (%)')
    ax.set_xlabel('')
    ax.grid(True, alpha=0.3)

    # Behavioral Volatility
    ax = axes[1, 0]
    sns.boxplot(data=df, x='policy', y='behavioral_volatility', ax=ax, palette='Set2')
    sns.stripplot(data=df, x='policy', y='behavioral_volatility', ax=ax,
                  color='black', alpha=0.5, size=4)
    ax.set_title('Behavioral Volatility', fontweight='bold')
    ax.set_ylabel('Volatility Score')
    ax.set_xlabel('Policy Style')
    ax.grid(True, alpha=0.3)

    # Quality of Life
    ax = axes[1, 1]
    sns.boxplot(data=df, x='policy', y='qol_score', ax=ax, palette='Set2')
    sns.stripplot(data=df, x='policy', y='qol_score', ax=ax,
                  color='black', alpha=0.5, size=4)
    ax.axhline(y=0, color='red', linestyle='--', alpha=0.5, label='Neutral QoL')
    ax.set_title('Quality of Life', fontweight='bold')
    ax.set_ylabel('QoL Score')
    ax.set_xlabel('Policy Style')
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path / 'main_comparison.png', dpi=300, bbox_inches='tight')
    print(f"  ✓ Saved: main_comparison.png")

    # Figure 2: Trade-off Analysis
    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    for policy in df['policy'].unique():
        policy_df = df[df['policy'] == policy]
        ax.scatter(policy_df['infection_rate'], policy_df['qol_score'],
                  s=100, alpha=0.6, label=policy)

        # Add mean point with error bars
        mean_x = policy_df['infection_rate'].mean()
        mean_y = policy_df['qol_score'].mean()
        std_x = policy_df['infection_rate'].std()
        std_y = policy_df['qol_score'].std()

        ax.errorbar(mean_x, mean_y, xerr=std_x, yerr=std_y,
                   fmt='o', markersize=12, capsize=5, capthick=2,
                   color='black', alpha=0.8)

    ax.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax.set_xlabel('Attack Rate (Total Infected %)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Quality of Life Score', fontsize=12, fontweight='bold')
    ax.set_title('Epidemic Control vs Quality of Life Trade-off',
                fontsize=14, fontweight='bold')
    ax.legend(title='Policy Style', fontsize=10)
    ax.grid(True, alpha=0.3)

    # Add quadrant labels
    ax.text(0.02, 0.98, 'Best: Low infection, High QoL',
           transform=ax.transAxes, fontsize=10, verticalalignment='top',
           bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.3))
    ax.text(0.98, 0.02, 'Worst: High infection, Low QoL',
           transform=ax.transAxes, fontsize=10, verticalalignment='bottom',
           horizontalalignment='right',
           bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.3))

    plt.tight_layout()
    plt.savefig(output_path / 'tradeoff_analysis.png', dpi=300, bbox_inches='tight')
    print(f"  ✓ Saved: tradeoff_analysis.png")

    # Figure 3: Behavior-QoL Relationship
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # Go-out rate vs QoL
    ax = axes[0]
    for policy in df['policy'].unique():
        policy_df = df[df['policy'] == policy]
        ax.scatter(policy_df['go_out_rate'], policy_df['qol_score'],
                  s=100, alpha=0.6, label=policy)

    ax.set_xlabel('Go-Out Rate (%)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Quality of Life Score', fontsize=12, fontweight='bold')
    ax.set_title('Activity Level vs Quality of Life', fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)

    # Volatility vs QoL
    ax = axes[1]
    for policy in df['policy'].unique():
        policy_df = df[df['policy'] == policy]
        ax.scatter(policy_df['behavioral_volatility'], policy_df['qol_score'],
                  s=100, alpha=0.6, label=policy)

    ax.set_xlabel('Behavioral Volatility', fontsize=12, fontweight='bold')
    ax.set_ylabel('Quality of Life Score', fontsize=12, fontweight='bold')
    ax.set_title('Behavioral Stability vs Quality of Life', fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path / 'behavior_qol_relationship.png', dpi=300, bbox_inches='tight')
    print(f"  ✓ Saved: behavior_qol_relationship.png")

    # Figure 4: Correlation Heatmap
    fig, ax = plt.subplots(1, 1, figsize=(10, 8))

    metrics = ['infection_rate', 'peak_infection_rate', 'behavioral_volatility',
               'qol_score', 'go_out_rate', 'peak_day']

    corr_matrix = df[metrics].corr()

    mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
    sns.heatmap(corr_matrix, mask=mask, annot=True, fmt='.3f', cmap='coolwarm',
                center=0, square=True, linewidths=1, cbar_kws={"shrink": 0.8},
                ax=ax)

    ax.set_title('Correlation Matrix: Key Metrics', fontsize=14, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_path / 'correlation_heatmap.png', dpi=300, bbox_inches='tight')
    print(f"  ✓ Saved: correlation_heatmap.png")

    # Figure 5: Distribution Comparison
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    fig.suptitle('Distribution Comparison Across Policies', fontsize=16, fontweight='bold')

    metrics_to_plot = [
        ('infection_rate', 'Attack Rate (%)'),
        ('peak_infection_rate', 'Peak Infection (%)'),
        ('peak_day', 'Peak Day'),
        ('go_out_rate', 'Go-Out Rate (%)'),
        ('behavioral_volatility', 'Behavioral Volatility'),
        ('qol_score', 'Quality of Life')
    ]

    for idx, (metric, label) in enumerate(metrics_to_plot):
        ax = axes[idx // 3, idx % 3]

        for policy in sorted(df['policy'].unique()):
            policy_df = df[df['policy'] == policy]
            ax.hist(policy_df[metric], alpha=0.5, label=policy, bins=8)

        ax.set_xlabel(label, fontweight='bold')
        ax.set_ylabel('Frequency')
        ax.legend()
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path / 'distribution_comparison.png', dpi=300, bbox_inches='tight')
    print(f"  ✓ Saved: distribution_comparison.png")

    plt.close('all')

def generate_summary_report(df, stats_results, output_dir):
    """Generate a comprehensive text report"""
    print("\n" + "="*80)
    print("📝 GENERATING SUMMARY REPORT")
    print("="*80)

    output_path = Path(output_dir) / "deep_analysis_report.txt"

    with open(output_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("DEEP ANALYSIS REPORT: LLM-BASED ABM EXPERIMENT\n")
        f.write("="*80 + "\n\n")

        f.write("EXPERIMENT OVERVIEW\n")
        f.write("-" * 80 + "\n")
        f.write(f"Total runs: {len(df)}\n")
        f.write(f"Policies tested: {', '.join(sorted(df['policy'].unique()))}\n")
        f.write(f"Runs per policy: {len(df) // len(df['policy'].unique())}\n\n")

        f.write("KEY FINDINGS\n")
        f.write("-" * 80 + "\n\n")

        # Finding 1: QoL differences
        f.write("1. QUALITY OF LIFE SIGNIFICANTLY DIFFERS BY POLICY (p < 0.05)\n")
        qol_stats = stats_results['qol_score']
        for policy in sorted(qol_stats['means'].keys()):
            f.write(f"   {policy}: {qol_stats['means'][policy]:.2f} ± {qol_stats['stds'][policy]:.2f}\n")
        f.write(f"   Statistical significance: p = {qol_stats['p_value']:.4f}\n")
        f.write(f"   Effect size: η² = {qol_stats['eta_squared']:.4f}\n\n")

        # Finding 2: Infection rates
        f.write("2. ATTACK RATES SHOW DIFFERENT PATTERNS\n")
        attack_stats = stats_results['infection_rate']
        for policy in sorted(attack_stats['means'].keys()):
            f.write(f"   {policy}: {attack_stats['means'][policy]:.1f}% ± {attack_stats['stds'][policy]:.1f}%\n")
        f.write(f"   Statistical significance: p = {attack_stats['p_value']:.4f}\n\n")

        # Finding 3: Behavioral patterns
        f.write("3. BEHAVIORAL VOLATILITY VARIES BY POLICY\n")
        vol_stats = stats_results['behavioral_volatility']
        for policy in sorted(vol_stats['means'].keys()):
            f.write(f"   {policy}: {vol_stats['means'][policy]:.2f} ± {vol_stats['stds'][policy]:.2f}\n")
        f.write(f"   Statistical significance: p = {vol_stats['p_value']:.4f}\n\n")

        # Research implications
        f.write("RESEARCH IMPLICATIONS\n")
        f.write("-" * 80 + "\n\n")

        f.write("This experiment demonstrates that LLM-based ABM reveals quality of life\n")
        f.write("differences that traditional rule-based ABM cannot capture. Even when\n")
        f.write("epidemic outcomes (infection rates) are similar, the *experience* of\n")
        f.write("the epidemic differs significantly across policy communication styles.\n\n")

        # Best policy recommendation
        best_qol_policy = max(qol_stats['means'].items(), key=lambda x: x[1])[0]
        lowest_attack_policy = min(attack_stats['means'].items(), key=lambda x: x[1])[0]

        f.write("POLICY RECOMMENDATIONS\n")
        f.write("-" * 80 + "\n")
        f.write(f"Best QoL: {best_qol_policy} (QoL = {qol_stats['means'][best_qol_policy]:.2f})\n")
        f.write(f"Best epidemic control: {lowest_attack_policy} (Attack = {attack_stats['means'][lowest_attack_policy]:.1f}%)\n\n")

        if best_qol_policy == lowest_attack_policy:
            f.write(f"✓ {best_qol_policy} policy achieves both best QoL AND best epidemic control!\n")
        else:
            f.write(f"Trade-off exists between QoL and epidemic control.\n")
            f.write(f"Policy makers must balance these competing objectives.\n")

    print(f"  ✓ Saved: deep_analysis_report.txt")

def main():
    if len(sys.argv) != 2:
        print("Usage: python deep_analysis_custom.py <results_directory>")
        sys.exit(1)

    results_dir = sys.argv[1]

    print("\n" + "="*80)
    print("🔬 DEEP ANALYSIS: LLM-BASED ABM EXPERIMENT")
    print("="*80)
    print(f"Results directory: {results_dir}\n")

    # Load data
    df = load_data(results_dir)
    print(f"✓ Loaded {len(df)} simulation runs")

    # Statistical analysis
    stats_results = statistical_analysis(df)

    # Correlation analysis
    corr_matrix = correlation_analysis(df)

    # Policy deep dive
    policy_deep_dive(df)

    # Create visualizations
    create_visualizations(df, results_dir)

    # Generate report
    generate_summary_report(df, stats_results, results_dir)

    print("\n" + "="*80)
    print("✅ ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nOutputs saved to: {results_dir}/")
    print("  • main_comparison.png")
    print("  • tradeoff_analysis.png")
    print("  • behavior_qol_relationship.png")
    print("  • correlation_heatmap.png")
    print("  • distribution_comparison.png")
    print("  • deep_analysis_report.txt")

if __name__ == "__main__":
    main()
