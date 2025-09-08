"""
Quality of Life Self-Assessment for LLM Agents
Agents evaluate their own well-being based on their memories and experiences.
"""

import google.genai as genai
from typing import List, Dict, Optional
from models.memory import MemoryItem


class QoLSelfAssessment:
    """LLM-based Quality of Life self-assessment"""
    
    def __init__(self, llm_client):
        """Initialize with LLM client"""
        self.llm = llm_client
        
    def assess_quality_of_life(self, agent_id: int, memories: List[MemoryItem], 
                               current_day: int) -> Dict[str, float]:
        """
        Ask agent to self-assess their quality of life based on memories.
        Returns scores for different dimensions and overall QoL.
        """
        
        if not memories:
            return {
                'economic': 0.0,
                'psychological': 0.0,
                'social': 0.0,
                'health': 0.0,
                'overall': 0.0,
                'explanation': "No memories to assess"
            }
        
        # Format recent memories (last 5 days)
        recent_memories = memories[-15:]  # About 3 memories per day × 5 days
        memory_text = "\n".join([
            f"[{m.memory_type}] {m.content}" 
            for m in recent_memories
        ])
        
        prompt = f"""You are Agent {agent_id} reflecting on your recent experiences during the epidemic.

Based on these memories from the past few days:
{memory_text}

Please evaluate your quality of life on a scale from -10 (terrible) to +10 (excellent) for each dimension:

1. Economic well-being: How is your work/income situation?
2. Psychological well-being: How is your mental health and stress level?
3. Social well-being: How are your social connections and relationships?
4. Health well-being: How is your physical health and safety?

Respond in this exact JSON format:
{{
    "economic": <score from -10 to +10>,
    "psychological": <score from -10 to +10>,
    "social": <score from -10 to +10>,
    "health": <score from -10 to +10>,
    "overall": <average of the 4 scores>,
    "explanation": "<brief 1-2 sentence explanation of your overall state>"
}}

Consider:
- Going out provides income and social connection but risks health
- Staying home protects health but may cause isolation and lost income
- Your actual experiences matter more than general rules
"""

        try:
            response = self.llm.models.generate_content(
                model='gemini-2.0-flash-thinking-exp-1219',  # Default model
                contents=prompt,
                config={'temperature': 0.3}  # Lower temperature for consistent scoring
            )
            
            # Parse JSON response
            import json
            import re
            
            # Extract JSON from response
            text = response.text
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            
            if json_match:
                result = json.loads(json_match.group())
                
                # Validate and normalize scores
                for key in ['economic', 'psychological', 'social', 'health']:
                    if key in result:
                        # Ensure score is between -10 and +10
                        result[key] = max(-10, min(10, float(result[key])))
                    else:
                        result[key] = 0.0
                
                # Calculate overall if not provided
                if 'overall' not in result:
                    scores = [result['economic'], result['psychological'], 
                             result['social'], result['health']]
                    result['overall'] = sum(scores) / len(scores)
                else:
                    result['overall'] = max(-10, min(10, float(result['overall'])))
                
                if 'explanation' not in result:
                    result['explanation'] = "Self-assessment completed"
                    
                return result
                
            else:
                # Fallback if parsing fails
                return {
                    'economic': 0.0,
                    'psychological': 0.0,
                    'social': 0.0,
                    'health': 0.0,
                    'overall': 0.0,
                    'explanation': "Could not parse self-assessment"
                }
                
        except Exception as e:
            print(f"QoL assessment error: {e}")
            return {
                'economic': 0.0,
                'psychological': 0.0,
                'social': 0.0,
                'health': 0.0,
                'overall': 0.0,
                'explanation': f"Assessment failed: {str(e)}"
            }
    
    def batch_assess_qol(self, agents_data: List[Dict]) -> List[Dict[str, float]]:
        """
        Batch assess QoL for multiple agents.
        Each agent_data should have: agent_id, memories, current_day
        """
        results = []
        for data in agents_data:
            qol = self.assess_quality_of_life(
                data['agent_id'],
                data['memories'],
                data['current_day']
            )
            results.append(qol)
        return results