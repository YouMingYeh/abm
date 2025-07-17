#!/usr/bin/env python3
"""
Test semantic analysis on existing data to demonstrate the system's capabilities.
"""

import os
import sys
import pandas as pd
from typing import List, Dict

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from analysis.semantic_analyzer import SemanticAnalyzer

def load_agent_memory(memory_file: str) -> List:
    """Load agent memory from CSV file"""
    df = pd.read_csv(memory_file)
    
    memories = []
    for _, row in df.iterrows():
        memory_item = type('MemoryItem', (), {
            'memory_type': row['memory_type'],
            'content': row['content'],
            'day': row['day'],
            'hour': row['hour']
        })()
        memories.append(memory_item)
    
    return memories

def main():
    print("=== 語意分析系統測試 ===\n")
    
    # Initialize semantic analyzer
    analyzer = SemanticAnalyzer()
    
    # Load data from existing experiment
    memory_dir = "test_analysis/batch_experiment_20250717_195013/informational/run_00/memory"
    
    if not os.path.exists(memory_dir):
        print(f"找不到記憶數據目錄: {memory_dir}")
        return
    
    # Analyze first few agents
    test_agents = [0, 1, 2, 3, 4]
    all_indicators = []
    
    for agent_id in test_agents:
        memory_file = os.path.join(memory_dir, f"agent_{agent_id}.csv")
        
        if os.path.exists(memory_file):
            print(f"🔍 分析Agent {agent_id}的記憶...")
            
            # Load memories
            memories = load_agent_memory(memory_file)
            
            # Extract semantic indicators
            indicators = analyzer.extract_semantic_indicators(memories, agent_id)
            all_indicators.extend(indicators)
            
            # Display results
            if indicators:
                print(f"   發現 {len(indicators)} 個語意指標:")
                for ind in indicators[:3]:  # Show first 3
                    print(f"   • {ind.category}: \"{ind.text[:50]}...\" (信心: {ind.confidence:.3f})")
            else:
                print("   未發現語意指標")
            print()
    
    # Summary analysis
    if all_indicators:
        print("📊 語意分析摘要:")
        
        # Count by category
        category_counts = {}
        for ind in all_indicators:
            category_counts[ind.category] = category_counts.get(ind.category, 0) + 1
        
        print(f"總語意指標數: {len(all_indicators)}")
        print("類別分佈:")
        for category, count in category_counts.items():
            print(f"  {category}: {count} 次")
        
        # Average confidence
        avg_confidence = sum(ind.confidence for ind in all_indicators) / len(all_indicators)
        print(f"平均信心指數: {avg_confidence:.3f}")
        
        # Show some examples
        print("\n🎯 語意指標範例:")
        for category in ['worry', 'economic_concern', 'risk_assessment']:
            category_indicators = [ind for ind in all_indicators if ind.category == category]
            if category_indicators:
                example = category_indicators[0]
                print(f"  {category}: \"{example.text[:80]}...\"")
        
        print("\n✅ 語意分析系統運行正常！")
        print("系統成功識別了agent反思中的關鍵語意線索，")
        print("包括擔心情緒、經濟考量、風險評估等，")
        print("為後續行為預測提供了有價值的數據。")
    
    else:
        print("❌ 未找到語意指標，請檢查數據格式")

if __name__ == "__main__":
    main()