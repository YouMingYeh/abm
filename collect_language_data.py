#!/usr/bin/env python3
"""
Language data collection utility for post-hoc semantic analysis.
Collects raw agent language without crude regex processing.
"""

import os
import pandas as pd
from typing import Dict, List
import json
from datetime import datetime

def collect_all_language_data(results_dir: str) -> Dict[str, any]:
    """
    Collect all agent language data from simulation results.
    Raw collection without any semantic processing.
    """
    
    language_data = {
        "metadata": {
            "collection_date": datetime.now().isoformat(),
            "source_directory": results_dir,
            "note": "Raw language data for post-hoc semantic analysis"
        },
        "policy_language_data": {}
    }
    
    # Find batch experiment directory
    batch_dirs = [d for d in os.listdir(results_dir) if d.startswith("batch_experiment_")]
    if not batch_dirs:
        print(f"No batch experiment directory found in {results_dir}")
        return language_data
    
    batch_dir = os.path.join(results_dir, batch_dirs[0])
    
    # Collect data for each policy
    for policy in ["informational", "authoritative", "advisory", "fear_based"]:
        policy_dir = os.path.join(batch_dir, policy)
        if not os.path.exists(policy_dir):
            continue
        
        print(f"📝 Collecting language data for {policy} policy...")
        
        policy_language_data = {
            "policy_style": policy,
            "runs": [],
            "aggregated_thoughts": [],
            "aggregated_reflections": [],
            "news_messages": []
        }
        
        # Collect from each run
        run_dirs = [d for d in os.listdir(policy_dir) if d.startswith("run_")]
        for run_dir in run_dirs:
            run_path = os.path.join(policy_dir, run_dir)
            memory_path = os.path.join(run_path, "memory")
            
            if not os.path.exists(memory_path):
                continue
            
            run_data = collect_run_language_data(memory_path, run_dir)
            policy_language_data["runs"].append(run_data)
            
            # Aggregate for easier analysis
            policy_language_data["aggregated_thoughts"].extend(run_data["all_thoughts"])
            policy_language_data["aggregated_reflections"].extend(run_data["all_reflections"])
            policy_language_data["news_messages"].extend(run_data["news_messages"])
        
        language_data["policy_language_data"][policy] = policy_language_data
        print(f"   ✅ Collected {len(policy_language_data['aggregated_thoughts'])} thoughts, "
              f"{len(policy_language_data['aggregated_reflections'])} reflections")
    
    return language_data

def collect_run_language_data(memory_path: str, run_id: str) -> Dict[str, any]:
    """Collect language data from a single run"""
    
    run_data = {
        "run_id": run_id,
        "agent_memories": {},
        "all_thoughts": [],
        "all_reflections": [],
        "all_behaviors": [],
        "news_messages": []
    }
    
    # Process each agent's memory file
    for filename in os.listdir(memory_path):
        if not filename.endswith(".csv"):
            continue
        
        agent_id = filename.replace("agent_", "").replace(".csv", "")
        memory_file = os.path.join(memory_path, filename)
        
        try:
            df = pd.read_csv(memory_file)
            
            agent_language = {
                "agent_id": agent_id,
                "thoughts": [],
                "reflections": [],
                "behaviors": [],
                "news": []
            }
            
            for _, row in df.iterrows():
                memory_type = row['memory_type']
                content = row['content']
                day = row['day']
                hour = row['hour']
                
                language_item = {
                    "content": content,
                    "day": day,
                    "hour": hour,
                    "agent_id": agent_id
                }
                
                # Categorize by memory type
                if memory_type == "thought":
                    agent_language["thoughts"].append(language_item)
                    run_data["all_thoughts"].append(language_item)
                elif memory_type == "reflection":
                    agent_language["reflections"].append(language_item)
                    run_data["all_reflections"].append(language_item)
                elif memory_type == "behavior":
                    agent_language["behaviors"].append(language_item)
                    run_data["all_behaviors"].append(language_item)
                elif memory_type == "news":
                    agent_language["news"].append(language_item)
                    if language_item not in run_data["news_messages"]:  # Avoid duplicates
                        run_data["news_messages"].append(language_item)
            
            run_data["agent_memories"][agent_id] = agent_language
            
        except Exception as e:
            print(f"Error processing {filename}: {e}")
    
    return run_data

def export_for_external_analysis(language_data: Dict[str, any], output_dir: str):
    """Export language data in formats suitable for external semantic analysis"""
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Export raw JSON
    with open(os.path.join(output_dir, "raw_language_data.json"), "w", encoding="utf-8") as f:
        json.dump(language_data, f, indent=2, ensure_ascii=False)
    
    # Export thoughts as CSV for easy analysis
    all_thoughts = []
    for policy, policy_data in language_data["policy_language_data"].items():
        for thought in policy_data["aggregated_thoughts"]:
            all_thoughts.append({
                "policy": policy,
                "agent_id": thought["agent_id"],
                "day": thought["day"],
                "hour": thought["hour"],
                "content": thought["content"]
            })
    
    thoughts_df = pd.DataFrame(all_thoughts)
    thoughts_df.to_csv(os.path.join(output_dir, "all_thoughts.csv"), index=False)
    
    # Export reflections as CSV
    all_reflections = []
    for policy, policy_data in language_data["policy_language_data"].items():
        for reflection in policy_data["aggregated_reflections"]:
            all_reflections.append({
                "policy": policy,
                "agent_id": reflection["agent_id"],
                "day": reflection["day"],
                "hour": reflection["hour"],
                "content": reflection["content"]
            })
    
    reflections_df = pd.DataFrame(all_reflections)
    reflections_df.to_csv(os.path.join(output_dir, "all_reflections.csv"), index=False)
    
    print(f"📊 Language data exported to {output_dir}")
    print(f"   • Raw JSON: raw_language_data.json")
    print(f"   • Thoughts: all_thoughts.csv ({len(thoughts_df)} entries)")
    print(f"   • Reflections: all_reflections.csv ({len(reflections_df)} entries)")
    
    return output_dir

def suggest_semantic_analysis_approaches():
    """Suggest better approaches for semantic analysis"""
    
    print("\n🧠 建議的語意分析方法:")
    print("="*50)
    
    print("1. 🤖 使用預訓練語言模型:")
    print("   • BERT/RoBERTa 進行情感分析")
    print("   • 使用 transformers 庫的情感分類器")
    print("   • 比正則表達式更準確理解語意")
    
    print("\n2. 📊 主題模型:")
    print("   • LDA (Latent Dirichlet Allocation)")
    print("   • 自動發現語言主題，無需預定義模式")
    print("   • 識別隱藏的語意結構")
    
    print("\n3. 🎯 專用情感分析API:")
    print("   • Google Natural Language API")
    print("   • AWS Comprehend")
    print("   • 提供情感分數、實體識別等")
    
    print("\n4. 🔬 研究級方法:")
    print("   • 使用心理學詞典 (LIWC)")
    print("   • 訓練專門的疫情語言分類器")
    print("   • 結合多種方法提高可靠性")
    
    print("\n💡 建議策略:")
    print("   先收集完整數據 → 實驗多種分析方法 → 選擇最佳方案")

if __name__ == "__main__":
    # Example usage
    import argparse
    
    parser = argparse.ArgumentParser(description="Collect language data from simulation results")
    parser.add_argument("--results-dir", default="test_analysis", help="Results directory")
    parser.add_argument("--output-dir", default="language_data_export", help="Output directory")
    
    args = parser.parse_args()
    
    if os.path.exists(args.results_dir):
        language_data = collect_all_language_data(args.results_dir)
        export_for_external_analysis(language_data, args.output_dir)
        suggest_semantic_analysis_approaches()
    else:
        print(f"Results directory {args.results_dir} not found")