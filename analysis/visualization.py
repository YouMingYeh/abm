"""
Visualization system for epidemic simulation analysis results.
Creates charts and plots to display key metrics and comparative analysis.
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import seaborn as sns
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import os
from datetime import datetime

# Set up Chinese font support
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

class VisualizationSystem:
    """
    Creates comprehensive visualizations for epidemic simulation analysis.
    Focuses on the three core metrics and comparative analysis across policy styles.
    """
    
    def __init__(self, output_dir: str = "visualizations"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Color palette for different policy styles
        self.policy_colors = {
            "informational": "#2E86AB",    # Blue
            "authoritative": "#A23B72",    # Pink/Red
            "advisory": "#F18F01",         # Orange
            "fear_based": "#C73E1D"        # Dark Red
        }
        
        # Metric display names in Chinese
        self.metric_display_names = {
            "go_out_rate": "外出工作率",
            "infected_peak_day": "感染高峰日",
            "total_cases": "累積感染數",
            "mask_wearing_rate": "戴口罩比例",
            "behavioral_change_rate": "行為變化率",
            "semantic_anxiety_level": "語言焦慮程度"
        }
        
        # Set up plotting style
        sns.set_style("whitegrid")
        plt.style.use("seaborn-v0_8")
    
    def create_core_metrics_comparison(self, comparative_analysis: Dict[str, any], 
                                     output_filename: str = "core_metrics_comparison.png"):
        """Create comparison visualization for the three core metrics"""
        
        core_metrics = ["go_out_rate", "infected_peak_day", "total_cases"]
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        fig.suptitle("核心指標比較：政策語境對疫情行為的影響", fontsize=16, fontweight='bold')
        
        for i, metric in enumerate(core_metrics):
            if metric not in comparative_analysis:
                continue
                
            ax = axes[i]
            metric_data = comparative_analysis[metric]
            
            # Extract data for plotting
            policies = []
            means = []
            stds = []
            
            for policy, data in metric_data.items():
                if policy not in ["best_policy", "worst_policy", "performance_gap"]:
                    policies.append(policy)
                    means.append(data["mean"])
                    stds.append(data["std"])
            
            # Create bar plot with error bars
            colors = [self.policy_colors.get(policy, "#333333") for policy in policies]
            bars = ax.bar(policies, means, yerr=stds, capsize=5, color=colors, alpha=0.7)
            
            # Highlight best and worst policies
            if "best_policy" in metric_data:
                best_policy = metric_data["best_policy"]
                best_idx = policies.index(best_policy) if best_policy in policies else -1
                if best_idx >= 0:
                    bars[best_idx].set_edgecolor("green")
                    bars[best_idx].set_linewidth(3)
            
            if "worst_policy" in metric_data:
                worst_policy = metric_data["worst_policy"]
                worst_idx = policies.index(worst_policy) if worst_policy in policies else -1
                if worst_idx >= 0:
                    bars[worst_idx].set_edgecolor("red")
                    bars[worst_idx].set_linewidth(3)
            
            # Formatting
            ax.set_title(self.metric_display_names.get(metric, metric), fontsize=14, fontweight='bold')
            ax.set_xlabel("政策語境", fontsize=12)
            ax.tick_params(axis='x', rotation=45)
            ax.grid(True, alpha=0.3)
            
            # Add value labels on bars
            for bar, mean, std in zip(bars, means, stds):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + std + 0.01,
                       f'{mean:.3f}', ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, output_filename), dpi=300, bbox_inches='tight')
        plt.close()
        
        return os.path.join(self.output_dir, output_filename)
    
    def create_time_series_comparison(self, policy_results: Dict[str, any], 
                                    output_filename: str = "time_series_comparison.png"):
        """Create time series comparison across policy styles"""
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle("時間序列比較：不同政策語境的動態效果", fontsize=16, fontweight='bold')
        
        # Metrics to plot
        metrics_to_plot = [
            ("go_out_rate", "外出工作率"),
            ("infected_peak_day", "每日新增感染"),
            ("mask_wearing_rate", "戴口罩比例"),
            ("behavioral_change_rate", "行為變化率")
        ]
        
        for idx, (metric, title) in enumerate(metrics_to_plot):
            ax = axes[idx // 2, idx % 2]
            
            # Plot time series for each policy
            for policy_style, policy_data in policy_results.items():
                if "individual_runs" not in policy_data:
                    continue
                
                # Aggregate time series data from individual runs
                time_series_data = self._aggregate_time_series(policy_data["individual_runs"], metric)
                
                if time_series_data is not None:
                    days = range(len(time_series_data))
                    ax.plot(days, time_series_data, 
                           label=policy_style, 
                           color=self.policy_colors.get(policy_style, "#333333"),
                           linewidth=2, alpha=0.8)
            
            ax.set_title(title, fontsize=14, fontweight='bold')
            ax.set_xlabel("模擬天數", fontsize=12)
            ax.set_ylabel(title, fontsize=12)
            ax.legend()
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, output_filename), dpi=300, bbox_inches='tight')
        plt.close()
        
        return os.path.join(self.output_dir, output_filename)
    
    def create_semantic_analysis_visualization(self, semantic_analysis: Dict[str, any], 
                                             output_filename: str = "semantic_analysis.png"):
        """Create visualization for semantic analysis results"""
        
        if not semantic_analysis or "semantic_indicators" not in semantic_analysis:
            return None
        
        indicators_df = semantic_analysis["semantic_indicators"]
        
        if indicators_df.empty:
            return None
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle("語言分析結果：語意線索與行為變化", fontsize=16, fontweight='bold')
        
        # 1. Semantic categories distribution
        ax1 = axes[0, 0]
        category_counts = indicators_df['category'].value_counts()
        colors = plt.cm.Set3(np.linspace(0, 1, len(category_counts)))
        
        bars = ax1.bar(category_counts.index, category_counts.values, color=colors, alpha=0.7)
        ax1.set_title("語意類別分佈", fontsize=14, fontweight='bold')
        ax1.set_xlabel("語意類別", fontsize=12)
        ax1.set_ylabel("出現次數", fontsize=12)
        ax1.tick_params(axis='x', rotation=45)
        
        # Add value labels
        for bar, count in zip(bars, category_counts.values):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                    f'{count}', ha='center', va='bottom', fontsize=10)
        
        # 2. Confidence distribution by category
        ax2 = axes[0, 1]
        sns.boxplot(data=indicators_df, x='category', y='confidence', ax=ax2)
        ax2.set_title("各類別信心指數分佈", fontsize=14, fontweight='bold')
        ax2.set_xlabel("語意類別", fontsize=12)
        ax2.set_ylabel("信心指數", fontsize=12)
        ax2.tick_params(axis='x', rotation=45)
        
        # 3. Temporal evolution of semantic indicators
        ax3 = axes[1, 0]
        daily_indicators = indicators_df.groupby(['day', 'category']).size().unstack(fill_value=0)
        
        for category in daily_indicators.columns:
            ax3.plot(daily_indicators.index, daily_indicators[category], 
                    label=category, linewidth=2, alpha=0.8)
        
        ax3.set_title("語意指標時間演變", fontsize=14, fontweight='bold')
        ax3.set_xlabel("模擬天數", fontsize=12)
        ax3.set_ylabel("指標數量", fontsize=12)
        ax3.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        ax3.grid(True, alpha=0.3)
        
        # 4. Correlation analysis (if available)
        ax4 = axes[1, 1]
        if "correlation_analysis" in semantic_analysis:
            correlation_data = semantic_analysis["correlation_analysis"]
            
            if "most_predictive_patterns" in correlation_data:
                predictive_patterns = correlation_data["most_predictive_patterns"]
                
                if not predictive_patterns.empty:
                    # Create heatmap of predictive patterns
                    pivot_data = predictive_patterns.pivot(
                        index='indicator_category', 
                        columns='transition_type', 
                        values='frequency'
                    ).fillna(0)
                    
                    sns.heatmap(pivot_data, annot=True, fmt='.0f', cmap='YlOrRd', ax=ax4)
                    ax4.set_title("語言指標預測行為變化", fontsize=14, fontweight='bold')
                    ax4.set_xlabel("行為變化類型", fontsize=12)
                    ax4.set_ylabel("語言指標類別", fontsize=12)
                else:
                    ax4.text(0.5, 0.5, "無預測模式數據", ha='center', va='center', 
                            transform=ax4.transAxes, fontsize=12)
            else:
                ax4.text(0.5, 0.5, "無關聯分析數據", ha='center', va='center', 
                        transform=ax4.transAxes, fontsize=12)
        else:
            ax4.text(0.5, 0.5, "無語意分析數據", ha='center', va='center', 
                    transform=ax4.transAxes, fontsize=12)
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, output_filename), dpi=300, bbox_inches='tight')
        plt.close()
        
        return os.path.join(self.output_dir, output_filename)
    
    def create_statistical_significance_plot(self, statistical_analysis: Dict[str, any], 
                                           output_filename: str = "statistical_significance.png"):
        """Create visualization for statistical significance results"""
        
        if "statistical_significance" not in statistical_analysis:
            return None
        
        significance_data = statistical_analysis["statistical_significance"]
        
        fig, axes = plt.subplots(2, 1, figsize=(14, 10))
        fig.suptitle("統計顯著性分析", fontsize=16, fontweight='bold')
        
        # 1. Significance heatmap
        ax1 = axes[0]
        
        # Create significance matrix
        metrics = list(significance_data.keys())
        significance_matrix = []
        
        for metric in metrics:
            metric_data = significance_data[metric]
            significance_matrix.append([
                1 if metric_data.get("overall_significance", False) else 0,
                len(metric_data.get("significant_comparisons", [])),
                len(metric_data.get("non_significant_comparisons", []))
            ])
        
        significance_df = pd.DataFrame(
            significance_matrix,
            index=[self.metric_display_names.get(m, m) for m in metrics],
            columns=["整體顯著", "顯著比較數", "非顯著比較數"]
        )
        
        sns.heatmap(significance_df, annot=True, fmt='.0f', cmap='RdYlBu_r', ax=ax1)
        ax1.set_title("統計顯著性摘要", fontsize=14, fontweight='bold')
        ax1.set_xlabel("統計測試類型", fontsize=12)
        ax1.set_ylabel("指標", fontsize=12)
        
        # 2. Effect sizes comparison
        ax2 = axes[1]
        
        if "effect_sizes" in statistical_analysis:
            effect_sizes = statistical_analysis["effect_sizes"]
            
            # Prepare data for effect size visualization
            effect_data = []
            for metric, metric_effects in effect_sizes.items():
                for comparison, effect_info in metric_effects.items():
                    effect_data.append({
                        "metric": self.metric_display_names.get(metric, metric),
                        "comparison": comparison.replace("_vs_", " vs "),
                        "effect_size": abs(effect_info["cohens_d"]),
                        "magnitude": effect_info["magnitude"]
                    })
            
            if effect_data:
                effect_df = pd.DataFrame(effect_data)
                
                # Create grouped bar plot
                comparison_groups = effect_df["comparison"].unique()
                x_pos = np.arange(len(comparison_groups))
                
                metrics_in_effects = effect_df["metric"].unique()
                colors = plt.cm.Set2(np.linspace(0, 1, len(metrics_in_effects)))
                
                bar_width = 0.15
                for i, metric in enumerate(metrics_in_effects):
                    metric_data = effect_df[effect_df["metric"] == metric]
                    effect_values = []
                    
                    for comp in comparison_groups:
                        comp_data = metric_data[metric_data["comparison"] == comp]
                        effect_values.append(comp_data["effect_size"].iloc[0] if not comp_data.empty else 0)
                    
                    ax2.bar(x_pos + i * bar_width, effect_values, bar_width, 
                           label=metric, color=colors[i], alpha=0.8)
                
                ax2.set_title("效應量比較 (Cohen's d)", fontsize=14, fontweight='bold')
                ax2.set_xlabel("政策比較", fontsize=12)
                ax2.set_ylabel("效應量", fontsize=12)
                ax2.set_xticks(x_pos + bar_width * (len(metrics_in_effects) - 1) / 2)
                ax2.set_xticklabels(comparison_groups, rotation=45, ha='right')
                ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
                ax2.grid(True, alpha=0.3)
                
                # Add effect size interpretation lines
                ax2.axhline(y=0.2, color='green', linestyle='--', alpha=0.5, label='小效應')
                ax2.axhline(y=0.5, color='orange', linestyle='--', alpha=0.5, label='中效應')
                ax2.axhline(y=0.8, color='red', linestyle='--', alpha=0.5, label='大效應')
        
        plt.tight_layout()
        plt.savefig(os.path.join(self.output_dir, output_filename), dpi=300, bbox_inches='tight')
        plt.close()
        
        return os.path.join(self.output_dir, output_filename)
    
    def create_comprehensive_dashboard(self, comprehensive_results: Dict[str, any], 
                                     output_filename: str = "comprehensive_dashboard.png"):
        """Create a comprehensive dashboard with all key visualizations"""
        
        fig = plt.figure(figsize=(20, 16))
        gs = fig.add_gridspec(4, 4, hspace=0.3, wspace=0.3)
        
        fig.suptitle("語言驅動疫情模擬：綜合分析儀表板", fontsize=20, fontweight='bold')
        
        # 1. Core metrics comparison (top row)
        ax1 = fig.add_subplot(gs[0, :2])
        ax2 = fig.add_subplot(gs[0, 2:])
        
        # Create mini versions of core metrics
        comparative_analysis = comprehensive_results.get("comparative_analysis", {})
        self._create_mini_core_metrics(ax1, ax2, comparative_analysis)
        
        # 2. Time series trends (second row)
        ax3 = fig.add_subplot(gs[1, :2])
        ax4 = fig.add_subplot(gs[1, 2:])
        
        policy_results = comprehensive_results.get("policy_results", {})
        self._create_mini_time_series(ax3, ax4, policy_results)
        
        # 3. Semantic analysis (third row)
        ax5 = fig.add_subplot(gs[2, :2])
        ax6 = fig.add_subplot(gs[2, 2:])
        
        # Get semantic analysis from any available policy
        semantic_analysis = None
        for policy_data in policy_results.values():
            if "semantic_analysis" in policy_data:
                semantic_analysis = policy_data["semantic_analysis"]
                break
        
        self._create_mini_semantic_analysis(ax5, ax6, semantic_analysis)
        
        # 4. Statistical summary (bottom row)
        ax7 = fig.add_subplot(gs[3, :])
        
        statistical_analysis = comprehensive_results.get("statistical_analysis", {})
        self._create_mini_statistical_summary(ax7, statistical_analysis)
        
        # Add timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        fig.text(0.99, 0.01, f"Generated: {timestamp}", ha='right', va='bottom', 
                fontsize=8, alpha=0.7)
        
        plt.savefig(os.path.join(self.output_dir, output_filename), dpi=300, bbox_inches='tight')
        plt.close()
        
        return os.path.join(self.output_dir, output_filename)
    
    def _aggregate_time_series(self, individual_runs: List[Dict], metric: str) -> Optional[List[float]]:
        """Aggregate time series data from individual runs"""
        time_series_data = []
        
        for run in individual_runs:
            if not run.get("success", False):
                continue
            
            # Try to load time series data from the run
            output_dir = run.get("output_dir", "")
            if not output_dir:
                continue
            
            # Load appropriate data file based on metric
            if metric in ["go_out_rate", "mask_wearing_rate", "behavioral_change_rate"]:
                data_file = os.path.join(output_dir, "daily_behavior_metrics.csv")
            else:
                data_file = os.path.join(output_dir, "epidemic_seird_dynamics.csv")
            
            if os.path.exists(data_file):
                try:
                    df = pd.read_csv(data_file)
                    if metric == "go_out_rate" and "go_out_rate" in df.columns:
                        time_series_data.append(df["go_out_rate"].values)
                    elif metric == "mask_wearing_rate" and "mask_rate" in df.columns:
                        time_series_data.append(df["mask_rate"].values)
                    elif metric == "infected_peak_day" and "infected" in df.columns:
                        time_series_data.append(df["infected"].values)
                except Exception:
                    continue
        
        if not time_series_data:
            return None
        
        # Average across runs
        min_length = min(len(series) for series in time_series_data)
        averaged_series = []
        
        for i in range(min_length):
            day_values = [series[i] for series in time_series_data]
            averaged_series.append(np.mean(day_values))
        
        return averaged_series
    
    def _create_mini_core_metrics(self, ax1, ax2, comparative_analysis):
        """Create mini version of core metrics comparison"""
        # Implementation for mini core metrics visualization
        ax1.text(0.5, 0.5, "核心指標比較", ha='center', va='center', 
                transform=ax1.transAxes, fontsize=12, fontweight='bold')
        ax2.text(0.5, 0.5, "政策效果排名", ha='center', va='center', 
                transform=ax2.transAxes, fontsize=12, fontweight='bold')
    
    def _create_mini_time_series(self, ax1, ax2, policy_results):
        """Create mini version of time series comparison"""
        ax1.text(0.5, 0.5, "時間序列趨勢", ha='center', va='center', 
                transform=ax1.transAxes, fontsize=12, fontweight='bold')
        ax2.text(0.5, 0.5, "動態變化模式", ha='center', va='center', 
                transform=ax2.transAxes, fontsize=12, fontweight='bold')
    
    def _create_mini_semantic_analysis(self, ax1, ax2, semantic_analysis):
        """Create mini version of semantic analysis"""
        ax1.text(0.5, 0.5, "語言指標分析", ha='center', va='center', 
                transform=ax1.transAxes, fontsize=12, fontweight='bold')
        ax2.text(0.5, 0.5, "行為預測模式", ha='center', va='center', 
                transform=ax2.transAxes, fontsize=12, fontweight='bold')
    
    def _create_mini_statistical_summary(self, ax, statistical_analysis):
        """Create mini version of statistical summary"""
        ax.text(0.5, 0.5, "統計顯著性摘要", ha='center', va='center', 
                transform=ax.transAxes, fontsize=12, fontweight='bold')
    
    def generate_all_visualizations(self, comprehensive_results: Dict[str, any]) -> List[str]:
        """Generate all visualizations and return list of file paths"""
        
        generated_files = []
        
        try:
            # 1. Core metrics comparison
            if "comparative_analysis" in comprehensive_results:
                file_path = self.create_core_metrics_comparison(
                    comprehensive_results["comparative_analysis"]
                )
                generated_files.append(file_path)
            
            # 2. Time series comparison
            if "policy_results" in comprehensive_results:
                file_path = self.create_time_series_comparison(
                    comprehensive_results["policy_results"]
                )
                generated_files.append(file_path)
            
            # 3. Semantic analysis
            # Look for semantic analysis in any policy results
            for policy_data in comprehensive_results.get("policy_results", {}).values():
                if "semantic_analysis" in policy_data:
                    file_path = self.create_semantic_analysis_visualization(
                        policy_data["semantic_analysis"]
                    )
                    if file_path:
                        generated_files.append(file_path)
                    break
            
            # 4. Statistical significance
            if "statistical_analysis" in comprehensive_results:
                file_path = self.create_statistical_significance_plot(
                    comprehensive_results["statistical_analysis"]
                )
                if file_path:
                    generated_files.append(file_path)
            
            # 5. Comprehensive dashboard
            file_path = self.create_comprehensive_dashboard(comprehensive_results)
            generated_files.append(file_path)
            
        except Exception as e:
            print(f"Error generating visualizations: {e}")
        
        return generated_files