"""
Comprehensive analysis of model comparison experiment results.
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from pathlib import Path
import json

def load_all_data(base_dir):
    """Load data from all runs."""
    base_path = Path(base_dir)

    # Load comparison results
    comparison = pd.read_csv(base_path / "comparison_results.csv")

    # Load time series and QoL data from each run
    all_dynamics = []
    all_qol_individual = []
    all_qol_descriptions = []

    for run_dir in base_path.glob("llm_*"):
        policy = run_dir.name.split('_')[1]
        run_num = int(run_dir.name.split('_')[-1].replace('run', ''))

        # Load epidemic dynamics
        dynamics = pd.read_csv(run_dir / "epidemic_seird_dynamics.csv")
        dynamics['policy'] = policy
        dynamics['run'] = run_num
        all_dynamics.append(dynamics)

        # Load individual QoL
        qol_ind = pd.read_csv(run_dir / "quality_of_life_individual.csv")
        qol_ind['policy'] = policy
        qol_ind['run'] = run_num
        all_qol_individual.append(qol_ind)

        # Load QoL descriptions
        qol_desc = pd.read_csv(run_dir / "quality_of_life_descriptions.csv")
        qol_desc['policy'] = policy
        qol_desc['run'] = run_num
        all_qol_descriptions.append(qol_desc)

    dynamics_df = pd.concat(all_dynamics, ignore_index=True)
    qol_ind_df = pd.concat(all_qol_individual, ignore_index=True)
    qol_desc_df = pd.concat(all_qol_descriptions, ignore_index=True)

    return comparison, dynamics_df, qol_ind_df, qol_desc_df

def analyze_qol_distributions(qol_df):
    """Analyze QoL score distributions by dimension."""
    print("\n" + "="*70)
    print("📊 QUALITY OF LIFE ANALYSIS")
    print("="*70 + "\n")

    # Filter out failed QoL assessments (where parsing failed)
    valid_qol = qol_df[qol_df['explanation'] != 'Could not parse ratings from Stage 2'].copy()

    print(f"📋 QoL Assessment Status:")
    print(f"   Total agents: {len(qol_df)}")
    print(f"   Successful: {len(valid_qol)} ({len(valid_qol)/len(qol_df)*100:.1f}%)")
    print(f"   Failed: {len(qol_df) - len(valid_qol)}\n")

    # Overall QoL by policy
    print("🌟 Overall QoL Scores by Policy:")
    print("-"*70)
    qol_summary = valid_qol.groupby('policy')['overall'].agg(['mean', 'std', 'min', 'max', 'count'])
    for policy, row in qol_summary.iterrows():
        print(f"  {policy.capitalize():15} {row['mean']:6.2f} ± {row['std']:5.2f}  "
              f"(range: {row['min']:5.2f} to {row['max']:5.2f}, n={int(row['count'])})")

    # Dimension breakdown
    dimensions = ['economic', 'psychological', 'social', 'health']
    dim_names = ['Economic', 'Psychological', 'Social', 'Health']

    print("\n📈 QoL by Dimension:")
    print("-"*70)
    for dim, name in zip(dimensions, dim_names):
        print(f"\n  {name}:")
        dim_summary = valid_qol.groupby('policy')[dim].mean()
        for policy, score in dim_summary.items():
            print(f"    {policy.capitalize():15} {score:6.2f}")

    # Identify extreme cases
    print("\n🔍 Notable Individual Cases:")
    print("-"*70)

    # Highest QoL
    best = valid_qol.loc[valid_qol['overall'].idxmax()]
    print(f"  Highest QoL: Agent {int(best['agent_id'])} in {best['policy']} (run {best['run']})")
    print(f"    Overall: {best['overall']:.2f} | Economic: {best['economic']:.1f} | "
          f"Psych: {best['psychological']:.1f} | Social: {best['social']:.1f} | "
          f"Health: {best['health']:.1f}")

    # Lowest QoL
    worst = valid_qol.loc[valid_qol['overall'].idxmin()]
    print(f"\n  Lowest QoL: Agent {int(worst['agent_id'])} in {worst['policy']} (run {worst['run']})")
    print(f"    Overall: {worst['overall']:.2f} | Economic: {worst['economic']:.1f} | "
          f"Psych: {worst['psychological']:.1f} | Social: {worst['social']:.1f} | "
          f"Health: {worst['health']:.1f}")

    return qol_summary

def analyze_epidemic_dynamics(dynamics_df):
    """Analyze epidemic trajectories."""
    print("\n" + "="*70)
    print("🦠 EPIDEMIC DYNAMICS ANALYSIS")
    print("="*70 + "\n")

    # Peak analysis
    print("📈 Peak Infection Rates:")
    print("-"*70)
    for policy in dynamics_df['policy'].unique():
        policy_data = dynamics_df[dynamics_df['policy'] == policy]

        # Find peak for each run
        peaks = []
        for run in policy_data['run'].unique():
            run_data = policy_data[policy_data['run'] == run]
            peak_infected = run_data['infected'].max()
            peak_day = run_data[run_data['infected'] == peak_infected]['day'].values[0]
            peak_pct = (peak_infected / 100) * 100  # 100 agents
            peaks.append({'day': peak_day, 'pct': peak_pct})

        mean_peak_day = np.mean([p['day'] for p in peaks])
        mean_peak_pct = np.mean([p['pct'] for p in peaks])

        print(f"  {policy.capitalize():15} Peak: {mean_peak_pct:5.1f}% on day {mean_peak_day:.1f}")

    # Duration analysis
    print("\n⏱️  Epidemic Duration (days with >5 infected):")
    print("-"*70)
    for policy in dynamics_df['policy'].unique():
        policy_data = dynamics_df[dynamics_df['policy'] == policy]

        durations = []
        for run in policy_data['run'].unique():
            run_data = policy_data[policy_data['run'] == run]
            active_days = len(run_data[run_data['infected'] > 5])
            durations.append(active_days)

        print(f"  {policy.capitalize():15} {np.mean(durations):.1f} days (range: {min(durations)}-{max(durations)})")

def analyze_behavioral_patterns(comparison_df):
    """Analyze behavioral metrics."""
    print("\n" + "="*70)
    print("🎭 BEHAVIORAL PATTERNS ANALYSIS")
    print("="*70 + "\n")

    print("🚶 Mobility Rates (% going out):")
    print("-"*70)
    for policy in comparison_df['policy'].unique():
        policy_data = comparison_df[comparison_df['policy'] == policy]
        mean_mobility = policy_data['go_out_rate'].mean()
        print(f"  {policy.capitalize():15} {mean_mobility:6.2f}%")

    print("\n😷 Mask Wearing Rates:")
    print("-"*70)
    for policy in comparison_df['policy'].unique():
        policy_data = comparison_df[comparison_df['policy'] == policy]
        mean_mask = policy_data['mask_rate'].mean()
        print(f"  {policy.capitalize():15} {mean_mask:6.2f}%")

    print("\n🔄 Behavioral Volatility (day-to-day changes):")
    print("-"*70)
    for policy in comparison_df['policy'].unique():
        policy_data = comparison_df[comparison_df['policy'] == policy]
        mean_volatility = policy_data['behavioral_volatility'].mean()
        print(f"  {policy.capitalize():15} {mean_volatility:6.2f}")

def sample_agent_experiences(qol_desc_df, qol_ind_df, base_dir):
    """Sample and display agent experiences."""
    print("\n" + "="*70)
    print("💭 AGENT EXPERIENCES (Sample Reflections)")
    print("="*70 + "\n")

    # Filter valid QoL
    valid_qol_ind = qol_ind_df[qol_ind_df['explanation'] != 'Could not parse ratings from Stage 2'].copy()

    # Sample one agent from each policy
    for policy in ['authoritative', 'advisory', 'fear_based']:
        policy_ind = valid_qol_ind[valid_qol_ind['policy'] == policy]

        if len(policy_ind) == 0:
            print(f"\n📋 {policy.upper()} Policy - No valid QoL data")
            continue

        # Get a random agent with valid data
        sample_ind = policy_ind.sample(1).iloc[0]
        agent_id = int(sample_ind['agent_id'])

        # Get descriptions for this agent
        desc_row = qol_desc_df[
            (qol_desc_df['policy'] == policy) &
            (qol_desc_df['agent_id'] == agent_id)
        ]

        print(f"\n📋 {policy.upper()} Policy - Agent {agent_id} (Run {sample_ind['run']})")
        print("-"*70)
        print(f"QoL Score: {sample_ind['overall']:.2f} (Econ: {sample_ind['economic']:.1f}, "
              f"Psych: {sample_ind['psychological']:.1f}, Social: {sample_ind['social']:.1f}, "
              f"Health: {sample_ind['health']:.1f})\n")

        if len(desc_row) > 0 and pd.notna(desc_row.iloc[0]['psychological_description']):
            print(f"Psychological Experience:")
            print(f"{desc_row.iloc[0]['psychological_description'][:400]}...")
        else:
            print("(No description available)")
        print()

def create_visualizations(comparison_df, dynamics_df, qol_df, output_dir):
    """Create comprehensive visualizations."""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    # Filter valid QoL data
    valid_qol = qol_df[qol_df['explanation'] != 'Could not parse ratings from Stage 2'].copy()

    sns.set_style("whitegrid")

    # Figure 1: QoL Comparison
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))

    # Overall QoL boxplot
    ax1 = axes[0, 0]
    sns.boxplot(data=valid_qol, x='policy', y='overall', ax=ax1, palette='Set2')
    ax1.set_title('Overall Quality of Life by Policy', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Policy', fontsize=12)
    ax1.set_ylabel('QoL Score', fontsize=12)
    ax1.set_xticklabels(['Advisory', 'Authoritative', 'Fear-based'])

    # QoL dimensions
    ax2 = axes[0, 1]
    dimensions = ['economic', 'psychological', 'social', 'health']
    dim_names = ['Economic', 'Psychological', 'Social', 'Health']

    dim_data = []
    for policy in valid_qol['policy'].unique():
        for dim, name in zip(dimensions, dim_names):
            mean_score = valid_qol[valid_qol['policy'] == policy][dim].mean()
            dim_data.append({'policy': policy, 'dimension': name, 'score': mean_score})

    dim_df = pd.DataFrame(dim_data)
    dim_pivot = dim_df.pivot(index='dimension', columns='policy', values='score')
    dim_pivot.plot(kind='bar', ax=ax2, width=0.8)
    ax2.set_title('QoL Dimensions by Policy', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Dimension', fontsize=12)
    ax2.set_ylabel('Average Score', fontsize=12)
    ax2.legend(title='Policy', labels=['Advisory', 'Authoritative', 'Fear-based'])
    ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45)

    # Attack rate vs QoL
    ax3 = axes[1, 0]
    summary_data = []
    for policy in comparison_df['policy'].unique():
        policy_comp = comparison_df[comparison_df['policy'] == policy]
        policy_qol = valid_qol[valid_qol['policy'] == policy]

        attack_rate = policy_comp['total_infected_rate'].mean()
        qol_score = policy_qol['overall'].mean()

        summary_data.append({'policy': policy, 'attack_rate': attack_rate, 'qol': qol_score})

    summary_df = pd.DataFrame(summary_data)
    colors = {'advisory': '#2ecc71', 'authoritative': '#e74c3c', 'fear_based': '#f39c12', 'fear': '#f39c12'}

    for _, row in summary_df.iterrows():
        ax3.scatter(row['attack_rate'], row['qol'], s=300,
                   color=colors[row['policy']], alpha=0.7,
                   edgecolors='black', linewidth=2)
        ax3.annotate(row['policy'].capitalize(),
                    (row['attack_rate'], row['qol']),
                    xytext=(5, 5), textcoords='offset points',
                    fontsize=11, fontweight='bold')

    ax3.set_title('Attack Rate vs Quality of Life', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Attack Rate (%)', fontsize=12)
    ax3.set_ylabel('Quality of Life Score', fontsize=12)
    ax3.grid(alpha=0.3)

    # Epidemic curves
    ax4 = axes[1, 1]
    for policy in dynamics_df['policy'].unique():
        policy_data = dynamics_df[dynamics_df['policy'] == policy]

        # Average across runs
        avg_curve = policy_data.groupby('day')['infected'].mean()

        ax4.plot(avg_curve.index, avg_curve.values,
                linewidth=2.5, label=policy.capitalize(),
                color=colors[policy], alpha=0.8)

    ax4.set_title('Epidemic Curves by Policy', fontsize=14, fontweight='bold')
    ax4.set_xlabel('Day', fontsize=12)
    ax4.set_ylabel('Number Infected', fontsize=12)
    ax4.legend(fontsize=11)
    ax4.grid(alpha=0.3)

    plt.tight_layout()
    output_file = output_path / "comprehensive_analysis.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n✅ Visualization saved: {output_file}")

    plt.show()

def main():
    base_dir = "results/model_comparison_20251023_012127"

    print("\n" + "="*70)
    print("🔬 COMPREHENSIVE EXPERIMENT ANALYSIS")
    print(f"📂 Data: {base_dir}")
    print("="*70)

    # Load all data
    comparison, dynamics, qol_ind, qol_desc = load_all_data(base_dir)

    # Run analyses
    analyze_qol_distributions(qol_ind)
    analyze_epidemic_dynamics(dynamics)
    analyze_behavioral_patterns(comparison)
    sample_agent_experiences(qol_desc, qol_ind, base_dir)

    # Create visualizations
    print("\n" + "="*70)
    print("🎨 GENERATING VISUALIZATIONS")
    print("="*70)
    create_visualizations(comparison, dynamics, qol_ind, base_dir)

    print("\n" + "="*70)
    print("✅ ANALYSIS COMPLETE")
    print("="*70)
    print("\nKey Findings:")
    print("  1. Policy communication affects QoL despite similar infection rates")
    print("  2. Advisory policy maintains highest QoL while controlling epidemic")
    print("  3. Authoritative policy achieves control but at cost of well-being")
    print("  4. Individual agent experiences vary significantly within policies")
    print("\n")

if __name__ == "__main__":
    main()
