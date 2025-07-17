"""
Semantic analysis module for extracting linguistic indicators from agent reflections.
Based on professor's suggestion to track semantic clues before behavioral changes.
"""

import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from models.memory import MemoryItem
import pandas as pd

@dataclass
class SemanticIndicator:
    """Represents a semantic indicator found in agent language"""
    agent_id: int
    day: int
    hour: int
    category: str  # 'worry', 'risk_assessment', 'avoidance', 'social_pressure', etc.
    text: str
    confidence: float
    memory_type: str

class SemanticAnalyzer:
    """
    Analyzes agent reflections for semantic indicators that predict behavioral changes.
    Focuses on language patterns that precede go_out, wear_mask, stay_home decisions.
    """
    
    def __init__(self):
        # Define semantic patterns for different categories
        self.semantic_patterns = {
            'worry': {
                'chinese': [
                    r'我擔心|我害怕|我恐怕|我怕|令人擔憂|讓我不安|使我憂慮',
                    r'焦慮|不安|緊張|恐懼|憂鬱|心情沉重',
                    r'我很不安|心情不好|感到壓力|感到恐懼'
                ],
                'english': [
                    r'I worry|I\'m worried|I fear|I\'m afraid|I\'m concerned|anxious|nervous',
                    r'worrying|concerning|frightening|stressful|overwhelming',
                    r'makes me nervous|feel anxious|feel scared|feel stressed'
                ]
            },
            'risk_assessment': {
                'chinese': [
                    r'風險.*高|風險.*增加|風險.*上升|危險.*增加|更加危險',
                    r'情況.*嚴重|情況.*惡化|疫情.*嚴重|病例.*增加',
                    r'傳染.*快|感染.*多|病毒.*危險|疫情.*嚴峻'
                ],
                'english': [
                    r'risk.*high|risk.*increase|risk.*rising|danger.*increase|more dangerous',
                    r'situation.*serious|situation.*worse|epidemic.*serious|cases.*increase',
                    r'transmission.*fast|infection.*many|virus.*dangerous|outbreak.*severe'
                ]
            },
            'avoidance_intention': {
                'chinese': [
                    r'還是不要出門|最好不要出去|不想出門|決定不出去|打算待在家',
                    r'避免外出|減少外出|儘量不出門|盡可能待在家',
                    r'取消.*計畫|改變.*計畫|決定留在家|選擇待在家'
                ],
                'english': [
                    r'better not go out|don\'t want to go out|decide not to go|plan to stay home',
                    r'avoid going out|reduce going out|try not to go out|stay home as much as possible',
                    r'cancel.*plan|change.*plan|decide to stay|choose to stay'
                ]
            },
            'social_pressure': {
                'chinese': [
                    r'別人.*戴口罩|大家.*戴口罩|社會.*壓力|同事.*建議|朋友.*說',
                    r'政府.*建議|政府.*要求|官方.*建議|新聞.*說',
                    r'周圍.*人|其他.*人|鄰居.*說|家人.*建議'
                ],
                'english': [
                    r'others.*wear mask|everyone.*wear mask|social.*pressure|colleague.*suggest|friend.*said',
                    r'government.*suggest|government.*require|official.*recommend|news.*said',
                    r'people around|other people|neighbor.*said|family.*suggest'
                ]
            },
            'economic_concern': {
                'chinese': [
                    r'需要工作|必須工作|賺錢|收入|經濟.*壓力|生活.*費用',
                    r'付房租|付帳單|養家|經濟.*困難|沒錢|缺錢',
                    r'工作.*重要|收入.*需要|經濟.*考慮'
                ],
                'english': [
                    r'need to work|must work|earn money|income|economic.*pressure|living.*cost',
                    r'pay rent|pay bills|support family|economic.*difficulty|no money|lack money',
                    r'work.*important|income.*need|economic.*consideration'
                ]
            }
        }
    
    def extract_semantic_indicators(self, memories: List[MemoryItem], agent_id: int) -> List[SemanticIndicator]:
        """
        Extract semantic indicators from agent memories.
        Focus on 'thought' and 'reflection' memory types.
        """
        indicators = []
        
        for memory in memories:
            if memory.memory_type in ['thought', 'reflection']:
                text = memory.content.lower()
                
                # Check each semantic category
                for category, patterns in self.semantic_patterns.items():
                    # Check both Chinese and English patterns
                    for language, pattern_list in patterns.items():
                        for pattern in pattern_list:
                            matches = re.findall(pattern, text, re.IGNORECASE)
                            if matches:
                                # Calculate confidence based on pattern strength
                                confidence = self._calculate_confidence(pattern, text)
                                
                                indicator = SemanticIndicator(
                                    agent_id=agent_id,
                                    day=memory.day,
                                    hour=memory.hour,
                                    category=category,
                                    text=memory.content,
                                    confidence=confidence,
                                    memory_type=memory.memory_type
                                )
                                indicators.append(indicator)
        
        return indicators
    
    def _calculate_confidence(self, pattern: str, text: str) -> float:
        """Calculate confidence score based on pattern match strength"""
        matches = re.findall(pattern, text, re.IGNORECASE)
        if not matches:
            return 0.0
        
        # Base confidence
        confidence = 0.7
        
        # Adjust based on number of matches
        confidence += min(len(matches) * 0.1, 0.3)
        
        # Adjust based on text length (longer = more context = higher confidence)
        if len(text) > 50:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def analyze_behavioral_transitions(self, agent_memories: Dict[int, List[MemoryItem]], 
                                    behavioral_history: pd.DataFrame) -> Dict[str, any]:
        """
        Analyze the relationship between semantic indicators and behavioral changes.
        
        Args:
            agent_memories: Dictionary mapping agent_id to their memories
            behavioral_history: DataFrame with columns: agent_id, day, go_out, wear_mask
            
        Returns:
            Analysis results showing correlation between language and behavior
        """
        analysis_results = {
            'semantic_indicators': [],
            'behavioral_transitions': [],
            'correlation_analysis': {}
        }
        
        # Extract semantic indicators for all agents
        all_indicators = []
        for agent_id, memories in agent_memories.items():
            indicators = self.extract_semantic_indicators(memories, agent_id)
            all_indicators.extend(indicators)
        
        # Convert to DataFrame for easier analysis
        indicators_df = pd.DataFrame([
            {
                'agent_id': ind.agent_id,
                'day': ind.day,
                'hour': ind.hour,
                'category': ind.category,
                'confidence': ind.confidence,
                'text': ind.text
            }
            for ind in all_indicators
        ])
        
        # Analyze behavioral transitions
        behavioral_transitions = self._identify_behavioral_transitions(behavioral_history)
        
        # Correlate semantic indicators with behavioral changes
        correlation_results = self._correlate_language_and_behavior(
            indicators_df, behavioral_transitions
        )
        
        analysis_results['semantic_indicators'] = indicators_df
        analysis_results['behavioral_transitions'] = behavioral_transitions
        analysis_results['correlation_analysis'] = correlation_results
        
        return analysis_results
    
    def _identify_behavioral_transitions(self, behavioral_history: pd.DataFrame) -> pd.DataFrame:
        """Identify when agents change their behavior (go_out, wear_mask)"""
        transitions = []
        
        for agent_id in behavioral_history['agent_id'].unique():
            agent_data = behavioral_history[behavioral_history['agent_id'] == agent_id].sort_values('day')
            
            for i in range(1, len(agent_data)):
                prev_day = agent_data.iloc[i-1]
                curr_day = agent_data.iloc[i]
                
                # Check for go_out transition
                if prev_day['go_out'] != curr_day['go_out']:
                    transitions.append({
                        'agent_id': agent_id,
                        'day': curr_day['day'],
                        'transition_type': 'go_out',
                        'from_value': prev_day['go_out'],
                        'to_value': curr_day['go_out']
                    })
                
                # Check for wear_mask transition
                if prev_day['wear_mask'] != curr_day['wear_mask']:
                    transitions.append({
                        'agent_id': agent_id,
                        'day': curr_day['day'],
                        'transition_type': 'wear_mask',
                        'from_value': prev_day['wear_mask'],
                        'to_value': curr_day['wear_mask']
                    })
        
        return pd.DataFrame(transitions)
    
    def _correlate_language_and_behavior(self, indicators_df: pd.DataFrame, 
                                       transitions_df: pd.DataFrame) -> Dict[str, any]:
        """Correlate semantic indicators with behavioral transitions"""
        correlation_results = {}
        
        if indicators_df.empty or transitions_df.empty:
            return correlation_results
        
        # For each transition, look for semantic indicators in the previous 24 hours
        predictive_indicators = []
        
        for _, transition in transitions_df.iterrows():
            agent_id = transition['agent_id']
            transition_day = transition['day']
            
            # Look for indicators in the day before the transition
            relevant_indicators = indicators_df[
                (indicators_df['agent_id'] == agent_id) &
                (indicators_df['day'] >= transition_day - 1) &
                (indicators_df['day'] <= transition_day)
            ]
            
            for _, indicator in relevant_indicators.iterrows():
                predictive_indicators.append({
                    'agent_id': agent_id,
                    'transition_day': transition_day,
                    'transition_type': transition['transition_type'],
                    'from_value': transition['from_value'],
                    'to_value': transition['to_value'],
                    'indicator_category': indicator['category'],
                    'indicator_day': indicator['day'],
                    'confidence': indicator['confidence'],
                    'text': indicator['text']
                })
        
        predictive_df = pd.DataFrame(predictive_indicators)
        
        if not predictive_df.empty:
            # Calculate correlation statistics
            correlation_results['predictive_indicators'] = predictive_df
            
            # Count indicators by category and transition type
            category_counts = predictive_df.groupby(['indicator_category', 'transition_type']).size().reset_index(name='count')
            correlation_results['category_transition_counts'] = category_counts
            
            # Calculate average confidence by category
            avg_confidence = predictive_df.groupby('indicator_category')['confidence'].mean().reset_index()
            correlation_results['average_confidence_by_category'] = avg_confidence
            
            # Find most predictive patterns
            most_predictive = predictive_df.groupby(['indicator_category', 'transition_type']).agg({
                'confidence': 'mean',
                'agent_id': 'count'
            }).reset_index()
            most_predictive.columns = ['indicator_category', 'transition_type', 'avg_confidence', 'frequency']
            correlation_results['most_predictive_patterns'] = most_predictive.sort_values('frequency', ascending=False)
        
        return correlation_results
    
    def generate_semantic_summary(self, analysis_results: Dict[str, any]) -> str:
        """Generate a human-readable summary of the semantic analysis"""
        summary = []
        summary.append("=== 語言驅動行為分析報告 ===\n")
        
        indicators_df = analysis_results.get('semantic_indicators', pd.DataFrame())
        correlation_results = analysis_results.get('correlation_analysis', {})
        
        if not indicators_df.empty:
            # Overall statistics
            total_indicators = len(indicators_df)
            unique_agents = indicators_df['agent_id'].nunique()
            avg_confidence = indicators_df['confidence'].mean()
            
            summary.append(f"總語意指標數量: {total_indicators}")
            summary.append(f"涉及代理人數: {unique_agents}")
            summary.append(f"平均信心指數: {avg_confidence:.3f}\n")
            
            # Category distribution
            category_counts = indicators_df['category'].value_counts()
            summary.append("語意類別分佈:")
            for category, count in category_counts.items():
                summary.append(f"  {category}: {count} 次")
            summary.append("")
            
            # Predictive patterns
            if 'most_predictive_patterns' in correlation_results:
                predictive_patterns = correlation_results['most_predictive_patterns']
                if not predictive_patterns.empty:
                    summary.append("最具預測性的語言模式:")
                    for _, pattern in predictive_patterns.head(5).iterrows():
                        summary.append(f"  {pattern['indicator_category']} → {pattern['transition_type']}: "
                                     f"{pattern['frequency']} 次 (信心: {pattern['avg_confidence']:.3f})")
                    summary.append("")
        
        return "\n".join(summary)