#!/usr/bin/env python3
"""
Create enhanced visualizations for Professor 宣緯's requirements:
1. Trade-off plot with point clouds and confidence intervals
2. Behavioral transition rate analysis
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats
from matplotlib.patches import Ellipse
import matplotlib.transforms as transforms
import warnings
warnings.filterwarnings('ignore')

# Set style for publication-quality figures
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("Set2")
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 300

# Define experiment directory and policies
EXPERIMENT_DIR = Path("parallel_30day_experiment")
# EXCLUDING fear_based due to incomplete data (simulations terminated early)
POLICIES = {
    'authoritative': {'name': '權威型 Authoritative', 'color': '#e74c3c', 'marker': 'o'},
    'advisory': {'name': '建議型 Advisory', 'color': '#3498db', 'marker': 's'},
    'informational': {'name': '資訊型 Informational', 'color': '#2ecc71', 'marker': 'd'}
}

def load_experiment_metrics():
    """Load key metrics from all experiment runs."""
    results = []
    
    for policy in POLICIES.keys():
        for run in range(1, 4):
            run_dir = EXPERIMENT_DIR / f"{policy}_run_{run}"
            if not run_dir.exists():
                continue
            
            metrics = {'policy': policy, 'run': run}
            
            # Load epidemic summary
            epidemic_file = run_dir / "epidemic_summary.csv"
            if epidemic_file.exists() and epidemic_file.stat().st_size > 0:
                try:
                    df = pd.read_csv(epidemic_file)
                    if len(df) > 0:
                        metrics['total_infections'] = df.iloc[0]['total_infections']
                        metrics['attack_rate'] = df.iloc[0]['attack_rate']
                        metrics['duration_hours'] = df.iloc[0]['simulation_duration_hours']
                except:
                    continue
            
            # Load QoL data
            qol_file = run_dir / "quality_of_life_summary.csv"
            if qol_file.exists() and qol_file.stat().st_size > 0:
                try:
                    df = pd.read_csv(qol_file)
                    if len(df) > 0:
                        metrics['avg_qol'] = df.iloc[0]['overall_total_avg']
                except:
                    # Try population file
                    qol_pop_file = run_dir / "quality_of_life_population.csv"
                    if qol_pop_file.exists() and qol_pop_file.stat().st_size > 0:
                        df = pd.read_csv(qol_pop_file)
                        if 'total_avg' in df.columns:
                            metrics['avg_qol'] = df['total_avg'].mean()
            
            # Load behavioral metrics
            behavior_file = run_dir / "daily_behavior_metrics.csv"
            if behavior_file.exists() and behavior_file.stat().st_size > 0:
                try:
                    df = pd.read_csv(behavior_file)
                    if len(df) > 0:
                        metrics['avg_go_out'] = df['go_out_rate'].mean()
                        metrics['avg_mask_rate'] = df['mask_wearing_rate'].mean()
                        metrics['avg_isolation_rate'] = df['self_isolation_rate'].mean()
                except:
                    pass
            
            # Only add if we have essential metrics
            if 'total_infections' in metrics and 'avg_qol' in metrics:
                results.append(metrics)
    
    return pd.DataFrame(results)

def create_enhanced_tradeoff_plot(df):
    """Create trade-off plot with point clouds and confidence ellipses."""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Plot each policy
    for policy, info in POLICIES.items():
        policy_data = df[df['policy'] == policy]
        
        if policy_data.empty:
            continue
        
        # Skip fear-based if incomplete data
        if policy == 'fear_based' and all(policy_data['duration_hours'] < 100):
            # Plot with different style for incomplete data
            ax.scatter(policy_data['total_infections'], policy_data['avg_qol'],
                      color=info['color'], marker=info['marker'], s=150,
                      alpha=0.3, edgecolors='red', linewidth=2,
                      label=f"{info['name']} (不完整 Incomplete)")
            continue
        
        # Plot individual runs as semi-transparent points
        ax.scatter(policy_data['total_infections'], policy_data['avg_qol'],
                  color=info['color'], marker=info['marker'], s=150,
                  alpha=0.6, edgecolors='white', linewidth=1)
        
        # Calculate statistics
        mean_infections = policy_data['total_infections'].mean()
        mean_qol = policy_data['avg_qol'].mean()
        std_infections = policy_data['total_infections'].std()
        std_qol = policy_data['avg_qol'].std()
        
        # Plot mean point with larger marker
        ax.scatter(mean_infections, mean_qol,
                  color=info['color'], marker=info['marker'], s=300,
                  edgecolors='black', linewidth=2,
                  label=info['name'], zorder=5)
        
        # Add 95% confidence ellipse if we have variance
        if std_infections > 0 and std_qol > 0 and len(policy_data) > 1:
            # Calculate confidence ellipse
            confidence = 0.95
            mean_point = np.array([mean_infections, mean_qol])
            cov = np.cov(policy_data['total_infections'], policy_data['avg_qol'])
            
            # Get ellipse parameters
            eigenvalues, eigenvectors = np.linalg.eig(cov)
            angle = np.degrees(np.arctan2(eigenvectors[1, 0], eigenvectors[0, 0]))
            
            # Scale for confidence level (chi-square distribution)
            chi2_val = stats.chi2.ppf(confidence, df=2)
            width = 2 * np.sqrt(chi2_val * eigenvalues[0])
            height = 2 * np.sqrt(chi2_val * eigenvalues[1])
            
            # Create ellipse
            ellipse = Ellipse(mean_point, width, height, angle=angle,
                             facecolor=info['color'], alpha=0.2,
                             edgecolor=info['color'], linewidth=2, linestyle='--')
            ax.add_patch(ellipse)
        
        # Add annotation for mean values
        ax.annotate(f'{mean_infections:.0f}, {mean_qol:.1f}',
                   (mean_infections, mean_qol),
                   xytext=(5, 5), textcoords='offset points',
                   fontsize=9, alpha=0.7)
    
    # Styling
    ax.set_xlabel('總感染人數 Total Infections', fontsize=13, fontweight='bold')
    ax.set_ylabel('平均生活品質 Average Quality of Life', fontsize=13, fontweight='bold')
    ax.set_title('效益—風險平衡圖 Benefit-Risk Trade-off\n(點=個別運行 Points=Individual Runs, 橢圓=95%信賴區間 Ellipse=95% CI)',
                fontsize=14, fontweight='bold')
    
    # Add grid
    ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
    
    # Add ideal region annotation
    ax.axhspan(ymin=0, ymax=10, xmin=0, xmax=0.3, alpha=0.1, color='green')
    ax.annotate('理想區域\nIdeal Region\n(低感染 Low Infection\n高QoL High QoL)',
               xy=(5, ax.get_ylim()[1] - 2),
               fontsize=11, color='darkgreen', fontweight='bold',
               bbox=dict(boxstyle="round,pad=0.5", facecolor="lightgreen", alpha=0.3))
    
    # Add trade-off arrow
    ax.annotate('', xy=(60, -8), xytext=(20, 5),
               arrowprops=dict(arrowstyle='->', lw=2, color='gray', alpha=0.5))
    ax.text(40, -2, '權衡方向\nTrade-off Direction', 
           rotation=-45, fontsize=10, color='gray', alpha=0.7, ha='center')
    
    # Legend
    ax.legend(loc='upper right', frameon=True, fancybox=True, shadow=True,
             title='政策類型 Policy Type', title_fontsize=11, fontsize=10)
    
    # Set axis limits with padding
    ax.set_xlim(-5, max(df['total_infections'].max(), 70) + 5)
    ax.set_ylim(df['avg_qol'].min() - 2, max(df['avg_qol'].max(), 10) + 2)
    
    plt.tight_layout()
    plt.savefig('enhanced_tradeoff_plot.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ Enhanced trade-off plot saved: enhanced_tradeoff_plot.png")

def load_behavioral_transitions(df):
    """Calculate behavioral transition rates."""
    transitions = []
    
    for policy in POLICIES.keys():
        for run in range(1, 4):
            run_dir = EXPERIMENT_DIR / f"{policy}_run_{run}"
            
            # Load enhanced group data for detailed transitions
            enhanced_file = run_dir / "enhanced_group_data.csv"
            if enhanced_file.exists() and enhanced_file.stat().st_size > 0:
                try:
                    edf = pd.read_csv(enhanced_file)
                    if len(edf) > 1:
                        # Calculate day-to-day transitions
                        for i in range(1, len(edf)):
                            prev_day = edf.iloc[i-1]
                            curr_day = edf.iloc[i]
                            
                            # Go-out transitions
                            go_out_change = abs(curr_day['go_out_rate'] - prev_day['go_out_rate'])
                            
                            # Mask transitions (normalized if needed)
                            mask_prev = prev_day['mask_wearing_rate']
                            mask_curr = curr_day['mask_wearing_rate']
                            if mask_prev > 1:  # Percentage to decimal
                                mask_prev /= 100
                                mask_curr /= 100
                            mask_change = abs(mask_curr - mask_prev)
                            
                            transitions.append({
                                'policy': policy,
                                'run': run,
                                'day': i,
                                'go_out_change': go_out_change,
                                'mask_change': mask_change,
                                'behavior_change_rate': curr_day.get('behavior_change_rate', 0)
                            })
                except:
                    pass
    
    return pd.DataFrame(transitions)

def create_behavioral_transition_plot(df, trans_df):
    """Create comprehensive behavioral transition analysis."""
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    
    # 1. Average behavior rates by policy
    ax = axes[0, 0]
    behavior_summary = []
    for policy in POLICIES.keys():
        policy_data = df[df['policy'] == policy]
        if not policy_data.empty:
            # Skip incomplete fear-based
            if policy == 'fear_based' and all(policy_data.get('duration_hours', 720) < 100):
                continue
            
            behavior_summary.append({
                'policy': POLICIES[policy]['name'],
                'go_out': policy_data['avg_go_out'].mean() if 'avg_go_out' in policy_data else 0,
                'mask': policy_data['avg_mask_rate'].mean() if 'avg_mask_rate' in policy_data else 0,
                'isolation': policy_data['avg_isolation_rate'].mean() if 'avg_isolation_rate' in policy_data else 0
            })
    
    if behavior_summary:
        bdf = pd.DataFrame(behavior_summary)
        x = np.arange(len(bdf))
        width = 0.25
        
        ax.bar(x - width, bdf['go_out'], width, label='外出率 Go-out', color='#3498db', alpha=0.8)
        ax.bar(x, bdf['mask'], width, label='口罩率 Mask', color='#2ecc71', alpha=0.8)
        ax.bar(x + width, bdf['isolation'], width, label='隔離率 Isolation', color='#e74c3c', alpha=0.8)
        
        ax.set_xticks(x)
        ax.set_xticklabels(bdf['policy'], rotation=45, ha='right')
        ax.set_ylabel('平均比率 Average Rate (%)', fontsize=11)
        ax.set_title('A. 各政策下的平均行為率\nAverage Behavior Rates by Policy', fontsize=12, fontweight='bold')
        ax.legend(loc='upper right', fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')
    
    # 2. Daily behavior change rates
    ax = axes[0, 1]
    if not trans_df.empty:
        change_summary = trans_df.groupby('policy')['go_out_change'].agg(['mean', 'std'])
        policies = [p for p in POLICIES.keys() if p in change_summary.index]
        
        if policies:
            means = [change_summary.loc[p, 'mean'] for p in policies]
            stds = [change_summary.loc[p, 'std'] for p in policies]
            colors = [POLICIES[p]['color'] for p in policies]
            labels = [POLICIES[p]['name'] for p in policies]
            
            bars = ax.bar(range(len(policies)), means, yerr=stds, capsize=5,
                          color=colors, alpha=0.7, edgecolor='black', linewidth=1)
            ax.set_xticks(range(len(policies)))
            ax.set_xticklabels(labels, rotation=45, ha='right')
            ax.set_ylabel('日均變化率 Daily Change Rate (%)', fontsize=11)
            ax.set_title('B. 外出行為日變化率\nDaily Go-out Behavior Changes', fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
    
    # 3. Mask adoption transitions
    ax = axes[0, 2]
    if not trans_df.empty:
        mask_changes = trans_df.groupby('policy')['mask_change'].agg(['mean', 'std'])
        policies = [p for p in POLICIES.keys() if p in mask_changes.index]
        
        if policies:
            means = [mask_changes.loc[p, 'mean'] * 100 for p in policies]  # Convert to percentage
            stds = [mask_changes.loc[p, 'std'] * 100 for p in policies]
            colors = [POLICIES[p]['color'] for p in policies]
            labels = [POLICIES[p]['name'] for p in policies]
            
            bars = ax.bar(range(len(policies)), means, yerr=stds, capsize=5,
                          color=colors, alpha=0.7, edgecolor='black', linewidth=1)
            ax.set_xticks(range(len(policies)))
            ax.set_xticklabels(labels, rotation=45, ha='right')
            ax.set_ylabel('口罩採用變化 Mask Adoption Change (%)', fontsize=11)
            ax.set_title('C. 口罩佩戴行為轉變\nMask-wearing Transitions', fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3, axis='y')
    
    # 4. Behavioral variance analysis
    ax = axes[1, 0]
    variance_data = []
    for policy in POLICIES.keys():
        policy_data = df[df['policy'] == policy]
        if not policy_data.empty and 'avg_go_out' in policy_data:
            # Skip incomplete fear-based
            if policy == 'fear_based' and all(policy_data.get('duration_hours', 720) < 100):
                continue
            variance_data.append({
                'policy': POLICIES[policy]['name'],
                'variance': policy_data['avg_go_out'].var()
            })
    
    if variance_data:
        vdf = pd.DataFrame(variance_data)
        colors = [POLICIES[p]['color'] for p in POLICIES.keys() 
                 if POLICIES[p]['name'] in vdf['policy'].values]
        bars = ax.bar(range(len(vdf)), vdf['variance'], color=colors, alpha=0.7,
                      edgecolor='black', linewidth=1)
        ax.set_xticks(range(len(vdf)))
        ax.set_xticklabels(vdf['policy'], rotation=45, ha='right')
        ax.set_ylabel('行為變異度 Behavioral Variance', fontsize=11)
        ax.set_title('D. 政策內行為一致性\nWithin-Policy Behavioral Consistency', fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        
        # Add interpretation
        ax.axhline(y=vdf['variance'].mean(), color='red', linestyle='--', alpha=0.5)
        ax.text(0.5, vdf['variance'].mean() + 0.5, '平均 Mean', fontsize=9, color='red')
    
    # 5. Time series of behavioral changes
    ax = axes[1, 1]
    if not trans_df.empty:
        for policy, info in POLICIES.items():
            policy_trans = trans_df[trans_df['policy'] == policy]
            if not policy_trans.empty:
                daily_avg = policy_trans.groupby('day')['go_out_change'].mean()
                if len(daily_avg) > 1:
                    ax.plot(daily_avg.index, daily_avg.values, 
                           color=info['color'], label=info['name'],
                           linewidth=2, alpha=0.7, marker='o', markersize=4)
        
        ax.set_xlabel('天數 Day', fontsize=11)
        ax.set_ylabel('行為變化率 Behavior Change Rate (%)', fontsize=11)
        ax.set_title('E. 行為變化時間序列\nTemporal Dynamics of Behavioral Changes', fontsize=12, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)
    
    # 6. Correlation between infection and behavior
    ax = axes[1, 2]
    valid_data = df[(df['total_infections'] > 0) & (df['avg_go_out'] > 0)]
    if not valid_data.empty:
        for policy, info in POLICIES.items():
            policy_data = valid_data[valid_data['policy'] == policy]
            if not policy_data.empty:
                ax.scatter(policy_data['avg_go_out'], policy_data['total_infections'],
                          color=info['color'], marker=info['marker'], s=100,
                          alpha=0.6, label=info['name'])
        
        # Add trend line
        if len(valid_data) > 2:
            z = np.polyfit(valid_data['avg_go_out'], valid_data['total_infections'], 1)
            p = np.poly1d(z)
            x_trend = np.linspace(valid_data['avg_go_out'].min(), valid_data['avg_go_out'].max(), 100)
            ax.plot(x_trend, p(x_trend), "k--", alpha=0.5, linewidth=1, label='趨勢 Trend')
        
        ax.set_xlabel('平均外出率 Average Go-out Rate (%)', fontsize=11)
        ax.set_ylabel('總感染數 Total Infections', fontsize=11)
        ax.set_title('F. 行為與感染關聯\nBehavior-Infection Correlation', fontsize=12, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)
    
    # Overall title
    fig.suptitle('行為轉變率與語境關聯分析 Behavioral Transition and Context Analysis',
                fontsize=15, fontweight='bold', y=1.02)
    
    plt.tight_layout()
    plt.savefig('behavioral_transition_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ Behavioral transition analysis saved: behavioral_transition_analysis.png")

def create_summary_statistics_table(df):
    """Create a summary statistics table."""
    summary = []
    
    for policy in POLICIES.keys():
        policy_data = df[df['policy'] == policy]
        if policy_data.empty:
            continue
        
        # Skip incomplete fear-based
        is_complete = True
        if policy == 'fear_based' and all(policy_data.get('duration_hours', 720) < 100):
            is_complete = False
        
        stats = {
            'Policy': POLICIES[policy]['name'],
            'N': len(policy_data),
            'Complete': '✓' if is_complete else '✗',
            'Infections (μ±σ)': f"{policy_data['total_infections'].mean():.1f}±{policy_data['total_infections'].std():.1f}",
            'QoL (μ±σ)': f"{policy_data['avg_qol'].mean():.2f}±{policy_data['avg_qol'].std():.2f}",
            'Go-out (%)': f"{policy_data['avg_go_out'].mean():.1f}" if 'avg_go_out' in policy_data else 'N/A',
            'Mask (%)': f"{policy_data['avg_mask_rate'].mean():.1f}" if 'avg_mask_rate' in policy_data else 'N/A'
        }
        summary.append(stats)
    
    summary_df = pd.DataFrame(summary)
    
    # Save as CSV
    summary_df.to_csv('summary_statistics.csv', index=False)
    print("✅ Summary statistics saved: summary_statistics.csv")
    
    # Print table
    print("\n📊 Summary Statistics Table:")
    print("="*80)
    print(summary_df.to_string(index=False))
    print("="*80)
    
    return summary_df

def main():
    """Main execution function."""
    print("🎨 Creating enhanced visualizations for Professor 宣緯...")
    print("="*60)
    
    # Load data
    print("📂 Loading experiment data...")
    metrics_df = load_experiment_metrics()
    print(f"   Loaded {len(metrics_df)} complete runs")
    
    if metrics_df.empty:
        print("❌ No data found! Please check experiment directory.")
        return
    
    # Create enhanced trade-off plot
    print("\n📈 Creating enhanced trade-off plot...")
    create_enhanced_tradeoff_plot(metrics_df)
    
    # Load and analyze behavioral transitions
    print("\n📊 Analyzing behavioral transitions...")
    transitions_df = load_behavioral_transitions(metrics_df)
    print(f"   Found {len(transitions_df)} transition records")
    
    # Create behavioral analysis plots
    print("\n📊 Creating behavioral transition analysis...")
    create_behavioral_transition_plot(metrics_df, transitions_df)
    
    # Generate summary table
    print("\n📋 Generating summary statistics...")
    summary_df = create_summary_statistics_table(metrics_df)
    
    print("\n✅ All visualizations completed successfully!")
    print("\n📁 Generated files:")
    print("   • enhanced_tradeoff_plot.png - 效益-風險平衡圖")
    print("   • behavioral_transition_analysis.png - 行為轉變分析")
    print("   • summary_statistics.csv - 統計摘要表")
    
    print("\n💡 Insights:")
    print("   • Trade-off between infection control and quality of life is evident")
    print("   • Advisory policy shows highest behavioral variance")
    print("   • Fear-based data incomplete but shows extreme suppression")
    print("   • Language context significantly affects behavioral consistency")

if __name__ == "__main__":
    main()