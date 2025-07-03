# ABM Simulation: LLM Integration Migration Plan

## 1. Overall Goal

The primary objective of this migration is to refactor the agent's decision-making process from a probabilistic, rule-based system to a memory-driven architecture. This will serve as the foundation for integrating a Large Language Model (LLM) to explore the complex trade-offs between individual economic incentives, public health, and overall societal welfare during an epidemic.

The end goal is to create a simulation where agents, powered by an LLM, make daily decisions based on their experiences, observations, and public information (news). This will allow us to study emergent social and economic patterns in a more realistic and nuanced manner.

---

## 2. Migration Phases

The migration will be conducted in two main phases to ensure a smooth transition and minimize disruption.

### **Phase 1: Structural Refactoring (Current Task)**

This phase focuses on restructuring the agent and simulation lifecycle to support memory-driven decisions, without yet implementing the LLM.

**Key Changes:**

1.  **New Agent Lifecycle:** The agent's behavior will be organized into a clear daily cycle:
    *   `wake_up`: Process morning information.
    *   `make_daily_plan`: Decide on the day's actions (placeholder for LLM).
    *   `execute_plan`: Perform the planned actions (go out or stay home).
    *   `end_of_day_reflection`: Summarize the day and update internal state.

2.  **Centralized Decision-Making:**
    *   The current decision logic spread across `should_leave_home` and `should_return_home` will be consolidated into a new `make_daily_plan` method in the `Agent` class.
    *   This method will take recent memories as input and produce a "plan" for the day (e.g., `{go_out: True, wear_mask: False}`).
    *   Initially, this method will contain a simplified version of the old logic as a placeholder.

3.  **Memory System Updates:**
    *   The `MemoryType` enum will be updated to better reflect the new model. The `behavior_change` type will be replaced with a more general `behavior` type to log the agent's daily plan.

4.  **Simulation Loop Adaptation:**
    *   The main loop in `simulation.py` will be modified to orchestrate the new agent lifecycle, calling the `wake_up`, `make_daily_plan`, etc., methods at the appropriate times.

### **Phase 2: LLM Integration (Future)**

This phase will involve replacing the placeholder logic in `make_daily_plan` and `end_of_day_reflection` with actual calls to an LLM.

*   **Decision Making:** The LLM will receive a curated set of recent memories, news, and the agent's current state. It will then generate a JSON object representing the agent's plan for the day.
*   **Reflection:** At the end of the day, the LLM will receive a summary of the day's events and generate a "thought" or "reflection" memory, enabling the agent to learn from its experiences.

---

## 3. Implementation Steps (Phase 1)

1.  **Create this `MIGRATION_PLAN.md` file.** (✅ Done)
2.  **Update `models/memory.py`:** Modify the `MemoryType` enum.
3.  **Refactor `models/agent.py`:**
    *   Introduce the new lifecycle methods (`wake_up`, `make_daily_plan`, etc.).
    *   Implement the placeholder logic for decision-making.
    *   Remove the old `should_leave_home` and `should_return_home` methods.
4.  **Update `simulation/simulation.py`:**
    *   Adapt the main simulation loop to drive the new agent lifecycle.
    *   Ensure the `Government` agent provides daily news that is fed into the agent's memory.
5.  **Validate:** Run the simulation to ensure it operates correctly with the new structure.

