"""
Visualize parameter sweep results with comprehensive plots.
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from pathlib import Path
import sys

def load_sweep_results(results_dir: str) -> pd.DataFrame:
    """Load parameter sweep results."""
    csv_path = Path(results_dir) / "all_results.csv"
    if not csv_path.exists():
        print(f"❌ Error: {csv_path} not found")
        sys.exit(1)

    df = pd.read_csv(csv_path)
    print(f"✅ Loaded {len(df)} simulation results")
    return df

def create_comprehensive_plots(df: pd.DataFrame, output_dir: Path):
    """Create comprehensive visualization suite."""

    # Set style
    sns.set_style("whitegrid")
    plt.rcParams['figure.facecolor'] = 'white'

    # Create figure with subplots
    fig = plt.figure(figsize=(20, 12))

    # ========== Plot 1: Attack Rate Heatmap ==========
    ax1 = plt.subplot(2, 3, 1)
    pivot_attack = df.groupby(['go_out_prob', 'mask_prob'])['total_infected_rate'].mean().reset_index()
    pivot_attack_table = pivot_attack.pivot(index='go_out_prob', columns='mask_prob', values='total_infected_rate')

    sns.heatmap(pivot_attack_table, annot=True, fmt='.0f', cmap='YlOrRd',
                cbar_kws={'label': 'Attack Rate (%)'}, ax=ax1)
    ax1.set_title('Attack Rate by Mobility & Masking\n(Average across 5 runs)', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Mask Wearing Probability', fontsize=10)
    ax1.set_ylabel('Go Out Probability', fontsize=10)

    # ========== Plot 2: Peak Infection Rate Heatmap ==========
    ax2 = plt.subplot(2, 3, 2)
    pivot_peak = df.groupby(['go_out_prob', 'mask_prob'])['peak_infection_rate'].mean().reset_index()
    pivot_peak_table = pivot_peak.pivot(index='go_out_prob', columns='mask_prob', values='peak_infection_rate')

    sns.heatmap(pivot_peak_table, annot=True, fmt='.1f', cmap='Reds',
                cbar_kws={'label': 'Peak Infection Rate (%)'}, ax=ax2)
    ax2.set_title('Peak Infection Rate\n(Max % infected at any time)', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Mask Wearing Probability', fontsize=10)
    ax2.set_ylabel('Go Out Probability', fontsize=10)

    # ========== Plot 3: Multiple Wave Frequency ==========
    ax3 = plt.subplot(2, 3, 3)
    df['has_multiple_waves'] = df['num_peaks'] > 1
    pivot_waves = df.groupby(['go_out_prob', 'mask_prob'])['has_multiple_waves'].mean().reset_index()
    pivot_waves['wave_percentage'] = pivot_waves['has_multiple_waves'] * 100
    pivot_waves_table = pivot_waves.pivot(index='go_out_prob', columns='mask_prob', values='wave_percentage')

    sns.heatmap(pivot_waves_table, annot=True, fmt='.0f', cmap='Blues',
                cbar_kws={'label': 'Multi-Wave %'}, ax=ax3)
    ax3.set_title('Multi-Wave Epidemics\n(% of runs with >1 wave)', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Mask Wearing Probability', fontsize=10)
    ax3.set_ylabel('Go Out Probability', fontsize=10)

    # ========== Plot 4: Behavioral Volatility Distribution ==========
    ax4 = plt.subplot(2, 3, 4)

    # Create bins for volatility
    df['volatility_bin'] = pd.cut(df['behavioral_volatility'],
                                    bins=[0, 0.5, 1.0, 1.5, 2.0, 10],
                                    labels=['Very Stable\n(0-0.5)', 'Stable\n(0.5-1)',
                                           'Moderate\n(1-1.5)', 'Volatile\n(1.5-2)',
                                           'Very Volatile\n(2+)'])

    volatility_counts = df['volatility_bin'].value_counts().sort_index()
    colors = ['#2ecc71', '#3498db', '#f39c12', '#e74c3c', '#8e44ad']

    ax4.bar(range(len(volatility_counts)), volatility_counts.values, color=colors)
    ax4.set_xticks(range(len(volatility_counts)))
    ax4.set_xticklabels(volatility_counts.index, fontsize=9)
    ax4.set_ylabel('Number of Simulations', fontsize=10)
    ax4.set_title('Behavioral Volatility Distribution\n(Day-to-day behavior changes)',
                  fontsize=12, fontweight='bold')
    ax4.grid(axis='y', alpha=0.3)

    # ========== Plot 5: Peak Timing Distribution ==========
    ax5 = plt.subplot(2, 3, 5)

    peak_days = df['peak_day'].dropna()
    ax5.hist(peak_days, bins=30, color='#3498db', edgecolor='black', alpha=0.7)
    ax5.axvline(peak_days.mean(), color='red', linestyle='--', linewidth=2,
                label=f'Mean: {peak_days.mean():.1f} days')
    ax5.axvline(peak_days.median(), color='green', linestyle='--', linewidth=2,
                label=f'Median: {peak_days.median():.1f} days')

    ax5.set_xlabel('Day of Peak Infection', fontsize=10)
    ax5.set_ylabel('Number of Simulations', fontsize=10)
    ax5.set_title('When Do Epidemics Peak?\n(30-day window)', fontsize=12, fontweight='bold')
    ax5.legend(fontsize=9)
    ax5.grid(axis='y', alpha=0.3)

    # ========== Plot 6: Attack Rate vs Behavioral Volatility ==========
    ax6 = plt.subplot(2, 3, 6)

    # Create scatter plot with color by wave count
    scatter = ax6.scatter(df['behavioral_volatility'], df['total_infected_rate'],
                         c=df['num_peaks'], cmap='viridis',
                         alpha=0.6, s=50, edgecolors='black', linewidth=0.5)

    # Add colorbar
    cbar = plt.colorbar(scatter, ax=ax6)
    cbar.set_label('Wave Count', fontsize=9)

    # Add trend line
    z = np.polyfit(df['behavioral_volatility'].dropna(),
                   df['total_infected_rate'].dropna(), 1)
    p = np.poly1d(z)
    x_trend = np.linspace(df['behavioral_volatility'].min(),
                         df['behavioral_volatility'].max(), 100)
    ax6.plot(x_trend, p(x_trend), "r--", alpha=0.8, linewidth=2,
            label=f'Trend: y={z[0]:.1f}x+{z[1]:.1f}')

    ax6.set_xlabel('Behavioral Volatility', fontsize=10)
    ax6.set_ylabel('Attack Rate (%)', fontsize=10)
    ax6.set_title('Attack Rate vs Behavioral Volatility\n(Colored by wave count)',
                  fontsize=12, fontweight='bold')
    ax6.legend(fontsize=9)
    ax6.grid(alpha=0.3)

    plt.tight_layout()

    # Save
    output_path = output_dir / "parameter_sweep_analysis.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ Saved comprehensive plot: {output_path}")

    plt.show()

def create_mobility_masking_impact(df: pd.DataFrame, output_dir: Path):
    """Create detailed mobility vs masking impact visualization."""

    fig, axes = plt.subplots(2, 2, figsize=(16, 12))

    # Group by mobility and masking levels
    df['mobility_level'] = pd.cut(df['go_out_prob'],
                                   bins=[0, 0.3, 0.6, 1.0],
                                   labels=['Low\n(0-0.3)', 'Medium\n(0.3-0.6)', 'High\n(0.6-1.0)'])
    df['masking_level'] = pd.cut(df['mask_prob'],
                                  bins=[0, 0.3, 0.6, 1.0],
                                  labels=['Low\n(0-0.3)', 'Medium\n(0.3-0.6)', 'High\n(0.6-1.0)'])

    # ========== Plot 1: Attack Rate by Mobility Level ==========
    ax1 = axes[0, 0]
    mobility_attack = df.groupby('mobility_level')['total_infected_rate'].agg(['mean', 'std', 'count']).reset_index()

    x_pos = np.arange(len(mobility_attack))
    ax1.bar(x_pos, mobility_attack['mean'], yerr=mobility_attack['std'],
            color=['#2ecc71', '#f39c12', '#e74c3c'], capsize=5, alpha=0.8)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(mobility_attack['mobility_level'], fontsize=10)
    ax1.set_ylabel('Attack Rate (%)', fontsize=11)
    ax1.set_title('Impact of Mobility on Attack Rate\n(Mean ± Std)', fontsize=12, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)

    # Add count labels
    for i, count in enumerate(mobility_attack['count']):
        ax1.text(i, mobility_attack['mean'].iloc[i] + mobility_attack['std'].iloc[i] + 5,
                f'n={count}', ha='center', fontsize=9)

    # ========== Plot 2: Attack Rate by Masking Level ==========
    ax2 = axes[0, 1]
    masking_attack = df.groupby('masking_level')['total_infected_rate'].agg(['mean', 'std', 'count']).reset_index()

    x_pos = np.arange(len(masking_attack))
    ax2.bar(x_pos, masking_attack['mean'], yerr=masking_attack['std'],
            color=['#e74c3c', '#f39c12', '#2ecc71'], capsize=5, alpha=0.8)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(masking_attack['masking_level'], fontsize=10)
    ax2.set_ylabel('Attack Rate (%)', fontsize=11)
    ax2.set_title('Impact of Masking on Attack Rate\n(Mean ± Std)', fontsize=12, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3)

    for i, count in enumerate(masking_attack['count']):
        ax2.text(i, masking_attack['mean'].iloc[i] + masking_attack['std'].iloc[i] + 5,
                f'n={count}', ha='center', fontsize=9)

    # ========== Plot 3: Peak Infection by Mobility Level ==========
    ax3 = axes[1, 0]
    mobility_peak = df.groupby('mobility_level')['peak_infection_rate'].agg(['mean', 'std']).reset_index()

    x_pos = np.arange(len(mobility_peak))
    ax3.bar(x_pos, mobility_peak['mean'], yerr=mobility_peak['std'],
            color=['#2ecc71', '#f39c12', '#e74c3c'], capsize=5, alpha=0.8)
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(mobility_attack['mobility_level'], fontsize=10)
    ax3.set_ylabel('Peak Infection Rate (%)', fontsize=11)
    ax3.set_title('Impact of Mobility on Peak Infection\n(Mean ± Std)', fontsize=12, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3)

    # ========== Plot 4: Wave Count Distribution ==========
    ax4 = axes[1, 1]

    wave_by_mobility = df.groupby(['mobility_level', 'num_peaks']).size().reset_index(name='count')

    mobility_levels = wave_by_mobility['mobility_level'].unique()
    wave_counts = sorted(wave_by_mobility['num_peaks'].unique())

    x = np.arange(len(wave_counts))
    width = 0.25

    for i, mobility in enumerate(mobility_levels):
        subset = wave_by_mobility[wave_by_mobility['mobility_level'] == mobility]
        counts = [subset[subset['num_peaks'] == w]['count'].sum() if w in subset['num_peaks'].values else 0
                 for w in wave_counts]
        ax4.bar(x + i*width, counts, width, label=mobility, alpha=0.8)

    ax4.set_xlabel('Number of Epidemic Waves', fontsize=11)
    ax4.set_ylabel('Number of Simulations', fontsize=11)
    ax4.set_title('Epidemic Waves by Mobility Level', fontsize=12, fontweight='bold')
    ax4.set_xticks(x + width)
    ax4.set_xticklabels(wave_counts)
    ax4.legend(title='Mobility', fontsize=9)
    ax4.grid(axis='y', alpha=0.3)

    plt.tight_layout()

    output_path = output_dir / "mobility_masking_impact.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"✅ Saved mobility/masking impact plot: {output_path}")

    plt.show()

def print_summary_statistics(df: pd.DataFrame):
    """Print summary statistics."""
    print("\n" + "="*70)
    print("📊 PARAMETER SWEEP SUMMARY STATISTICS")
    print("="*70)

    print(f"\n🔢 Total Simulations: {len(df)}")
    print(f"📐 Unique Parameter Combinations: {len(df.groupby(['go_out_prob', 'mask_prob']))}")

    print("\n📈 Attack Rate Statistics:")
    print(f"   Mean: {df['total_infected_rate'].mean():.1f}%")
    print(f"   Median: {df['total_infected_rate'].median():.1f}%")
    print(f"   Range: {df['total_infected_rate'].min():.1f}% - {df['total_infected_rate'].max():.1f}%")
    print(f"   Std Dev: {df['total_infected_rate'].std():.1f}%")

    print("\n🔴 Peak Infection Rate:")
    print(f"   Mean: {df['peak_infection_rate'].mean():.1f}%")
    print(f"   Range: {df['peak_infection_rate'].min():.1f}% - {df['peak_infection_rate'].max():.1f}%")

    print("\n⏰ Peak Timing:")
    print(f"   Mean: Day {df['peak_day'].mean():.1f}")
    print(f"   Median: Day {df['peak_day'].median():.1f}")
    print(f"   Range: Day {df['peak_day'].min():.0f} - Day {df['peak_day'].max():.0f}")

    print("\n🌊 Epidemic Waves:")
    wave_dist = df['num_peaks'].value_counts().sort_index()
    for waves, count in wave_dist.items():
        pct = (count / len(df)) * 100
        print(f"   {int(waves)} wave(s): {count} simulations ({pct:.1f}%)")

    print("\n🎲 Behavioral Volatility:")
    print(f"   Mean: {df['behavioral_volatility'].mean():.3f}")
    print(f"   Range: {df['behavioral_volatility'].min():.3f} - {df['behavioral_volatility'].max():.3f}")

    print("\n🎯 Extreme Cases:")
    # Lowest attack rate
    min_attack = df.loc[df['total_infected_rate'].idxmin()]
    print(f"   Lowest attack rate: {min_attack['total_infected_rate']:.1f}%")
    print(f"      → Go out: {min_attack['go_out_prob']:.2f}, Mask: {min_attack['mask_prob']:.2f}")

    # Highest attack rate
    max_attack = df.loc[df['total_infected_rate'].idxmax()]
    print(f"   Highest attack rate: {max_attack['total_infected_rate']:.1f}%")
    print(f"      → Go out: {max_attack['go_out_prob']:.2f}, Mask: {max_attack['mask_prob']:.2f}")

    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    # Find most recent parameter sweep results
    results_base = Path("results")
    sweep_dirs = sorted(results_base.glob("parameter_sweep_*"))

    if not sweep_dirs:
        print("❌ No parameter sweep results found in results/")
        sys.exit(1)

    latest_dir = sweep_dirs[-1]
    print(f"📂 Using results from: {latest_dir.name}\n")

    # Load data
    df = load_sweep_results(latest_dir)

    # Print statistics
    print_summary_statistics(df)

    # Create output directory for plots
    output_dir = latest_dir / "visualizations"
    output_dir.mkdir(exist_ok=True)

    # Create plots
    print("🎨 Generating visualizations...")
    create_comprehensive_plots(df, output_dir)
    create_mobility_masking_impact(df, output_dir)

    print(f"\n✅ All visualizations saved to: {output_dir}/")
    print("🖼️  Check the PNG files for detailed analysis!")
