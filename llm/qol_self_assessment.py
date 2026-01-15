"""
Quality of Life Self-Assessment for LLM Agents.
Simplified using constants.
"""

import json
import re
from typing import List, Dict

from models.memory import MemoryItem
from config.constants import (
    LLM_QOL_TEMPERATURE,
    LLM_QOL_MAX_TOKENS,
    QOL_SCORE_MIN,
    QOL_SCORE_MAX,
    QOL_DIMENSIONS,
    MAX_RECENT_MEMORIES,
)


class QoLSelfAssessment:
    """LLM-based Quality of Life self-assessment."""

    def __init__(self, llm_client):
        """Initialize with unified LLM client."""
        self.llm = llm_client

    def assess_quality_of_life(self, agent_id: int, memories: List[MemoryItem],
                               current_day: int) -> Dict[str, float]:
        """
        Two-stage QoL assessment:
        Stage 1: Generate qualitative feelings description
        Stage 2: Rate based on feelings (Follow-up Likert Rating)
        """

        if not memories:
            return self._empty_result("No memories to assess")

        # Format recent memories
        recent_memories = memories[-MAX_RECENT_MEMORIES:]
        memory_text = "\n".join([f"[{m.memory_type}] {m.content}" for m in recent_memories])

        # Determine if this is final assessment (many memories) or daily (fewer memories)
        is_final = len(memories) > MAX_RECENT_MEMORIES
        time_context = "entire experience during the epidemic" if is_final else "recent experiences"

        # ========== STAGE 1: Qualitative Feelings ==========
        stage1_prompt = f"""You are Agent {agent_id} reflecting on your {time_context}.

Based on these memories:
{memory_text}

Describe your feelings about each aspect of your life. Write 2-3 sentences for each:

1. Economic situation: How did work/income/financial aspects affect you?
2. Mental health: How did you feel emotionally? What caused stress or relief?
3. Social life: How were your relationships and social connections?
4. Physical health: How did your health and safety concerns affect you?

Respond in JSON format with descriptive text:
{{
    "economic_feelings": "...",
    "psychological_feelings": "...",
    "social_feelings": "...",
    "health_feelings": "..."
}}"""

        try:
            # Stage 1: Get feelings
            stage1_text = self.llm.generate(
                stage1_prompt,
                temperature=LLM_QOL_TEMPERATURE,
                max_tokens=LLM_QOL_MAX_TOKENS
            )

            # Parse Stage 1 JSON (robust extraction)
            feelings = self._extract_json(stage1_text)
            if not feelings:
                return self._empty_result("Could not parse feelings from Stage 1")

            # ========== STAGE 2: Rate Based on Feelings ==========
            stage2_prompt = f"""Based on your own reflections:

Economic: "{feelings.get('economic_feelings', 'No reflection')}"
Psychological: "{feelings.get('psychological_feelings', 'No reflection')}"
Social: "{feelings.get('social_feelings', 'No reflection')}"
Health: "{feelings.get('health_feelings', 'No reflection')}"

Now rate each dimension from {QOL_SCORE_MIN} (terrible) to {QOL_SCORE_MAX} (excellent).
Consider your actual feelings above when scoring.

Respond in JSON:
{{
    "economic": <score>,
    "psychological": <score>,
    "social": <score>,
    "health": <score>
}}"""

            # Stage 2: Get ratings
            stage2_text = self.llm.generate(
                stage2_prompt,
                temperature=LLM_QOL_TEMPERATURE,
                max_tokens=100
            )

            # Parse Stage 2 JSON (robust extraction)
            result = self._extract_json(stage2_text)
            if not result:
                return self._empty_result(f"Could not parse ratings from Stage 2: {stage2_text[:200]}")

            # Validate and normalize scores
            for dim in QOL_DIMENSIONS:
                if dim in result:
                    result[dim] = self._clamp_score(float(result[dim]))
                else:
                    result[dim] = 0.0

            # Calculate overall
            scores = [result[dim] for dim in QOL_DIMENSIONS]
            result['overall'] = sum(scores) / len(scores)

            # Add qualitative descriptions for analysis
            result['economic_description'] = feelings.get('economic_feelings', '')
            result['psychological_description'] = feelings.get('psychological_feelings', '')
            result['social_description'] = feelings.get('social_feelings', '')
            result['health_description'] = feelings.get('health_feelings', '')
            result['explanation'] = "Two-stage assessment completed"

            return result

        except Exception as e:
            return self._empty_result(f"Assessment failed: {str(e)}")

    def _extract_json(self, text: str) -> Dict:
        """
        Robust JSON extraction from LLM response.
        Handles markdown code blocks, extra text, and various formats.
        Enhanced for GPT-5 reasoning models.
        """
        if not text:
            return None

        # Pre-process: Clean up common issues
        cleaned = text.strip()

        # Try 1: Remove markdown code blocks if present
        # Pattern: ```json ... ``` or ``` ... ```
        code_block_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', cleaned, re.DOTALL)
        if code_block_match:
            try:
                return json.loads(code_block_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try 2: Find JSON object - greedy match for nested structures
        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', cleaned, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        # Try 3: Find outermost braces and clean up
        brace_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if brace_match:
            json_text = brace_match.group()
            # Clean up common issues
            json_text = re.sub(r'//.*?\n', '\n', json_text)  # Remove single-line comments
            json_text = re.sub(r'/\*.*?\*/', '', json_text, flags=re.DOTALL)  # Remove multi-line comments
            json_text = re.sub(r',\s*}', '}', json_text)  # Remove trailing commas before }
            json_text = re.sub(r',\s*]', ']', json_text)  # Remove trailing commas before ]
            try:
                return json.loads(json_text)
            except json.JSONDecodeError:
                pass

        # Try 4: Extract key-value pairs for string values (QoL feelings)
        # Pattern: "key": "multi-line or single-line value"
        try:
            result = {}
            # Match "key": "value" where value can contain escaped quotes
            pattern = r'"([^"]+)":\s*"((?:[^"\\]|\\.)*)\"'
            for match in re.finditer(pattern, cleaned, re.DOTALL):
                key = match.group(1)
                value = match.group(2)
                # Unescape the value
                value = value.replace('\\"', '"').replace('\\n', '\n')
                result[key] = value
            if result:
                return result
        except:
            pass

        # Try 5: Extract numeric key-value pairs (QoL scores)
        try:
            result = {}
            # Match "key": number
            pattern = r'"([^"]+)":\s*(-?\d+(?:\.\d+)?)'
            for match in re.finditer(pattern, cleaned):
                key = match.group(1)
                value = match.group(2)
                result[key] = float(value) if '.' in value else int(value)
            if result:
                return result
        except:
            pass

        # Try 6: Very lenient extraction - any key: value pattern
        try:
            result = {}
            # Look for key: value or "key": value patterns
            for match in re.finditer(r'["\']?(\w+)["\']?\s*:\s*["\']?([^,}\n"\']+)["\']?', cleaned):
                key = match.group(1)
                value = match.group(2).strip()
                if key and value:
                    # Try numeric conversion
                    try:
                        if '.' in value:
                            result[key] = float(value)
                        else:
                            result[key] = int(value)
                    except ValueError:
                        result[key] = value
            if result:
                return result
        except:
            pass

        return None

    def _clamp_score(self, score: float) -> float:
        """Ensure score is within valid range."""
        return max(QOL_SCORE_MIN, min(QOL_SCORE_MAX, score))

    def _empty_result(self, explanation: str) -> Dict[str, float]:
        """Return empty result with explanation."""
        return {
            'economic': 0.0,
            'psychological': 0.0,
            'social': 0.0,
            'health': 0.0,
            'overall': 0.0,
            'explanation': explanation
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