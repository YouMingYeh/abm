"""
Core metrics definitions for epidemic simulation analysis.
Implements the three key comparison metrics suggested by the professor.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class MetricType(Enum):
    """Types of metrics for analysis"""
    BEHAVIORAL = "behavioral"
    EPIDEMIOLOGICAL = "epidemiological"
    LINGUISTIC = "linguistic"
    ECONOMIC = "economic"

@dataclass
class MetricDefinition:
    """Definition of a single metric"""
    name: str
    description: str
    metric_type: MetricType
    unit: str
    calculation_method: str
    optimal_direction: str  # 'higher', 'lower', 'moderate'
    interpretation: str
    
class CoreMetrics:
    """
    Defines and calculates the core comparison metrics as suggested by the professor:
    1. go-out rate (外出率)
    2. infected peak day (感染高峰日)
    3. total cases (總感染數)
    
    Plus additional metrics for comprehensive analysis.
    """
    
    def __init__(self):
        self.metrics_definitions = self._define_core_metrics()
    
    def _define_core_metrics(self) -> Dict[str, MetricDefinition]:
        """Define the core metrics for analysis"""
        return {
            # Primary metrics suggested by professor
            "go_out_rate": MetricDefinition(
                name="go_out_rate",
                description="每日外出工作的代理人比例",
                metric_type=MetricType.BEHAVIORAL,
                unit="比例 (0-1)",
                calculation_method="daily_go_out_agents / total_agents",
                optimal_direction="balanced",  # 需要平衡經濟與健康
                interpretation="反映經濟活動與健康風險的權衡決策"
            ),
            
            "infected_peak_day": MetricDefinition(
                name="infected_peak_day",
                description="感染人數達到高峰的日期",
                metric_type=MetricType.EPIDEMIOLOGICAL,
                unit="天數",
                calculation_method="argmax(daily_infected_count)",
                optimal_direction="later",  # 延後高峰可爭取時間
                interpretation="疫情傳播速度的重要指標，影響醫療資源配置"
            ),
            
            "total_cases": MetricDefinition(
                name="total_cases",
                description="模擬期間累積感染總數",
                metric_type=MetricType.EPIDEMIOLOGICAL,
                unit="人數",
                calculation_method="sum(daily_new_infections)",
                optimal_direction="lower",  # 越低越好
                interpretation="反映政策對疫情整體控制效果"
            ),
            
            # Additional behavioral metrics
            "mask_wearing_rate": MetricDefinition(
                name="mask_wearing_rate",
                description="戴口罩的代理人比例",
                metric_type=MetricType.BEHAVIORAL,
                unit="比例 (0-1)",
                calculation_method="daily_mask_wearing_agents / total_agents",
                optimal_direction="higher",  # 防護措施越多越好
                interpretation="個人防護行為採用程度"
            ),
            
            "behavioral_change_rate": MetricDefinition(
                name="behavioral_change_rate",
                description="代理人行為改變的頻率",
                metric_type=MetricType.BEHAVIORAL,
                unit="變化率/天",
                calculation_method="sum(daily_behavior_changes) / simulation_days",
                optimal_direction="moderate",  # 適度反應最佳
                interpretation="政策對行為影響的敏感度指標"
            ),
            
            # Linguistic metrics
            "semantic_anxiety_level": MetricDefinition(
                name="semantic_anxiety_level",
                description="語言表達中的焦慮程度",
                metric_type=MetricType.LINGUISTIC,
                unit="信心指數 (0-1)",
                calculation_method="avg(worry_indicators_confidence)",
                optimal_direction="lower",  # 較低焦慮較好
                interpretation="政策溝通對心理狀態的影響"
            ),
            
            "policy_responsiveness": MetricDefinition(
                name="policy_responsiveness",
                description="對政策訊息的語言反應強度",
                metric_type=MetricType.LINGUISTIC,
                unit="反應強度指數",
                calculation_method="correlation(policy_messages, agent_responses)",
                optimal_direction="moderate",  # 適度反應最佳
                interpretation="政策溝通效果的量化指標"
            ),
            
            # Economic metrics
            "economic_activity_index": MetricDefinition(
                name="economic_activity_index",
                description="經濟活動水平指標",
                metric_type=MetricType.ECONOMIC,
                unit="活動指數",
                calculation_method="weighted_sum(go_out_rate, work_hours, interactions)",
                optimal_direction="higher",  # 維持經濟活動
                interpretation="疫情期間經濟活動維持程度"
            ),
            
            "health_economic_balance": MetricDefinition(
                name="health_economic_balance",
                description="健康保護與經濟需求的平衡指標",
                metric_type=MetricType.ECONOMIC,
                unit="平衡指數",
                calculation_method="health_protection_score / economic_cost_score",
                optimal_direction="higher",  # 更好的平衡
                interpretation="政策在健康與經濟間的權衡效果"
            )
        }
    
    def calculate_go_out_rate(self, daily_behavior_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate go-out rate metrics"""
        if daily_behavior_data.empty:
            return {"mean": 0.0, "std": 0.0, "trend": 0.0}
        
        # Calculate daily go-out rates
        daily_rates = daily_behavior_data.groupby('day')['go_out'].mean()
        
        # Calculate trend (linear regression slope)
        days = np.arange(len(daily_rates))
        trend = np.polyfit(days, daily_rates, 1)[0] if len(daily_rates) > 1 else 0.0
        
        return {
            "mean": daily_rates.mean(),
            "std": daily_rates.std(),
            "trend": trend,
            "initial_rate": daily_rates.iloc[0] if len(daily_rates) > 0 else 0.0,
            "final_rate": daily_rates.iloc[-1] if len(daily_rates) > 0 else 0.0,
            "min_rate": daily_rates.min(),
            "max_rate": daily_rates.max()
        }
    
    def calculate_infected_peak_day(self, epidemic_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate infected peak day metrics"""
        if epidemic_data.empty or 'infected' not in epidemic_data.columns:
            return {"peak_day": 0, "peak_value": 0, "days_to_peak": 0}
        
        # Find peak day
        peak_day = epidemic_data['infected'].idxmax()
        peak_value = epidemic_data['infected'].max()
        
        # Calculate secondary metrics
        total_days = len(epidemic_data)
        days_to_peak = peak_day + 1  # Convert from 0-indexed
        
        # Calculate peak sharpness (rate of increase to peak)
        if peak_day > 0:
            peak_sharpness = peak_value / peak_day
        else:
            peak_sharpness = peak_value
        
        return {
            "peak_day": peak_day,
            "peak_value": peak_value,
            "days_to_peak": days_to_peak,
            "peak_sharpness": peak_sharpness,
            "relative_peak_day": peak_day / total_days if total_days > 0 else 0
        }
    
    def calculate_total_cases(self, epidemic_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate total cases metrics"""
        if epidemic_data.empty:
            return {"total_cases": 0, "attack_rate": 0, "case_fatality_rate": 0}
        
        # Calculate total cases (cumulative infected)
        if 'infected' in epidemic_data.columns:
            total_cases = epidemic_data['infected'].sum()
        else:
            total_cases = 0
        
        # Calculate attack rate (assuming population size)
        population_size = epidemic_data.get('susceptible', pd.Series([100])).iloc[0] + \
                         epidemic_data.get('infected', pd.Series([0])).iloc[0]
        attack_rate = total_cases / population_size if population_size > 0 else 0
        
        # Calculate case fatality rate
        total_deaths = epidemic_data.get('dead', pd.Series([0])).iloc[-1] if 'dead' in epidemic_data.columns else 0
        case_fatality_rate = total_deaths / total_cases if total_cases > 0 else 0
        
        return {
            "total_cases": total_cases,
            "attack_rate": attack_rate,
            "case_fatality_rate": case_fatality_rate,
            "total_deaths": total_deaths,
            "final_recovered": epidemic_data.get('recovered', pd.Series([0])).iloc[-1] if 'recovered' in epidemic_data.columns else 0
        }
    
    def calculate_mask_wearing_rate(self, daily_behavior_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate mask wearing rate metrics"""
        if daily_behavior_data.empty:
            return {"mean": 0.0, "std": 0.0, "adoption_speed": 0.0}
        
        # Calculate daily mask wearing rates
        daily_rates = daily_behavior_data.groupby('day')['wear_mask'].mean()
        
        # Calculate adoption speed (how quickly mask wearing increases)
        days = np.arange(len(daily_rates))
        adoption_speed = np.polyfit(days, daily_rates, 1)[0] if len(daily_rates) > 1 else 0.0
        
        return {
            "mean": daily_rates.mean(),
            "std": daily_rates.std(),
            "adoption_speed": adoption_speed,
            "initial_rate": daily_rates.iloc[0] if len(daily_rates) > 0 else 0.0,
            "final_rate": daily_rates.iloc[-1] if len(daily_rates) > 0 else 0.0,
            "max_rate": daily_rates.max()
        }
    
    def calculate_behavioral_change_rate(self, daily_behavior_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate behavioral change rate metrics"""
        if daily_behavior_data.empty:
            return {"mean_changes_per_day": 0.0, "volatility": 0.0}
        
        # Calculate daily behavior changes for each agent
        behavior_changes = []
        
        for agent_id in daily_behavior_data['agent_id'].unique():
            agent_data = daily_behavior_data[daily_behavior_data['agent_id'] == agent_id].sort_values('day')
            
            if len(agent_data) < 2:
                continue
            
            # Count changes in go_out behavior
            go_out_changes = (agent_data['go_out'].diff() != 0).sum()
            
            # Count changes in mask wearing behavior
            mask_changes = (agent_data['wear_mask'].diff() != 0).sum()
            
            total_changes = go_out_changes + mask_changes
            days = len(agent_data)
            
            behavior_changes.append(total_changes / days if days > 0 else 0)
        
        if not behavior_changes:
            return {"mean_changes_per_day": 0.0, "volatility": 0.0}
        
        return {
            "mean_changes_per_day": np.mean(behavior_changes),
            "volatility": np.std(behavior_changes),
            "max_changes_per_day": np.max(behavior_changes),
            "agents_with_changes": len([c for c in behavior_changes if c > 0])
        }
    
    def calculate_semantic_anxiety_level(self, semantic_indicators: pd.DataFrame) -> Dict[str, float]:
        """Calculate semantic anxiety level from linguistic analysis"""
        if semantic_indicators.empty:
            return {"mean_anxiety": 0.0, "anxiety_trend": 0.0}
        
        # Focus on worry and risk_assessment categories
        anxiety_indicators = semantic_indicators[
            semantic_indicators['category'].isin(['worry', 'risk_assessment'])
        ]
        
        if anxiety_indicators.empty:
            return {"mean_anxiety": 0.0, "anxiety_trend": 0.0}
        
        # Calculate daily anxiety levels
        daily_anxiety = anxiety_indicators.groupby('day')['confidence'].mean()
        
        # Calculate anxiety trend
        days = np.arange(len(daily_anxiety))
        anxiety_trend = np.polyfit(days, daily_anxiety, 1)[0] if len(daily_anxiety) > 1 else 0.0
        
        return {
            "mean_anxiety": daily_anxiety.mean(),
            "anxiety_trend": anxiety_trend,
            "max_anxiety": daily_anxiety.max(),
            "anxiety_volatility": daily_anxiety.std(),
            "agents_with_anxiety": anxiety_indicators['agent_id'].nunique()
        }
    
    def calculate_comprehensive_metrics(self, 
                                      daily_behavior_data: pd.DataFrame,
                                      epidemic_data: pd.DataFrame,
                                      semantic_indicators: pd.DataFrame) -> Dict[str, Dict[str, float]]:
        """Calculate all core metrics comprehensively"""
        
        comprehensive_metrics = {}
        
        # Behavioral metrics
        comprehensive_metrics["go_out_rate"] = self.calculate_go_out_rate(daily_behavior_data)
        comprehensive_metrics["mask_wearing_rate"] = self.calculate_mask_wearing_rate(daily_behavior_data)
        comprehensive_metrics["behavioral_change_rate"] = self.calculate_behavioral_change_rate(daily_behavior_data)
        
        # Epidemiological metrics
        comprehensive_metrics["infected_peak_day"] = self.calculate_infected_peak_day(epidemic_data)
        comprehensive_metrics["total_cases"] = self.calculate_total_cases(epidemic_data)
        
        # Linguistic metrics
        comprehensive_metrics["semantic_anxiety_level"] = self.calculate_semantic_anxiety_level(semantic_indicators)
        
        # Economic balance metric
        comprehensive_metrics["health_economic_balance"] = self.calculate_health_economic_balance(
            comprehensive_metrics["go_out_rate"],
            comprehensive_metrics["total_cases"],
            comprehensive_metrics["mask_wearing_rate"]
        )
        
        return comprehensive_metrics
    
    def calculate_health_economic_balance(self, 
                                        go_out_metrics: Dict[str, float],
                                        total_cases_metrics: Dict[str, float],
                                        mask_metrics: Dict[str, float]) -> Dict[str, float]:
        """Calculate health-economic balance indicator"""
        
        # Economic activity score (higher go_out_rate = better economy)
        economic_score = go_out_metrics.get("mean", 0.0)
        
        # Health protection score (lower cases + higher mask use = better health)
        health_score = mask_metrics.get("mean", 0.0) - (total_cases_metrics.get("attack_rate", 0.0))
        
        # Balance score (normalized)
        balance_score = (economic_score + health_score) / 2.0
        
        return {
            "balance_score": balance_score,
            "economic_component": economic_score,
            "health_component": health_score,
            "interpretation": self.interpret_balance_score(balance_score)
        }
    
    def interpret_balance_score(self, score: float) -> str:
        """Interpret the health-economic balance score"""
        if score > 0.7:
            return "良好平衡：經濟活動與健康保護兼顧"
        elif score > 0.5:
            return "中等平衡：某些權衡取捨"
        elif score > 0.3:
            return "困難平衡：顯著權衡壓力"
        else:
            return "失衡狀態：經濟或健康面臨嚴重挑戰"
    
    def get_metric_summary(self) -> pd.DataFrame:
        """Get a summary of all defined metrics"""
        data = []
        for metric_name, metric_def in self.metrics_definitions.items():
            data.append({
                "metric_name": metric_name,
                "description": metric_def.description,
                "type": metric_def.metric_type.value,
                "unit": metric_def.unit,
                "optimal_direction": metric_def.optimal_direction,
                "interpretation": metric_def.interpretation
            })
        
        return pd.DataFrame(data)