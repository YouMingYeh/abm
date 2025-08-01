"""
Main simulation controller with modular design.
"""

import time
import random
import os
import pandas as pd
from typing import List, Dict
import logging

from config.settings import SimulationConfig, EpidemicConfig, VisualizationConfig, GovernmentConfig
from models.agent import Agent
from models.position import Position
from models.metrics import SimulationMetrics, Interaction
from models.enums import AgentState, TimeOfDay, HealthState
from models.benefit_tracker import PopulationBenefitTracker
from models.enhanced_metrics import EnhancedMetricsTracker
from epidemic.transmission import TransmissionEngine
from visualization.renderer import ColorfulTerminalRenderer
# Removed unused import

# Set up logging
logging.basicConfig(filename='simulation_log.txt', level=logging.INFO, 
                    format='%(asctime)s - %(message)s', filemode='w')

class Government:
    """Represents the government, which can issue news and policies with different communication styles."""

    def __init__(self, simulation_metrics: SimulationMetrics, llm_decision_maker = None, 
                 government_config: GovernmentConfig = None):
        self.metrics = simulation_metrics
        self.llm_decision_maker = llm_decision_maker
        self.government_config = government_config or GovernmentConfig()

    def _construct_news_prompt(self, day: int, infected: int, deaths: int) -> str:
        """Create a prompt for the LLM to craft a news bulletin based on policy style."""
        base_context = (
            f"You are communicating on behalf of the city government. "
            f"It is Day {day} of an epidemic situation. "
            f"Current statistics: {infected} active cases, {deaths} total deaths. "
        )
        
        if self.government_config.policy_style == "authoritative":
            style_instruction = (
                "Compose a firm, official announcement about balancing work and health safety. "
                "Acknowledge economic necessity while giving clear safety rules. "
                "Max 2 sentences."
            )
        elif self.government_config.policy_style == "advisory":
            style_instruction = (
                "Compose an advisory message that understands people need to work for income. "
                "Suggest practical ways to work safely during the epidemic. "
                "Max 2 sentences."
            )
        elif self.government_config.policy_style == "fear_based":
            style_instruction = (
                "Compose a warning about epidemic risks but acknowledge work necessity. "
                "Emphasize dangers while recognizing economic pressures. "
                "Max 2 sentences."
            )
        else:  # informational
            style_instruction = (
                "Compose a factual update that includes both health status and economic guidance. "
                "Present information about safe work practices during the epidemic. "
                "Max 2 sentences."
            )
        
        return base_context + style_instruction

    def generate_daily_news(self) -> str:
        """Generate a daily news bulletin using the configured policy style."""
        epidemic_metrics = self.metrics.epidemic_metrics
        if not epidemic_metrics:
            return self._get_no_epidemic_message()

        # Use LLM if available
        if self.llm_decision_maker:
            try:
                prompt = self._construct_news_prompt(
                    day=self.metrics.current_day,
                    infected=epidemic_metrics.infected,
                    deaths=epidemic_metrics.total_deaths,
                )

                client = self.llm_decision_maker._get_client()
                response = client.models.generate_content(
                    model=self.llm_decision_maker.model_name,
                    contents=prompt,
                )
                return response.text.strip()
            except Exception as e:
                print(f"Error generating LLM news bulletin: {e}")

        # Fallback to style-based templates
        return self._get_fallback_message(epidemic_metrics)
    
    def _get_no_epidemic_message(self) -> str:
        """Get message when no epidemic is active."""
        style_messages = {
            "authoritative": "Citizens must continue following all health protocols. Compliance is mandatory.",
            "advisory": "We suggest citizens continue taking basic health precautions. Stay well.",
            "fear_based": "Remain vigilant - new health threats could emerge at any time. Stay alert.",
            "informational": "No significant health concerns to report. Situation remains stable."
        }
        return style_messages.get(self.government_config.policy_style, "All is well. No health concerns to report.")
    
    def _get_fallback_message(self, epidemic_metrics) -> str:
        """Get fallback message based on policy style."""
        day = self.metrics.current_day
        infected = epidemic_metrics.infected
        deaths = epidemic_metrics.total_deaths
        
        if self.government_config.policy_style == "authoritative":
            return f"Day {day}: {infected} cases, {deaths} deaths. Citizens MUST work with protective measures - economy and health both critical."
        elif self.government_config.policy_style == "advisory":
            return f"Day {day}: {infected} cases, {deaths} deaths. We understand work is necessary - please consider safety precautions when earning income."
        elif self.government_config.policy_style == "fear_based":
            return f"Day {day} ALERT: {infected} cases, {deaths} deaths. Work if you must but the risks are severe - protect yourself!"
        else:  # informational
            return f"Day {day}: {infected} cases, {deaths} deaths. Current guidance: work safely with appropriate health measures."

class ABMSimulation:
    """Main simulation controller with enhanced features and epidemic transmission"""
    
    def __init__(self, 
                 sim_config: SimulationConfig = None,
                 epidemic_config: EpidemicConfig = None,
                 viz_config: VisualizationConfig = None,
                 llm_decision_maker = None,
                 government_config: GovernmentConfig = None,
                 output_dir: str = "results"):
        
        # Use provided configs or defaults
        self.output_dir = output_dir if output_dir else "results"
        self.sim_config = sim_config or SimulationConfig()
        self.epidemic_config = epidemic_config or EpidemicConfig()
        self.viz_config = viz_config or VisualizationConfig()
        self.government_config = government_config or GovernmentConfig()
        self.llm_decision_maker = llm_decision_maker
        
        # Core simulation components
        self.agents: List[Agent] = []
        self.home_positions: List[Position] = []
        self.metrics = SimulationMetrics()
        self.population_benefits = PopulationBenefitTracker()  # Quality of life tracking
        self.enhanced_metrics = EnhancedMetricsTracker(self.output_dir)  # Professor's comprehensive tracking
        self.renderer = ColorfulTerminalRenderer(self.sim_config.grid_size)
        self.government = Government(self.metrics, self.llm_decision_maker, self.government_config)
        
        # Epidemic dynamics tracking
        self.hourly_epidemic_data: List[Dict] = []  # Track epidemic data each hour
        
        # Epidemic components
        self.transmission_engine = None
        if self.epidemic_config.enabled:
            self.transmission_engine = TransmissionEngine(
                base_transmission_rate=self.epidemic_config.base_transmission_rate,
                household_transmission_rate=self.epidemic_config.household_transmission_rate,
                incubation_period=self.epidemic_config.incubation_period,
                infectious_period=self.epidemic_config.infectious_period,
                mortality_rate=self.epidemic_config.mortality_rate,
                immunity_duration=self.epidemic_config.immunity_duration
            )
        
        # Time tracking
        self.current_hour = 0
        self.current_day = 0
        self._last_logged_memory_content = None
        
        # Initialize simulation
        self._initialize_homes()
        self._initialize_agents()
        
        
    
    def _initialize_homes(self) -> None:
        """Create fixed number of home positions"""
        used_positions = set()
        
        for _ in range(self.sim_config.num_homes):
            while True:
                x = random.randint(0, self.sim_config.grid_size - 1)
                y = random.randint(0, self.sim_config.grid_size - 1)
                pos_tuple = (x, y)
                
                if pos_tuple not in used_positions:
                    used_positions.add(pos_tuple)
                    self.home_positions.append(Position(x, y))
                    break
    
    def _initialize_agents(self) -> None:
        """Create agents and assign them to homes with household IDs"""
        # First, assign one agent to each home, using the home index as the household_id
        for i in range(min(self.sim_config.num_homes, self.sim_config.num_agents)):
            home_position = self.home_positions[i]
            agent = Agent(
                agent_id=i, 
                household_id=i,  # Assign household_id
                home_position=home_position, 
                sim_config=self.sim_config, 
                epidemic_config=self.epidemic_config
            )
            self.agents.append(agent)
        
        # Then, randomly assign remaining agents to any home
        for i in range(self.sim_config.num_homes, self.sim_config.num_agents):
            home_index = random.randrange(len(self.home_positions))
            home_position = self.home_positions[home_index]
            agent = Agent(
                agent_id=i, 
                household_id=home_index,  # Assign household_id
                home_position=home_position, 
                sim_config=self.sim_config, 
                epidemic_config=self.epidemic_config
            )
            self.agents.append(agent)
    
    def simulate_hour(self) -> None:
        """Simulate one hour of agent behavior using the new memory-driven lifecycle."""
        
        hour_of_day = self.current_hour % 24

        # --- Daily Planning (occurs once in the morning) ---
        if hour_of_day == 7:  # Agent wake-up time
            news = self.government.generate_daily_news()
            living_agents = [agent for agent in self.agents if agent.is_alive()]
            
            # Generate epidemic context for better situational awareness
            epidemic_context = {}
            if self.epidemic_config.enabled and self.metrics.epidemic_metrics:
                em = self.metrics.epidemic_metrics
                total_pop = len(living_agents)
                infection_rate = (em.infected / total_pop * 100) if total_pop > 0 else 0
                epidemic_context = {
                    "infection_percentage": infection_rate,
                    "total_infected": em.infected,
                    "total_population": total_pop
                }
            
            for agent in living_agents:
                agent.wake_up(news, self.current_day, hour_of_day, epidemic_context, 
                             self.llm_decision_maker, self.government_config.policy_style)

            if self.llm_decision_maker:
                # Batch process daily plans
                agent_data = [
                    {"agent_id": agent.agent_id, "memories": agent.memory.get_memories_last_n_days(3, self.current_day)}
                    for agent in living_agents
                ]
                
                if agent_data:
                    batch_plans = self.llm_decision_maker.make_daily_plans_batch(agent_data)
                    for agent, plan in zip(living_agents, batch_plans):
                        agent.make_daily_plan(plan, self.current_day, hour_of_day, self.llm_decision_maker)
            
            # Track daily behaviors after planning is complete
            self.track_daily_behaviors(self.current_day)
            
            # Sync individual agent benefit trackers with population tracker
            for agent in living_agents:
                if hasattr(agent, 'benefit_tracker') and agent.benefit_tracker.daily_benefits:
                    # Register agent tracker with population tracker if not already registered
                    if agent.agent_id not in self.population_benefits.agent_trackers:
                        self.population_benefits.agent_trackers[agent.agent_id] = agent.benefit_tracker
            
            # Record population-level quality of life metrics  
            self.population_benefits.record_population_day(self.current_day)


        # --- Hourly Actions ---
        living_agents = [agent for agent in self.agents if agent.is_alive()]
        for agent in living_agents:
            # Execute plan only during "active" hours
            if 8 <= hour_of_day < 22:
                agent.execute_plan(self.sim_config.grid_size)

            # Update score based on state
            if agent.state == AgentState.OUTSIDE:
                agent.score += self.epidemic_config.timescore_point
            if agent.health_state == HealthState.INFECTED:
                agent.score += self.epidemic_config.timepenalty_infected
            
            # Force agents to return home during night hours (22:00 - 06:00)
            if hour_of_day >= 22 or hour_of_day < 6:
                if agent.state == AgentState.OUTSIDE:
                    agent.go_home(current_day=self.current_day)

            # Update time tracking every hour
            agent.update_time_tracking()

        # --- Interactions and Epidemic Progression (every hour) ---
        self._detect_interactions_and_transmission()
        
        if self.epidemic_config.enabled and self.transmission_engine:
            self.transmission_engine.process_disease_progression(self.agents, self.current_day, self.current_hour)

        # --- End of Day Reflection (occurs once at night) ---
        if hour_of_day == 23:
            living_agents = [agent for agent in self.agents if agent.is_alive()]
            if self.llm_decision_maker:
                # Batch process end-of-day reflections
                agent_data = [
                    {"agent_id": agent.agent_id, "summary": agent.get_daily_summary(self.current_day, hour_of_day)}
                    for agent in living_agents
                ]
                if agent_data:
                    batch_reflections = self.llm_decision_maker.reflect_on_day_batch(agent_data)
                    for agent, reflection in zip(living_agents, batch_reflections):
                        if reflection:  # Only add reflection if one was generated
                            agent._update_daily_memory("reflection", reflection, self.current_day, hour_of_day)
                    
                    # Record comprehensive daily data for professor's requirements
                    news_text = self.government.generate_daily_news() if hasattr(self.government, 'generate_daily_news') else ""
                    valid_reflections = [r for r in batch_reflections if r and r.strip()]
                    self.enhanced_metrics.record_daily_data(
                        agents=living_agents,
                        current_day=self.current_day,
                        news_text=news_text,
                        policy_style=self.government_config.policy_style,
                        reflections=valid_reflections
                    )
                
                for agent in living_agents:
                    agent.end_of_day_cleanup()


        # --- Time Advancement and Metrics ---
        self.metrics.update(self.agents, self.current_hour, self.current_day)
        if self.epidemic_config.enabled:
            self.metrics.epidemic_metrics.update_from_agents(self.agents)
            
            # Track hourly epidemic data
            epidemic_snapshot = {
                'hour': self.current_hour,
                'day': self.current_day,
                'susceptible': self.metrics.epidemic_metrics.susceptible,
                'exposed': self.metrics.epidemic_metrics.exposed,
                'infected': self.metrics.epidemic_metrics.infected,
                'recovered': self.metrics.epidemic_metrics.recovered,
                'dead': self.metrics.epidemic_metrics.dead,
                'infection_rate': self.metrics.epidemic_metrics.infection_rate,
                'total_infections': self.metrics.epidemic_metrics.total_infections,
                'new_transmissions_this_hour': len([e for e in self.metrics.epidemic_metrics.transmission_events 
                                                   if e.hour == self.current_hour and e.successful])
            }
            self.hourly_epidemic_data.append(epidemic_snapshot)

        self.current_hour += 1
        if self.current_hour % 24 == 0:
            self.current_day += 1
        
        # Log memories for Agent 0
        if self.agents:
            agent_0 = self.agents[0]
            if agent_0.memory.history:
                latest_memory = agent_0.memory.history[-1]
                if latest_memory.content != self._last_logged_memory_content:
                    logging.info(f"Agent 0 Memory: {latest_memory}")
                    self._last_logged_memory_content = latest_memory.content
    
    def _detect_interactions_and_transmission(self) -> None:
        """Detect agent interactions and handle disease transmission"""
        position_agents = {}
        
        # Group living agents by position
        living_agents = [agent for agent in self.agents if agent.is_alive()]
        for agent in living_agents:
            pos_key = (agent.current_position.x, agent.current_position.y)
            if pos_key not in position_agents:
                position_agents[pos_key] = []
            position_agents[pos_key].append(agent)
        
        # Process interactions where 2+ agents are at same position
        for pos_key, agents_at_pos in position_agents.items():
            if len(agents_at_pos) >= 2:
                position = Position(pos_key[0], pos_key[1])
                agent_ids = [agent.agent_id for agent in agents_at_pos]
                
                # Determine interaction type
                home_agents = [agent for agent in agents_at_pos if agent.state == AgentState.AT_HOME]
                interaction_type = "home_gathering" if home_agents else "outside_meeting"
                
                # Create interaction record
                interaction = Interaction(
                    timestamp=f"Day {self.current_day}, {self.current_hour:02d}:00",
                    hour=self.current_hour,
                    day=self.current_day,
                    position=position,
                    agent_ids=agent_ids,
                    interaction_type=interaction_type
                )
                
                self.metrics.interaction_history.append(interaction)
                self.metrics.total_interactions += 1
                
                # Record daily interactions and mask observations
                for agent in agents_at_pos:
                    for other_agent in agents_at_pos:
                        if agent.agent_id != other_agent.agent_id:
                            agent.daily_interactions.add(other_agent.agent_id)
                            agent.daily_contact_count += 1  # Count face-to-face contacts
                            # Track mask observations
                            if other_agent.daily_plan.get("wear_mask", False):
                                agent.daily_mask_observations["masked"].add(other_agent.agent_id)
                            else:
                                agent.daily_mask_observations["unmasked"].add(other_agent.agent_id)

                # Exchange messages with LLM (10% chance)
                outside_agents = [agent for agent in agents_at_pos if agent.state == AgentState.OUTSIDE]
                if len(outside_agents) >= 2 and random.random() < 0.00:
                    # Only exchange messages if both agents are outside
                    self._exchange_messages_llm(outside_agents)

                # Handle disease transmission if epidemic is enabled
                if self.epidemic_config.enabled and self.transmission_engine:
                    self._process_transmission_at_location(agents_at_pos)

        # Process household transmission for agents at home
        if self.epidemic_config.enabled and self.transmission_engine:
            for agent in living_agents:
                if agent.state == AgentState.AT_HOME:
                    event = self.transmission_engine.attempt_household_transmission(agent, self.agents, self.current_hour, self.current_day)
                    if event:
                        self.metrics.epidemic_metrics.transmission_events.append(event)

    def _exchange_messages_llm(self, agents_at_location: List[Agent]) -> None:
        """Simulate LLM-generated message exchange between agents at the same location."""
        if not self.llm_decision_maker or len(agents_at_location) < 2:
            return

        # Create a list of all message pairs
        message_pairs = []
        for i in range(len(agents_at_location)):
            for j in range(i + 1, len(agents_at_location)):
                message_pairs.append((agents_at_location[i], agents_at_location[j]))
                message_pairs.append((agents_at_location[j], agents_at_location[i]))

        # Prepare data for batch processing
        messages_data = [
            {
                "sender_id": sender.agent_id,
                "receiver_id": receiver.agent_id,
                "memories": sender.memory.get_memories_last_n_days(3, self.current_day)
            }
            for sender, receiver in message_pairs
        ]

        if not messages_data:
            return

        # Generate all messages in a single batch call
        batch_messages = self.llm_decision_maker.generate_messages_batch(messages_data, self.sim_config.llm_message_max_words)

        # Add generated messages to the receivers' memories
        for (sender, receiver), message in zip(message_pairs, batch_messages):
            receiver.memory.add_memory(
                "message",
                f"From Agent {sender.agent_id}: {message}",
                self.current_day,
                self.current_hour
            )
    
    def _process_transmission_at_location(self, agents_at_location: List[Agent]) -> None:
        """Process potential disease transmission between agents at the same location"""
        # Check all pairs of agents for potential transmission
        for i in range(len(agents_at_location)):
            for j in range(i + 1, len(agents_at_location)):
                agent1, agent2 = agents_at_location[i], agents_at_location[j]
                
                # Try transmission in both directions
                # Agent1 -> Agent2
                event1 = self.transmission_engine.attempt_transmission(
                    agent1, agent2, self.current_hour, self.current_day
                )
                if event1:
                    self.metrics.epidemic_metrics.transmission_events.append(event1)
                
                # Agent2 -> Agent1
                event2 = self.transmission_engine.attempt_transmission(
                    agent2, agent1, self.current_hour, self.current_day
                )
                if event2:
                    self.metrics.epidemic_metrics.transmission_events.append(event2)
    
    def save_agent_memories(self) -> None:
        """Save each agent's memory to a CSV file."""
        results_dir = self.output_dir
        memory_dir = os.path.join(results_dir, "memory")
        if not os.path.exists(memory_dir):
            os.makedirs(memory_dir)

        for agent in self.agents:
            if not agent.memory.history:
                continue

            memory_df = pd.DataFrame([mem.to_dict() for mem in agent.memory.history])
            file_path = os.path.join(memory_dir, f"agent_{agent.agent_id}.csv")
            memory_df.to_csv(file_path, index=False)
        
        print(f"Agent memories saved to {memory_dir}")

    def save_quality_of_life_data(self) -> None:
        """Save quality of life and benefit data to CSV and JSON files."""
        results_dir = self.output_dir
        os.makedirs(results_dir, exist_ok=True)
        
        # Export population benefit data
        benefit_data = self.population_benefits.export_population_data()
        
        # Save daily population metrics
        if benefit_data.get('daily_population_metrics'):
            pop_df = pd.DataFrame(benefit_data['daily_population_metrics'])
            pop_path = os.path.join(results_dir, "quality_of_life_population.csv")
            pop_df.to_csv(pop_path, index=False)
            print(f"📊 Population quality of life metrics saved to {pop_path}")
        
        # Save individual agent benefit data
        individual_data = []
        for agent_id, agent_data in benefit_data.get('individual_agents', {}).items():
            for daily_benefit in agent_data.get('daily_benefits', []):
                row = {
                    'agent_id': agent_id,
                    'day': daily_benefit['day'],
                    'economic': daily_benefit['economic'],
                    'psychological': daily_benefit['psychological'],
                    'social': daily_benefit['social'],
                    'health': daily_benefit['health'],
                    'total_score': daily_benefit['economic'] + daily_benefit['psychological'] + 
                                  daily_benefit['social'] + daily_benefit['health']
                }
                individual_data.append(row)
        
        if individual_data:
            individual_df = pd.DataFrame(individual_data)
            individual_path = os.path.join(results_dir, "quality_of_life_individual.csv")
            individual_df.to_csv(individual_path, index=False)
            print(f"📊 Individual agent quality of life data saved to {individual_path}")
        
        # Save summary statistics
        summary = benefit_data.get('summary', {})
        if summary:
            summary_df = pd.DataFrame([summary])
            summary_path = os.path.join(results_dir, "quality_of_life_summary.csv")
            summary_df.to_csv(summary_path, index=False)
            print(f"📊 Quality of life summary saved to {summary_path}")
        
        # Save complete benefit data as JSON for detailed analysis
        import json
        json_path = os.path.join(results_dir, "complete_benefit_data.json")
        with open(json_path, 'w') as f:
            json.dump(benefit_data, f, indent=2)
        print(f"📊 Complete benefit data saved to {json_path}")
        
        # Export professor's comprehensive three-layer data
        self.enhanced_metrics.export_all_data()

    def save_epidemic_dynamics(self) -> None:
        """Save comprehensive epidemic dynamics data to CSV files."""
        if not self.epidemic_config.enabled:
            print("No epidemic data to save (epidemic disabled)")
            return
            
        results_dir = self.output_dir
        if not os.path.exists(results_dir):
            os.makedirs(results_dir)
        
        epidemic = self.metrics.epidemic_metrics
        
        # 1. Save hourly SEIRD data using tracked data
        if self.hourly_epidemic_data:
            seird_df = pd.DataFrame(self.hourly_epidemic_data)
            seird_path = os.path.join(results_dir, "epidemic_seird_dynamics.csv")
            seird_df.to_csv(seird_path, index=False)
        else:
            print("No hourly epidemic data available")
            return
        
        # 2. Save transmission events
        if epidemic.transmission_events:
            transmission_data = []
            for event in epidemic.transmission_events:
                transmission_data.append({
                    'timestamp': event.timestamp,
                    'hour': event.hour,
                    'day': event.day,
                    'source_agent': event.source_agent_id,
                    'target_agent': event.target_agent_id,
                    'position_x': event.position.x,
                    'position_y': event.position.y,
                    'transmission_probability': event.transmission_probability,
                    'successful': event.successful
                })
            
            transmission_df = pd.DataFrame(transmission_data)
            transmission_path = os.path.join(results_dir, "transmission_events.csv")
            transmission_df.to_csv(transmission_path, index=False)
        
        # 3. Save daily behavior data
        if epidemic.daily_behavior_metrics:
            behavior_data = []
            for daily_behavior in epidemic.daily_behavior_metrics:
                behavior_data.append({
                    'day': daily_behavior.day,
                    'total_agents': daily_behavior.total_agents,
                    'agents_went_out': daily_behavior.agents_went_out,
                    'agents_stayed_home': daily_behavior.agents_stayed_home,
                    'agents_wearing_masks': daily_behavior.agents_wearing_masks,
                    'agents_self_isolating': daily_behavior.agents_self_isolating,
                    'agents_infected_went_out': daily_behavior.agents_infected_went_out,
                    'agents_healthy_went_out': daily_behavior.agents_healthy_went_out,
                    'go_out_rate': daily_behavior.go_out_rate,
                    'mask_wearing_rate': daily_behavior.mask_wearing_rate,
                    'self_isolation_rate': daily_behavior.self_isolation_rate
                })
            
            behavior_df = pd.DataFrame(behavior_data)
            behavior_path = os.path.join(results_dir, "daily_behavior_metrics.csv")
            behavior_df.to_csv(behavior_path, index=False)
        
        # 4. Save epidemic summary statistics
        summary_data = {
            'simulation_duration_hours': self.current_hour,
            'simulation_duration_days': self.current_day,
            'total_agents': self.sim_config.num_agents,
            'initial_infected': self.epidemic_config.initial_infected,
            'transmission_rate': self.epidemic_config.base_transmission_rate,
            'final_susceptible': epidemic.susceptible,
            'final_exposed': epidemic.exposed,
            'final_infected': epidemic.infected,
            'final_recovered': epidemic.recovered,
            'final_dead': epidemic.dead,
            'total_infections': epidemic.total_infections,
            'total_recoveries': epidemic.total_recoveries,
            'total_deaths': epidemic.total_deaths,
            'total_transmission_events': len(epidemic.transmission_events),
            'successful_transmissions': len([e for e in epidemic.transmission_events if e.successful]),
            'attack_rate': ((epidemic.infected + epidemic.recovered + epidemic.dead) / self.sim_config.num_agents) * 100,
            'mortality_rate': (epidemic.dead / max(1, epidemic.total_infections)) * 100,
            'government_policy_style': self.government_config.policy_style,
            'semantic_outcomes_enabled': self.government_config.use_semantic_outcomes
        }
        
        summary_df = pd.DataFrame([summary_data])
        summary_path = os.path.join(results_dir, "epidemic_summary.csv")
        summary_df.to_csv(summary_path, index=False)
        
        print(f"📊 Epidemic dynamics saved:")
        print(f"   • SEIRD time series: {seird_path}")
        if epidemic.transmission_events:
            print(f"   • Transmission events: {transmission_path}")
        if epidemic.daily_behavior_metrics:
            print(f"   • Daily behavior metrics: {behavior_path}")
        print(f"   • Summary statistics: {summary_path}")
        
        # Generate plot if possible
        self.save_epidemic_plot()

    def save_epidemic_plot(self) -> None:
        """Create and save epidemic curve plot if matplotlib is available."""
        if not self.epidemic_config.enabled or not self.hourly_epidemic_data:
            return
            
        try:
            import matplotlib.pyplot as plt
            
            # Prepare data
            hours = [d['hour'] for d in self.hourly_epidemic_data]
            susceptible = [d['susceptible'] for d in self.hourly_epidemic_data]
            exposed = [d['exposed'] for d in self.hourly_epidemic_data]
            infected = [d['infected'] for d in self.hourly_epidemic_data]
            recovered = [d['recovered'] for d in self.hourly_epidemic_data]
            dead = [d['dead'] for d in self.hourly_epidemic_data]
            
            # Create stacked area plot
            fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 15))
            
            # Plot 1: SEIRD dynamics
            ax1.stackplot(hours, susceptible, exposed, infected, recovered, dead,
                         labels=['Susceptible', 'Exposed', 'Infected', 'Recovered', 'Dead'],
                         colors=['lightblue', 'yellow', 'red', 'green', 'black'],
                         alpha=0.7)
            ax1.set_title(f'Epidemic Dynamics - {self.government_config.policy_style.title()} Policy')
            ax1.set_xlabel('Hours')
            ax1.set_ylabel('Number of Agents')
            ax1.legend(loc='upper right')
            ax1.grid(True, alpha=0.3)
            
            # Plot 2: Active cases only
            ax2.plot(hours, infected, 'r-', linewidth=2, label='Infected')
            ax2.plot(hours, exposed, 'y--', linewidth=2, label='Exposed')
            ax2.set_title('Active Cases Over Time')
            ax2.set_xlabel('Hours')
            ax2.set_ylabel('Number of Agents')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
            
            # Plot 3: Daily behavior patterns (if available)
            if self.metrics.epidemic_metrics.daily_behavior_metrics:
                behavior_data = self.metrics.epidemic_metrics.daily_behavior_metrics
                days = [b.day for b in behavior_data]
                go_out_rates = [b.go_out_rate for b in behavior_data]
                mask_rates = [b.mask_wearing_rate for b in behavior_data]
                isolation_rates = [b.self_isolation_rate for b in behavior_data]
                
                ax3.plot(days, go_out_rates, 'b-', linewidth=2, label='Go Out Rate (%)')
                ax3.plot(days, mask_rates, 'g--', linewidth=2, label='Mask Wearing Rate (%)')
                ax3.plot(days, isolation_rates, 'm:', linewidth=2, label='Self-Isolation Rate (%)')
                ax3.set_title('Daily Behavior Patterns')
                ax3.set_xlabel('Days')
                ax3.set_ylabel('Percentage (%)')
                ax3.legend()
                ax3.grid(True, alpha=0.3)
            else:
                ax3.text(0.5, 0.5, 'No daily behavior data available', 
                        ha='center', va='center', transform=ax3.transAxes)
            
            plt.tight_layout()
            
            # Save plot
            results_dir = self.output_dir
            plot_path = os.path.join(results_dir, f"epidemic_curve_{self.government_config.policy_style}.png")
            plt.savefig(plot_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            print(f"   • Epidemic curve plot: {plot_path}")
            
        except ImportError:
            print("   • Matplotlib not available - skipping epidemic plot generation")
        except Exception as e:
            print(f"   • Error creating epidemic plot: {e}")

    def run_simulation(self, max_hours: int = None) -> None:
        """Run the simulation with real-time visualization"""
        max_hours = max_hours or self.sim_config.max_hours
        
        print(f"🏠 Starting ABM Simulation")
        print(f"Grid: {self.sim_config.grid_size}x{self.sim_config.grid_size}, "
              f"Agents: {self.sim_config.num_agents}, "
              f"Homes: {self.sim_config.num_homes}, "
              f"Hours: {max_hours}")
        
        epidemic_status = "✅ Enabled" if self.epidemic_config.enabled else "❌ Disabled"
        print(f"🦠 Epidemic: {epidemic_status}")
        if self.epidemic_config.enabled:
            print(f"   Initial infected: {self.epidemic_config.initial_infected}")
            print(f"   Initial exposed: {self.epidemic_config.initial_exposed}")
            print(f"   Transmission rate: {self.epidemic_config.base_transmission_rate}")
        print("=" * 80)

        # Seed initial infection if epidemic is enabled
        if self.epidemic_config.enabled and self.transmission_engine:
            self.transmission_engine.seed_infection(
                self.agents, 
                self.epidemic_config.initial_infected,
                self.epidemic_config.initial_exposed,
                self.current_day, 
                self.current_hour
            )
        
        try:
            for step in range(max_hours):
                self.simulate_hour()
                self.renderer.display_simulation(
                    self.agents, 
                    self.metrics, 
                    self.viz_config.use_colors,
                    self.viz_config.legend_style,
                    self.viz_config.show_home_interactions,
                    self.viz_config.clear_screen
                )
                
                # Show progress
                if self.viz_config.show_progress:
                    progress = (step + 1) / max_hours * 100
                    print(f"Progress: {step + 1}/{max_hours} ({progress:.1f}%)")
                
                time.sleep(self.sim_config.delay)
                
        except KeyboardInterrupt:
            print("\n\n✋ Simulation stopped by user!")
        finally:
            self._display_final_summary()
            self.save_agent_memories()
            self.save_quality_of_life_data()  # Save benefit and quality of life data
            if self.epidemic_config.enabled:
                self.save_epidemic_dynamics()
                self.generate_epidemic_report()
            self.save_epidemic_dynamics()
    
    def generate_report(self, hours: int = 24) -> None:
        """Generate a comprehensive activity report"""
        print("📊 Generating Activity Report...")
        print("=" * 60)
        
        # Seed initial infection if epidemic is enabled and not yet seeded
        if self.epidemic_config.enabled and self.transmission_engine and not self.current_hour:
            self.transmission_engine.seed_infection(
                self.agents,
                self.epidemic_config.initial_infected,
                self.epidemic_config.initial_exposed,
                self.current_day,
                self.current_hour
            )

        hourly_data = []
        
        for _ in range(hours):
            self.simulate_hour()
            hourly_data.append({
                'hour': self.current_hour,
                'at_home': self.metrics.agents_at_home,
                'outside': self.metrics.agents_outside,
                'activity': self.metrics.activity_percentage,
                'infected': self.metrics.epidemic_metrics.infected if self.epidemic_config.enabled else 0
            })
        
        # Display report
        if self.epidemic_config.enabled:
            print("Hour  | Home | Out | Activity Level      | Infected")
            print("------|------|-----|---------------------" + "|" + "-" * 10)
        else:
            print("Hour  | Home | Out | Activity Level")
            print("------|------|-----|" + "-" * 20)
        
        for data in hourly_data:
            activity_bar = "█" * int(data['activity'] / 5) + "░" * (20 - int(data['activity'] / 5))
            if self.epidemic_config.enabled:
                print(f"{data['hour']:02d}:00 | {data['at_home']:4d} | {data['outside']:3d} | [{activity_bar}] | {data['infected']:3d}")
            else:
                print(f"{data['hour']:02d}:00 | {data['at_home']:4d} | {data['outside']:3d} | [{activity_bar}]")
        
        # Summary
        avg_activity = sum(d['activity'] for d in hourly_data) / len(hourly_data)
        peak_hour = max(hourly_data, key=lambda x: x['activity'])
        quiet_hour = min(hourly_data, key=lambda x: x['activity'])
        
        print(f"\n📈 Summary:")
        print(f"Average Activity: {avg_activity:.1f}%")
        print(f"Peak Activity: {peak_hour['activity']:.1f}% at {peak_hour['hour']:02d}:00")
        print(f"Quiet Period: {quiet_hour['activity']:.1f}% at {quiet_hour['hour']:02d}:00")
        
        if self.epidemic_config.enabled:
            final_infected = self.metrics.epidemic_metrics.infected
            final_recovered = self.metrics.epidemic_metrics.recovered
            final_dead = self.metrics.epidemic_metrics.dead
            print(f"Final Epidemic State: {final_infected} infected, {final_recovered} recovered, {final_dead} dead")
    
    def generate_epidemic_report(self) -> None:
        """Generate a comprehensive epidemic report with basic ASCII visualization."""
        if not self.epidemic_config.enabled or not self.hourly_epidemic_data:
            return
            
        print("\n" + "="*80)
        print("📊 EPIDEMIC DYNAMICS REPORT")
        print("="*80)
        
        epidemic = self.metrics.epidemic_metrics
        data = self.hourly_epidemic_data
        
        # Basic statistics
        print(f"\n📈 FINAL STATISTICS:")
        print(f"   Duration: {self.current_day} days ({self.current_hour} hours)")
        print(f"   Population: {self.sim_config.num_agents} agents")
        print(f"   Initial infected: {self.epidemic_config.initial_infected}")
        print(f"   Initial exposed: {self.epidemic_config.initial_exposed}")
        print(f"   Transmission rate: {self.epidemic_config.base_transmission_rate:.2%}")
        print(f"   Government policy: {self.government_config.policy_style}")
        
        print(f"\n🦠 FINAL HEALTH STATE:")
        print(f"   Susceptible: {epidemic.susceptible:>4d} ({epidemic.susceptible/self.sim_config.num_agents:.1%})")
        print(f"   Exposed:     {epidemic.exposed:>4d} ({epidemic.exposed/self.sim_config.num_agents:.1%})")
        print(f"   Infected:    {epidemic.infected:>4d} ({epidemic.infected/self.sim_config.num_agents:.1%})")
        print(f"   Recovered:   {epidemic.recovered:>4d} ({epidemic.recovered/self.sim_config.num_agents:.1%})")
        print(f"   Dead:        {epidemic.dead:>4d} ({epidemic.dead/self.sim_config.num_agents:.1%})")
        
        # Calculate key epidemiological metrics
        total_affected = epidemic.infected + epidemic.recovered + epidemic.dead
        attack_rate = (total_affected / self.sim_config.num_agents) * 100
        case_fatality_rate = (epidemic.dead / max(1, total_affected)) * 100
        
        print(f"\n📊 EPIDEMIOLOGICAL METRICS:")
        print(f"   Attack Rate: {attack_rate:.1f}% (proportion of population infected)")
        print(f"   Case Fatality Rate: {case_fatality_rate:.1f}% (deaths among cases)")
        print(f"   Total Transmissions: {len([e for e in epidemic.transmission_events if e.successful])}")
        print(f"   Peak Infected: {max((d['infected'] for d in data), default=0)}")
        
        # Simple ASCII epidemic curve (last 48 hours or all data if less)
        print(f"\n📈 EPIDEMIC CURVE (Infected Count Over Time):")
        recent_data = data[-48:] if len(data) > 48 else data
        max_infected = max((d['infected'] for d in recent_data), default=1)
        
        print("Hour | Infected | " + " " * 40 + "Chart")
        print("-" * 60)
        
        for d in recent_data[-24:]:  # Show last 24 hours
            bar_length = int((d['infected'] / max(max_infected, 1)) * 30)
            bar = "█" * bar_length + "░" * (30 - bar_length)
            print(f"{d['hour']:>4d} | {d['infected']:>8d} | {bar} {d['infected']}")
        
        # Show transmission hotspots if available
        if epidemic.transmission_events:
            transmission_positions = {}
            for event in epidemic.transmission_events:
                if event.successful:
                    pos_key = (event.position.x, event.position.y)
                    transmission_positions[pos_key] = transmission_positions.get(pos_key, 0) + 1
            
            if transmission_positions:
                hotspots = sorted(transmission_positions.items(), key=lambda x: x[1], reverse=True)[:5]
                print(f"\n🔥 TRANSMISSION HOTSPOTS (Top 5):")
                for i, ((x, y), count) in enumerate(hotspots, 1):
                    print(f"   {i}. Position ({x:>2d},{y:>2d}): {count} transmissions")
        
        # Show daily behavior patterns
        if epidemic.daily_behavior_metrics:
            print(f"\n🚶 DAILY BEHAVIOR PATTERNS:")
            print("Day | Go Out | Stay Home | Mask Rate | Isolation | Infected Out")
            print("----|--------|-----------|-----------|-----------|-------------")
            
            for behavior in epidemic.daily_behavior_metrics[-10:]:  # Show last 10 days
                print(f"{behavior.day:>3d} | {behavior.agents_went_out:>6d} | {behavior.agents_stayed_home:>9d} | "
                      f"{behavior.mask_wearing_rate:>7.1f}% | {behavior.agents_self_isolating:>7d} | "
                      f"{behavior.agents_infected_went_out:>11d}")
            
            # Behavior summary statistics
            avg_go_out_rate = sum(b.go_out_rate for b in epidemic.daily_behavior_metrics) / len(epidemic.daily_behavior_metrics)
            avg_mask_rate = sum(b.mask_wearing_rate for b in epidemic.daily_behavior_metrics) / len(epidemic.daily_behavior_metrics)
            avg_isolation_rate = sum(b.self_isolation_rate for b in epidemic.daily_behavior_metrics) / len(epidemic.daily_behavior_metrics)
            
            print(f"\n📈 BEHAVIOR AVERAGES:")
            print(f"   Average go-out rate: {avg_go_out_rate:.1f}%")
            print(f"   Average mask-wearing rate: {avg_mask_rate:.1f}%")
            print(f"   Average self-isolation rate: {avg_isolation_rate:.1f}%")
        
        print("\n" + "="*80)

    def _display_final_summary(self) -> None:
        """Display final simulation summary"""
        print(f"\n📊 Final Summary:")
        print(f"   Simulated Time: {self.current_day} days, {self.current_hour} hours")
        print(f"   Peak Activity: {self.metrics.peak_activity:.1f}%")
        print(f"   Total Trips: {self.metrics.total_trips}")
        print(f"   Total Interactions: {self.metrics.total_interactions}")
        
        if self.epidemic_config.enabled:
            epidemic = self.metrics.epidemic_metrics
            print(f"   Final Health State: S:{epidemic.susceptible} E:{epidemic.exposed} I:{epidemic.infected} R:{epidemic.recovered} D:{epidemic.dead}")
            print(f"   Total Transmissions: {len([e for e in epidemic.transmission_events if e.successful])}")
    
    def track_daily_behaviors(self, day: int) -> None:
        """Track daily behavior patterns across all agents"""
        from models.metrics import DailyBehaviorMetrics
        from models.enums import HealthState
        
        living_agents = [agent for agent in self.agents if agent.is_alive()]
        
        # Count different behaviors
        agents_went_out = sum(1 for agent in living_agents if agent.daily_plan.get('go_out', False))
        agents_stayed_home = len(living_agents) - agents_went_out
        agents_wearing_masks = sum(1 for agent in living_agents 
                                 if agent.daily_plan.get('go_out', False) and agent.daily_plan.get('wear_mask', False))
        agents_self_isolating = sum(1 for agent in living_agents if agent.should_isolate())
        
        # Health-specific behaviors
        agents_infected_went_out = sum(1 for agent in living_agents 
                                     if agent.health_state == HealthState.INFECTED and agent.daily_plan.get('go_out', False))
        agents_healthy_went_out = sum(1 for agent in living_agents 
                                    if agent.health_state == HealthState.SUSCEPTIBLE and agent.daily_plan.get('go_out', False))
        
        # Create daily behavior metrics
        daily_metrics = DailyBehaviorMetrics(
            day=day,
            total_agents=len(living_agents),
            agents_went_out=agents_went_out,
            agents_stayed_home=agents_stayed_home,
            agents_wearing_masks=agents_wearing_masks,
            agents_self_isolating=agents_self_isolating,
            agents_infected_went_out=agents_infected_went_out,
            agents_healthy_went_out=agents_healthy_went_out
        )
        daily_metrics.calculate_rates()
        
        # Store in epidemic metrics
        if self.epidemic_config.enabled:
            self.metrics.epidemic_metrics.daily_behavior_metrics.append(daily_metrics)
        
        # Log daily behavior summary
        print(f"📊 Day {day} Behaviors: {agents_went_out}/{len(living_agents)} went out ({daily_metrics.go_out_rate:.1f}%), "
              f"{agents_wearing_masks} wore masks ({daily_metrics.mask_wearing_rate:.1f}%), "
              f"{agents_self_isolating} self-isolating ({daily_metrics.self_isolation_rate:.1f}%)")