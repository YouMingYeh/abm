"""
Agent class with behavior, movement, and health state management.
"""

import random
from typing import List, Dict

from models.enums import AgentState, HealthState
from models.position import Position
from models.memory import AgentMemory
# Removed deprecated BenefitTracker - using LLM QoL assessment instead


class Agent:
    """Individual agent with realistic behavior patterns and health states"""
    
    def __init__(self, agent_id: int, household_id: int, home_position: Position, sim_config: 'SimulationConfig', epidemic_config: 'EpidemicConfig'):
        self.agent_id = agent_id
        self.household_id = household_id
        self.home_position = home_position
        self.current_position = home_position
        self.state = AgentState.AT_HOME
        self.sim_config = sim_config
        self.epidemic_config = epidemic_config

        # Fixed daily route system
        self.role = None  # "student", "worker", or "stay_home"
        self.assigned_location_id = None  # Which school/workplace to go to
        self.assigned_location_position = None  # Position of assigned location
        self.daily_schedule = {}  # {hour: location_type} - fixed schedule repeated daily
        
        # Health and epidemic states
        self.health_state = HealthState.SUSCEPTIBLE
        self._previous_health_state = HealthState.SUSCEPTIBLE  # Track state changes
        self.incubation_timer = 0
        self.infectious_timer = 0
        self.immunity_timer = 0  # tracks immunity duration
        
        # Activity tracking
        self.hours_at_home = 0
        self.hours_outside = 0
        self.last_home_day = 0

        # Memory
        self.memory = AgentMemory()

        # Quality of life is now assessed by LLM (see llm_qol_service.py)
        self.days_since_last_out = 0
        self.is_isolating = False
        self.infection_count = 0  # Track how many times this agent has been infected
        self.daily_interactions = set()
        # Track unique agents observed with/without masks each day
        self.daily_mask_observations = {"masked": set(), "unmasked": set()}
        self.daily_plan: Dict[str, bool] = {}
        
        # Enhanced tracking for professor's requirements
        self.daily_contact_count = 0  # Face-to-face contacts per day
        self.previous_day_plan = {"go_out": False, "wear_mask": False}  # For behavior transition tracking
        
        # Epidemic timing attributes
        self.symptom_onset_timer = 0  # For pre-symptomatic period

    def is_alive(self) -> bool:
        """Check if the agent is alive."""
        return self.health_state != HealthState.DEAD

    def should_isolate(self) -> bool:
        """Determine if agent should self-isolate based on health state"""
        return self.is_isolating
    
    def wake_up(self, news: str, day: int, hour: int, epidemic_context: dict = None, 
                llm_decision_maker=None, policy_style: str = "informational"):
        """Process morning news and prepare for the day."""
        # Store news with epidemic context
        if epidemic_context is None:
            epidemic_context = {}
        
        # Generate personalized news understanding if LLM available
        if llm_decision_maker and hasattr(llm_decision_maker, 'generate_news_understanding'):
            # Check if this agent should use LLM today
            if hasattr(llm_decision_maker, 'daily_sampled_agents'):
                sampled_today = self.agent_id in llm_decision_maker.daily_sampled_agents.get(day, set())
            else:
                sampled_today = True
            
            if sampled_today:
                understanding = llm_decision_maker.generate_news_understanding(
                    self.agent_id, news, policy_style
                )
                news_memory = f"{news} | My take: {understanding}"
            else:
                news_memory = news
        else:
            news_memory = news
            
        # Add epidemic context if available
        if epidemic_context.get('infection_percentage'):
            news_memory += f" | Situation: {epidemic_context['infection_percentage']:.0f}% infected"
        
        # Update or create today's news memory (only one per day)
        self._update_daily_memory("news", news_memory, day, hour)

    def make_daily_plan(self, plan: Dict[str, bool], day: int, hour: int, llm_decision_maker=None):
        """
        Set the daily plan for the agent using natural language descriptions.
        LLM agents have full autonomy over their decisions, including when sick.
        """
        if not self.is_alive():
            self.daily_plan = {"go_out": False, "wear_mask": False}
            return

        # Check if this agent is using LLM today
        is_llm_agent = self._is_llm_agent(llm_decision_maker, day)

        # LLM agents make fully autonomous decisions
        # They see "I feel sick" in their memories and decide whether to isolate
        # (Economic pressure might make them go out despite being sick - this is realistic)
        if is_llm_agent:
            self.daily_plan = plan
            # LLM agents decide freely based on their memories
        else:
            # Rule-based agents: enforce isolation if flagged by transmission engine
            if self.should_isolate():
                self.daily_plan = {"go_out": False, "wear_mask": False}
                self._update_daily_memory("behavior", "Staying home due to illness", day, hour)
                return
            else:
                self.daily_plan = plan
        
        # Store consolidated behavior memory
        go_out = self.daily_plan.get('go_out', False)
        wear_mask = self.daily_plan.get('wear_mask', False)
        
        # Generate behavior reason if LLM available
        if llm_decision_maker and hasattr(llm_decision_maker, 'generate_behavior_reason'):
            # Check if this agent should use LLM
            if hasattr(llm_decision_maker, 'daily_sampled_agents'):
                sampled_today = self.agent_id in llm_decision_maker.daily_sampled_agents.get(day, set())
            else:
                sampled_today = True
                
            if sampled_today:
                reason = llm_decision_maker.generate_behavior_reason(self.agent_id, go_out, wear_mask)
                if go_out:
                    behavior = f"Going out{' with mask' if wear_mask else ''} - {reason}"
                else:
                    behavior = f"Staying home - {reason}"
            else:
                # Simple behavior for non-sampled agents
                if go_out:
                    behavior = f"Going out{' with mask' if wear_mask else ''}"
                else:
                    behavior = "Staying home"
        else:
            if go_out:
                behavior = f"Going out{' with mask' if wear_mask else ''}"
            else:
                behavior = "Staying home"
        
        self._update_daily_memory("behavior", behavior, day, hour)
        
        # Track behavior benefits for quality of life analysis
        self._record_daily_benefits(go_out, wear_mask, day)

    def execute_plan(self, current_hour: int):
        """Execute the daily plan based on fixed schedule."""
        if not self.is_alive():
            return

        # Follow schedule if agent decided to go out, otherwise stay home
        if self.daily_plan.get("go_out", False):
            self.follow_schedule(current_hour)
        elif self.current_position != self.home_position:
            self.go_home()

    def follow_schedule(self, current_hour: int) -> None:
        """Move agent to scheduled location (school/workplace/home)."""
        target = self.daily_schedule.get(current_hour, "home")

        if target == "home":
            self.current_position = self.home_position
            self.state = AgentState.AT_HOME
        else:  # "school" or "workplace"
            self.current_position = self.assigned_location_position
            self.state = AgentState.OUTSIDE

    def go_home(self, current_day: int = None) -> None:
        """Return to home position"""
        self.current_position = self.home_position
        self.state = AgentState.AT_HOME
        self.hours_outside = 0
        if current_day is not None:
            self.last_home_day = current_day
    
    def update_time_tracking(self) -> None:
        """Update time spent in current state"""
        if self.state == AgentState.AT_HOME:
            self.hours_at_home += 1
        else:
            self.hours_outside += 1
    
    
    def get_daily_summary(self, day: int, hour: int) -> str:
        """Generate a concise semantic summary of the day's events."""
        total_interactions = len(self.daily_interactions)
        
        # Determine if agent went out and got infected today
        went_out = self.state == AgentState.OUTSIDE or self.hours_outside > 0
        
        # Check if got infected today (transitioned from EXPOSED to INFECTED)
        got_infected_today = False
        if hasattr(self, '_previous_health_state'):
            if self._previous_health_state == HealthState.EXPOSED and self.health_state == HealthState.INFECTED:
                got_infected_today = True
        
        # Create observation memory based on stay home vs go out
        if went_out:
            mask_count = len(self.daily_mask_observations["masked"])
            no_mask_count = len(self.daily_mask_observations["unmasked"])
            observation = f"Met {total_interactions} people today: {mask_count} wore masks, {no_mask_count} didn't"
            
            # Add comparison to yesterday if we have memory
            yesterday_memory = self._get_yesterday_observation(day)
            if yesterday_memory and "Met" in yesterday_memory:
                try:
                    # Extract yesterday's count
                    import re
                    yesterday_count = int(re.findall(r'Met (\d+) people', yesterday_memory)[0])
                    if total_interactions > yesterday_count:
                        observation += f" (more crowded than yesterday)"
                    elif total_interactions < yesterday_count:
                        observation += f" (less crowded than yesterday)"
                except:
                    pass
        else:
            observation = "Stayed home all day"
            if total_interactions > 0:
                observation += f", had {total_interactions} family interactions"
        
        self._update_daily_memory("observation", observation, day, hour)
        
        # Outcome memory - always track infection status
        if went_out:
            outcome = "Went out today"
        else:
            outcome = "Stayed home today"
            
        # Always add infection status
        if got_infected_today:
            outcome += " - started feeling symptoms"
        elif self.health_state == HealthState.INFECTED:
            outcome += " - still feeling sick"
        elif self.health_state == HealthState.RECOVERED:
            outcome += " - feeling better now"
        else:
            outcome += " - staying healthy"
        
        self._update_daily_memory("outcome", outcome, day, hour)
        
        # Update previous health state for next day
        self._previous_health_state = self.health_state
        
        return f"{observation}. {outcome}"

    def _record_daily_benefits(self, went_out: bool, wore_mask: bool, current_day: int):
        """Record daily benefits - DISABLED for pure LLM self-assessment"""
        # Update days since last out (still needed for other logic)
        if went_out:
            self.days_since_last_out = 0
        else:
            self.days_since_last_out += 1
        
        # SKIP rule-based benefit calculation completely
        # QoL will come from LLM self-assessment only
    
    def _update_daily_memory(self, memory_type: str, content: str, day: int, hour: int):
        """Update or create a memory for today (only one per type per day)"""
        # Remove any existing memory of this type from today
        self.memory.history = [m for m in self.memory.history 
                              if not (m.memory_type == memory_type and m.day == day)]
        
        # Add the new/updated memory
        self.memory.add_memory(memory_type, content, day, hour)
    
    def _get_yesterday_observation(self, current_day: int) -> str:
        """Get yesterday's observation memory if it exists"""
        yesterday = current_day - 1
        for memory in self.memory.history:
            if memory.memory_type == "observation" and memory.day == yesterday:
                return memory.content
        return None

    def _is_llm_agent(self, llm_decision_maker, day: int) -> bool:
        """Check if this agent is using LLM for decisions today."""
        if not llm_decision_maker or not hasattr(llm_decision_maker, 'daily_sampled_agents'):
            return False
        return self.agent_id in llm_decision_maker.daily_sampled_agents.get(day, set())

    def end_of_day_cleanup(self):
        """Reset daily counters and save transition data."""
        # Save current plan for behavior transition tracking
        self.previous_day_plan = self.daily_plan.copy() if self.daily_plan else {"go_out": False, "wear_mask": False}

        # Reset daily counters
        self.daily_interactions.clear()
        self.daily_mask_observations = {"masked": set(), "unmasked": set()}
        self.daily_plan = {}
        self.daily_contact_count = 0

    

