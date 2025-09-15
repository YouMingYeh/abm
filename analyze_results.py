#!/usr/bin/env python3
"""
Analyze and visualize experiment results
Generates the charts and curves professor wants to see
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import os
import sys
from pathlib import Path

def load_experiment_data(results_dir):
    """Load all data from an experiment directory."""
    data = {}

    # Find all subdirectories
    subdirs = [d for d in Path(results_dir).iterdir() if d.is_dir()]

    for subdir in subdirs:
        run_name = subdir.name

        # Load epidemic dynamics
        seird_file = subdir / "epidemic_seird_dynamics.csv"
        if seird_file.exists():
            data[run_name] = {
                'seird': pd.read_csv(seird_file),
                'behavior': None,
                'summary': None,
                'qol': None
            }

            # Load behavior data
            behavior_file = subdir / "daily_behavior_metrics.csv"
            if behavior_file.exists():
                data[run_name]['behavior'] = pd.read_csv(behavior_file)

            # Load summary
            summary_file = subdir / "epidemic_summary.csv"
            if summary_file.exists():
                data[run_name]['summary'] = pd.read_csv(summary_file)

            # Load QoL if exists
            qol_file = subdir / "quality_of_life_summary.csv"
            if qol_file.exists():
                data[run_name]['qol'] = pd.read_csv(qol_file)

    return data

def plot_infection_curves(data, title="Infection Curves Over Time"):
    """Plot infection curves for all runs."""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(title, fontsize=16)

    # Plot 1: Infection rate over time
    ax = axes[0, 0]
    for run_name, run_data in data.items():
        if run_data['seird'] is not None:
            df = run_data['seird']
            total = df['susceptible'] + df['exposed'] + df['infected'] + df['recovered'] + df['dead']
            infection_rate = (df['infected'] / total.iloc[0]) * 100
            ax.plot(df['hour'] / 24, infection_rate, label=run_name, alpha=0.7)

    ax.set_xlabel('Days')
    ax.set_ylabel('Infection Rate (%)')
    ax.set_title('Active Infection Rate Over Time')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)

    # Plot 2: Cumulative attack rate
    ax = axes[0, 1]
    for run_name, run_data in data.items():
        if run_data['seird'] is not None:
            df = run_data['seird']
            total = df['susceptible'].iloc[0]
            attack_rate = ((total - df['susceptible']) / total) * 100
            ax.plot(df['hour'] / 24, attack_rate, label=run_name, alpha=0.7)

    ax.set_xlabel('Days')
    ax.set_ylabel('Attack Rate (%)')
    ax.set_title('Cumulative Attack Rate')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)

    # Plot 3: Daily new infections
    ax = axes[1, 0]
    for run_name, run_data in data.items():
        if run_data['seird'] is not None:
            df = run_data['seird']
            # Calculate new infections per day
            daily_infected = df.groupby(df['hour'] // 24)['infected'].max()
            new_infections = daily_infected.diff().fillna(daily_infected.iloc[0])
            ax.bar(new_infections.index, new_infections.values, label=run_name, alpha=0.6)

    ax.set_xlabel('Day')
    ax.set_ylabel('New Infections')
    ax.set_title('Daily New Infections')
    ax.legend()
    ax.grid(True, alpha=0.3)

    # Plot 4: R(t) if possible
    ax = axes[1, 1]
    ax.text(0.5, 0.5, 'R(t) Calculation\n(To be implemented)',
            ha='center', va='center', fontsize=12)
    ax.set_title('Effective Reproduction Number')

    plt.tight_layout()
    return fig

def plot_behavior_curves(data, title="Behavior Patterns Over Time"):
    """Plot behavior curves showing go-out and mask rates."""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(title, fontsize=16)

    # Plot 1: Go-out rate over time
    ax = axes[0, 0]
    for run_name, run_data in data.items():
        if run_data['behavior'] is not None:
            df = run_data['behavior']
            ax.plot(df['day'], df['go_out_rate'], label=run_name, marker='o', alpha=0.7)

    ax.set_xlabel('Day')
    ax.set_ylabel('Go-out Rate (%)')
    ax.set_title('Daily Go-out Rate')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)

    # Plot 2: Mask-wearing rate
    ax = axes[0, 1]
    for run_name, run_data in data.items():
        if run_data['behavior'] is not None:
            df = run_data['behavior']
            ax.plot(df['day'], df['mask_wearing_rate'], label=run_name, marker='s', alpha=0.7)

    ax.set_xlabel('Day')
    ax.set_ylabel('Mask Rate (%)')
    ax.set_title('Daily Mask-wearing Rate')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)

    # Plot 3: Combined behavior
    ax = axes[1, 0]
    for run_name, run_data in data.items():
        if run_data['behavior'] is not None:
            df = run_data['behavior']
            ax.plot(df['day'], df['go_out_rate'], label=f'{run_name} (go-out)', alpha=0.7)
            ax.plot(df['day'], df['mask_wearing_rate'], label=f'{run_name} (mask)',
                   linestyle='--', alpha=0.7)

    ax.set_xlabel('Day')
    ax.set_ylabel('Rate (%)')
    ax.set_title('Go-out vs Mask-wearing Rates')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax.grid(True, alpha=0.3)

    # Plot 4: Self-isolation rate
    ax = axes[1, 1]
    for run_name, run_data in data.items():
        if run_data['behavior'] is not None:
            df = run_data['behavior']
            ax.plot(df['day'], df['self_isolation_rate'], label=run_name, marker='^', alpha=0.7)

    ax.set_xlabel('Day')
    ax.set_ylabel('Isolation Rate (%)')
    ax.set_title('Self-isolation Rate (Infected Agents)')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig

def plot_qol_comparison(data, title="Quality of Life Comparison"):
    """Plot QoL scores for LLM experiments."""
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))

    qol_data = []
    for run_name, run_data in data.items():
        if run_data['qol'] is not None and len(run_data['qol']) > 0:
            qol = run_data['qol'].iloc[0]
            if qol['agent_type'] != 'no_llm':
                qol_data.append({
                    'run': run_name,
                    'total': qol['recent_total_avg'],
                    'economic': qol['recent_economic_avg'],
                    'psychological': qol['recent_psychological_avg'],
                    'social': qol['recent_social_avg'],
                    'health': qol['recent_health_avg']
                })

    if qol_data:
        df = pd.DataFrame(qol_data)

        # Bar plot of average QoL
        x = np.arange(len(df))
        width = 0.15

        ax.bar(x - 2*width, df['economic'], width, label='Economic', alpha=0.8)
        ax.bar(x - width, df['psychological'], width, label='Psychological', alpha=0.8)
        ax.bar(x, df['social'], width, label='Social', alpha=0.8)
        ax.bar(x + width, df['health'], width, label='Health', alpha=0.8)
        ax.bar(x + 2*width, df['total'], width, label='Total', alpha=0.8, color='black')

        ax.set_xlabel('Run')
        ax.set_ylabel('QoL Score (-10 to +10)')
        ax.set_title(title)
        ax.set_xticks(x)
        ax.set_xticklabels(df['run'], rotation=45, ha='right')
        ax.legend()
        ax.axhline(y=0, color='red', linestyle='--', alpha=0.5)
        ax.grid(True, alpha=0.3)
    else:
        ax.text(0.5, 0.5, 'No QoL data available\n(LLM experiments only)',
                ha='center', va='center', fontsize=12)

    plt.tight_layout()
    return fig

def create_summary_table(data):
    """Create summary statistics table."""
    summary = []

    for run_name, run_data in data.items():
        if run_data['summary'] is not None:
            s = run_data['summary'].iloc[0]
            row = {
                'Run': run_name,
                'Attack Rate (%)': f"{s['attack_rate']:.1f}",
                'Peak Day': 'N/A',  # Would need to calculate
                'Final Recovered': s['final_recovered'],
                'Final Dead': s['final_dead']
            }

            # Add behavior averages if available
            if run_data['behavior'] is not None:
                b = run_data['behavior']
                row['Avg Go-out (%)'] = f"{b['go_out_rate'].mean():.1f}"
                row['Avg Mask (%)'] = f"{b['mask_wearing_rate'].mean():.1f}"

            # Add QoL if available
            if run_data['qol'] is not None and len(run_data['qol']) > 0:
                q = run_data['qol'].iloc[0]
                if q['agent_type'] != 'no_llm':
                    row['QoL Score'] = f"{q['recent_total_avg']:.2f}"
                else:
                    row['QoL Score'] = 'N/A'
            else:
                row['QoL Score'] = 'N/A'

            summary.append(row)

    return pd.DataFrame(summary)

def main():
    """Main analysis function."""
    if len(sys.argv) < 2:
        print("Usage: python analyze_results.py <results_directory>")
        sys.exit(1)

    results_dir = sys.argv[1]
    if not os.path.exists(results_dir):
        print(f"Error: Directory {results_dir} not found")
        sys.exit(1)

    print(f"📊 Analyzing results from: {results_dir}")

    # Load all data
    data = load_experiment_data(results_dir)
    print(f"   Found {len(data)} runs")

    # Create output directory
    output_dir = Path(results_dir) / "analysis"
    output_dir.mkdir(exist_ok=True)

    # Generate plots
    print("📈 Generating visualizations...")

    # 1. Infection curves
    fig = plot_infection_curves(data)
    fig.savefig(output_dir / "infection_curves.png", dpi=300, bbox_inches='tight')
    print("   ✓ Infection curves saved")

    # 2. Behavior curves
    fig = plot_behavior_curves(data)
    fig.savefig(output_dir / "behavior_curves.png", dpi=300, bbox_inches='tight')
    print("   ✓ Behavior curves saved")

    # 3. QoL comparison (if available)
    fig = plot_qol_comparison(data)
    fig.savefig(output_dir / "qol_comparison.png", dpi=300, bbox_inches='tight')
    print("   ✓ QoL comparison saved")

    # 4. Summary table
    summary_df = create_summary_table(data)
    summary_df.to_csv(output_dir / "summary_table.csv", index=False)
    print("   ✓ Summary table saved")

    # Display summary
    print("\n📋 SUMMARY TABLE:")
    print(summary_df.to_string(index=False))

    print(f"\n✅ Analysis complete! Check {output_dir} for all visualizations")

if __name__ == "__main__":
    main()