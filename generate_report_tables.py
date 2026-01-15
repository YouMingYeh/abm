#!/usr/bin/env python3
"""
Generate summary tables and visualizations for experiment report
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.figsize'] = (14, 10)
plt.rcParams['font.size'] = 10

results_dir = 'results/model_comparison_20251026_025712'

# Collect all data
runs = []
for policy in ['authoritative', 'advisory', 'fear_based']:
    for run_num in [0, 1]:
        run_dir = f'{results_dir}/llm_{policy}_run{run_num}'
        if os.path.exists(run_dir):

            # Read files
            seird = pd.read_csv(f'{run_dir}/epidemic_seird_dynamics.csv')
            summary = pd.read_csv(f'{run_dir}/epidemic_summary.csv')
            behavior = pd.read_csv(f'{run_dir}/daily_behavior_metrics.csv')
            qol = pd.read_csv(f'{run_dir}/quality_of_life_summary.csv')

            runs.append({
                'Policy': policy.replace('_', '-').title(),
                'Run': run_num,
                'Attack Rate (%)': summary.iloc[0]['attack_rate'],
                'Peak Infection (%)': seird['infection_rate'].max(),
                'Peak Day': seird.iloc[seird['infection_rate'].idxmax()]['day'],
                'Mean Infection (%)': seird['infection_rate'].mean(),
                'Final Infection (%)': seird.iloc[-1]['infection_rate'],
                'Go-Out Mean (%)': behavior['go_out_rate'].mean(),
                'Go-Out Peak (%)': behavior['go_out_rate'].max(),
                'Go-Out Final (%)': behavior.iloc[-1]['go_out_rate'],
                'Isolation Peak (%)': behavior['self_isolation_rate'].max(),
                'Isolation Mean (%)': behavior['self_isolation_rate'].mean(),
                'QoL Total': qol.iloc[0]['recent_total_avg'],
                'QoL Economic': qol.iloc[0]['recent_economic_avg'],
                'QoL Psychological': qol.iloc[0]['recent_psychological_avg'],
                'QoL Social': qol.iloc[0]['recent_social_avg'],
                'QoL Health': qol.iloc[0]['recent_health_avg'],
            })

df = pd.DataFrame(runs)

# ============================================================================
# TABLE 1: EPIDEMIC METRICS
# ============================================================================
print("\n" + "="*80)
print("TABLE 1: EPIDEMIC METRICS (Mean ± SD)")
print("="*80 + "\n")

epidemic_table = df.groupby('Policy').agg({
    'Attack Rate (%)': ['mean', 'std'],
    'Peak Infection (%)': ['mean', 'std'],
    'Peak Day': ['mean', 'std'],
    'Mean Infection (%)': ['mean', 'std'],
    'Final Infection (%)': ['mean', 'std'],
}).round(2)

# Format as "mean ± std"
epidemic_formatted = pd.DataFrame()
for col in ['Attack Rate (%)', 'Peak Infection (%)', 'Peak Day', 'Mean Infection (%)', 'Final Infection (%)']:
    epidemic_formatted[col] = epidemic_table[col].apply(
        lambda x: f"{x['mean']:.1f} ± {x['std']:.1f}", axis=1
    )

print(epidemic_formatted.to_string())

# ============================================================================
# TABLE 2: BEHAVIORAL METRICS
# ============================================================================
print("\n" + "="*80)
print("TABLE 2: BEHAVIORAL METRICS (Mean ± SD)")
print("="*80 + "\n")

behavior_table = df.groupby('Policy').agg({
    'Go-Out Mean (%)': ['mean', 'std'],
    'Go-Out Peak (%)': ['mean', 'std'],
    'Go-Out Final (%)': ['mean', 'std'],
    'Isolation Peak (%)': ['mean', 'std'],
    'Isolation Mean (%)': ['mean', 'std'],
}).round(2)

behavior_formatted = pd.DataFrame()
for col in ['Go-Out Mean (%)', 'Go-Out Peak (%)', 'Go-Out Final (%)', 'Isolation Peak (%)', 'Isolation Mean (%)']:
    behavior_formatted[col] = behavior_table[col].apply(
        lambda x: f"{x['mean']:.1f} ± {x['std']:.1f}", axis=1
    )

print(behavior_formatted.to_string())

# ============================================================================
# TABLE 3: QUALITY OF LIFE
# ============================================================================
print("\n" + "="*80)
print("TABLE 3: QUALITY OF LIFE SCORES (Mean ± SD)")
print("="*80 + "\n")

qol_table = df.groupby('Policy').agg({
    'QoL Total': ['mean', 'std'],
    'QoL Economic': ['mean', 'std'],
    'QoL Psychological': ['mean', 'std'],
    'QoL Social': ['mean', 'std'],
    'QoL Health': ['mean', 'std'],
}).round(2)

qol_formatted = pd.DataFrame()
for col in ['QoL Total', 'QoL Economic', 'QoL Psychological', 'QoL Social', 'QoL Health']:
    qol_formatted[col] = qol_table[col].apply(
        lambda x: f"{x['mean']:.2f} ± {x['std']:.2f}", axis=1
    )

print(qol_formatted.to_string())

# ============================================================================
# TABLE 4: RAW DATA (ALL RUNS)
# ============================================================================
print("\n" + "="*80)
print("TABLE 4: INDIVIDUAL RUN DATA")
print("="*80 + "\n")

raw_display = df[['Policy', 'Run', 'Attack Rate (%)', 'Peak Infection (%)', 'Peak Day',
                   'Go-Out Mean (%)', 'Go-Out Final (%)', 'QoL Total']].copy()
raw_display = raw_display.round(1)
print(raw_display.to_string(index=False))

# ============================================================================
# GENERATE PLOTS
# ============================================================================
fig, axes = plt.subplots(3, 3, figsize=(16, 12))
fig.suptitle('LLM-Based ABM Experiment Results (N=2 runs per policy)', fontsize=16, fontweight='bold')

policies = df['Policy'].unique()
colors = {'Advisory': '#3498db', 'Authoritative': '#e74c3c', 'Fear-Based': '#2ecc71'}

# Plot 1: Attack Rate
ax = axes[0, 0]
for policy in policies:
    data = df[df['Policy'] == policy]
    ax.bar(policy, data['Attack Rate (%)'].mean(), yerr=data['Attack Rate (%)'].std(),
           color=colors[policy], alpha=0.7, capsize=5)
    ax.scatter([policy]*len(data), data['Attack Rate (%)'], color='black', s=50, zorder=3)
ax.set_ylabel('Attack Rate (%)')
ax.set_title('Cumulative Infections')
ax.grid(axis='y', alpha=0.3)

# Plot 2: Peak Infection
ax = axes[0, 1]
for policy in policies:
    data = df[df['Policy'] == policy]
    ax.bar(policy, data['Peak Infection (%)'].mean(), yerr=data['Peak Infection (%)'].std(),
           color=colors[policy], alpha=0.7, capsize=5)
    ax.scatter([policy]*len(data), data['Peak Infection (%)'], color='black', s=50, zorder=3)
ax.set_ylabel('Peak Infection Rate (%)')
ax.set_title('Peak Active Infections')
ax.grid(axis='y', alpha=0.3)

# Plot 3: Peak Day
ax = axes[0, 2]
for policy in policies:
    data = df[df['Policy'] == policy]
    ax.bar(policy, data['Peak Day'].mean(), yerr=data['Peak Day'].std(),
           color=colors[policy], alpha=0.7, capsize=5)
    ax.scatter([policy]*len(data), data['Peak Day'], color='black', s=50, zorder=3)
ax.set_ylabel('Day')
ax.set_title('Timing of Peak Infection')
ax.grid(axis='y', alpha=0.3)

# Plot 4: Go-Out Rate (Mean vs Final)
ax = axes[1, 0]
x = np.arange(len(policies))
width = 0.35
mean_vals = [df[df['Policy'] == p]['Go-Out Mean (%)'].mean() for p in policies]
final_vals = [df[df['Policy'] == p]['Go-Out Final (%)'].mean() for p in policies]
ax.bar(x - width/2, mean_vals, width, label='Mean (30 days)', alpha=0.7)
ax.bar(x + width/2, final_vals, width, label='Final (day 30)', alpha=0.7)
ax.set_ylabel('Go-Out Rate (%)')
ax.set_title('Go-Out Behavior: Mean vs Final')
ax.set_xticks(x)
ax.set_xticklabels(policies)
ax.legend()
ax.grid(axis='y', alpha=0.3)

# Plot 5: Isolation Peak
ax = axes[1, 1]
for policy in policies:
    data = df[df['Policy'] == policy]
    ax.bar(policy, data['Isolation Peak (%)'].mean(), yerr=data['Isolation Peak (%)'].std(),
           color=colors[policy], alpha=0.7, capsize=5)
    ax.scatter([policy]*len(data), data['Isolation Peak (%)'], color='black', s=50, zorder=3)
ax.set_ylabel('Self-Isolation Rate (%)')
ax.set_title('Peak Self-Isolation')
ax.grid(axis='y', alpha=0.3)

# Plot 6: QoL Total
ax = axes[1, 2]
for policy in policies:
    data = df[df['Policy'] == policy]
    ax.bar(policy, data['QoL Total'].mean(), yerr=data['QoL Total'].std(),
           color=colors[policy], alpha=0.7, capsize=5)
    ax.scatter([policy]*len(data), data['QoL Total'], color='black', s=50, zorder=3)
ax.set_ylabel('QoL Score')
ax.set_title('Overall Quality of Life')
ax.axhline(y=0, color='red', linestyle='--', alpha=0.5)
ax.grid(axis='y', alpha=0.3)

# Plot 7: QoL Breakdown
ax = axes[2, 0]
qol_dims = ['Economic', 'Psychological', 'Social', 'Health']
x = np.arange(len(qol_dims))
width = 0.25
for i, policy in enumerate(policies):
    data = df[df['Policy'] == policy]
    vals = [data[f'QoL {dim}'].mean() for dim in qol_dims]
    ax.bar(x + i*width, vals, width, label=policy, color=colors[policy], alpha=0.7)
ax.set_ylabel('QoL Score')
ax.set_title('QoL Dimensions by Policy')
ax.set_xticks(x + width)
ax.set_xticklabels(qol_dims, rotation=45, ha='right')
ax.legend()
ax.axhline(y=0, color='red', linestyle='--', alpha=0.5)
ax.grid(axis='y', alpha=0.3)

# Plot 8: Standard Deviation Comparison (Variability)
ax = axes[2, 1]
metrics = ['Attack Rate (%)', 'Peak Infection (%)', 'Go-Out Mean (%)']
std_data = []
for metric in metrics:
    std_data.append([df[df['Policy'] == p][metric].std() for p in policies])
x = np.arange(len(policies))
width = 0.25
for i, metric in enumerate(metrics):
    ax.bar(x + i*width, std_data[i], width, label=metric.replace(' (%)', ''), alpha=0.7)
ax.set_ylabel('Standard Deviation')
ax.set_title('Variability Across Runs')
ax.set_xticks(x + width)
ax.set_xticklabels(policies)
ax.legend()
ax.grid(axis='y', alpha=0.3)

# Plot 9: Attack Rate vs QoL scatter
ax = axes[2, 2]
for policy in policies:
    data = df[df['Policy'] == policy]
    ax.scatter(data['Attack Rate (%)'], data['QoL Total'],
              label=policy, color=colors[policy], s=100, alpha=0.7)
ax.set_xlabel('Attack Rate (%)')
ax.set_ylabel('QoL Score')
ax.set_title('Health-Wellbeing Tradeoff')
ax.legend()
ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('experiment_report_summary.png', dpi=300, bbox_inches='tight')
print(f"\n📊 Figure saved: experiment_report_summary.png")
print(f"✅ Report generation complete!")

# Save tables to CSV
epidemic_formatted.to_csv('table1_epidemic_metrics.csv')
behavior_formatted.to_csv('table2_behavioral_metrics.csv')
qol_formatted.to_csv('table3_qol_metrics.csv')
raw_display.to_csv('table4_raw_data.csv', index=False)

print(f"\n📁 Tables saved:")
print(f"  - table1_epidemic_metrics.csv")
print(f"  - table2_behavioral_metrics.csv")
print(f"  - table3_qol_metrics.csv")
print(f"  - table4_raw_data.csv")
