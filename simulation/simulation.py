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
from models.government import Government
from models.position import Position
from models.metrics import SimulationMetrics
from models.enums import AgentState, HealthState
from services.llm_qol_service import LLMQoLService
from models.enhanced_metrics import EnhancedMetricsTracker
from epidemic.transmission import TransmissionEngine
from visualization.renderer import ColorfulTerminalRenderer
from services.decision_service import DecisionService
# from services.benefit_service import BenefitService  # DISABLED - using LLM QoL only
from services.interaction_service import InteractionService

# Set up logging
logging.basicConfig(filename='simulation_log.txt', level=logging.INFO, 
                    format='%(asctime)s - %(message)s', filemode='w')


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
        self.school_positions: List[Position] = []  # Fixed school locations
        self.workplace_positions: List[Position] = []  # Fixed workplace locations
        self.metrics = SimulationMetrics()
        self.llm_qol_service = None  # Will be initialized with LLM decision maker
        self.enhanced_metrics = EnhancedMetricsTracker(self.output_dir)  # Professor's comprehensive tracking
        self.renderer = ColorfulTerminalRenderer(self.sim_config.grid_size)
        self.government = Government(self.metrics, self.llm_decision_maker, self.government_config)
        self.daily_news = ""  # Store daily news to avoid regenerating
        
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
                immunity_duration=self.epidemic_config.immunity_duration,
                asymptomatic_rate=getattr(self.epidemic_config, 'asymptomatic_rate', 0.3),
                isolation_compliance_rate=getattr(self.epidemic_config, 'isolation_compliance_rate', 0.7)
            )
        
        # Service layer (initialized after transmission engine)
        self.decision_service = DecisionService(self.llm_decision_maker)
        # Initialize LLM QoL service if LLM decision maker is available
        if self.llm_decision_maker:
            self.llm_qol_service = LLMQoLService(self.llm_decision_maker)
        self.interaction_service = InteractionService(self.metrics, self.transmission_engine)
        
        # Time tracking
        self.current_hour = 0
        self.current_day = 0
        self._last_logged_memory_content = None
        
        # Initialize simulation
        self._initialize_homes()
        self._initialize_agents()
        self._initialize_locations()  # Create schools and workplaces
        self._assign_agent_roles_and_schedules()  # Assign roles and generate fixed schedules
        
        
    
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

    def _initialize_locations(self) -> None:
        """Create fixed school and workplace positions."""
        # Create schools (10% of homes, min 3)
        num_schools = max(3, self.sim_config.num_homes // 10)
        # Create workplaces (20% of homes, min 5)
        num_workplaces = max(5, self.sim_config.num_homes // 5)

        used_positions = set((pos.x, pos.y) for pos in self.home_positions)

        # Create schools
        for _ in range(num_schools):
            while True:
                x = random.randint(0, self.sim_config.grid_size - 1)
                y = random.randint(0, self.sim_config.grid_size - 1)
                pos_tuple = (x, y)

                if pos_tuple not in used_positions:
                    used_positions.add(pos_tuple)
                    self.school_positions.append(Position(x, y))
                    break

        # Create workplaces
        for _ in range(num_workplaces):
            while True:
                x = random.randint(0, self.sim_config.grid_size - 1)
                y = random.randint(0, self.sim_config.grid_size - 1)
                pos_tuple = (x, y)

                if pos_tuple not in used_positions:
                    used_positions.add(pos_tuple)
                    self.workplace_positions.append(Position(x, y))
                    break

    def _assign_agent_roles_and_schedules(self) -> None:
        """
        Assign each agent a role (student/worker/stay_home) and generate fixed daily schedule.
        Proportions: 25% students, 55% workers, 20% stay-at-home
        """
        num_agents = len(self.agents)
        num_students = int(num_agents * 0.25)
        num_workers = int(num_agents * 0.55)
        # Rest are stay-at-home

        # Shuffle agents for random role assignment
        agent_indices = list(range(num_agents))
        random.shuffle(agent_indices)

        # Assign students
        for i in range(num_students):
            agent = self.agents[agent_indices[i]]
            agent.role = "student"
            # Assign to nearest school
            nearest_school_idx = self._find_nearest_location(agent.home_position, self.school_positions)
            agent.assigned_location_id = nearest_school_idx
            agent.assigned_location_position = self.school_positions[nearest_school_idx]
            # Generate student schedule: school from 8am to 3pm, home otherwise
            agent.daily_schedule = self._generate_student_schedule()

        # Assign workers
        for i in range(num_students, num_students + num_workers):
            agent = self.agents[agent_indices[i]]
            agent.role = "worker"
            # Assign to nearest workplace
            nearest_workplace_idx = self._find_nearest_location(agent.home_position, self.workplace_positions)
            agent.assigned_location_id = nearest_workplace_idx
            agent.assigned_location_position = self.workplace_positions[nearest_workplace_idx]
            # Generate worker schedule: work from 9am to 6pm, home otherwise
            agent.daily_schedule = self._generate_worker_schedule()

        # Assign stay-at-home
        for i in range(num_students + num_workers, num_agents):
            agent = self.agents[agent_indices[i]]
            agent.role = "stay_home"
            agent.assigned_location_id = None
            agent.assigned_location_position = None
            # Generate stay-home schedule: always at home
            agent.daily_schedule = self._generate_stay_home_schedule()

    def _find_nearest_location(self, home_pos: Position, locations: List[Position]) -> int:
        """Find the nearest location to a given home position."""
        min_distance = float('inf')
        nearest_idx = 0

        for idx, loc_pos in enumerate(locations):
            distance = home_pos.distance_to(loc_pos)
            if distance < min_distance:
                min_distance = distance
                nearest_idx = idx

        return nearest_idx

    def _generate_student_schedule(self) -> Dict[int, str]:
        """Generate fixed daily schedule for students: school 8am-3pm."""
        schedule = {}
        for hour in range(24):
            if 8 <= hour < 15:  # 8am to 2:59pm
                schedule[hour] = "school"
            else:
                schedule[hour] = "home"
        return schedule

    def _generate_worker_schedule(self) -> Dict[int, str]:
        """Generate fixed daily schedule for workers: work 9am-6pm."""
        schedule = {}
        for hour in range(24):
            if 9 <= hour < 18:  # 9am to 5:59pm
                schedule[hour] = "workplace"
            else:
                schedule[hour] = "home"
        return schedule

    def _generate_stay_home_schedule(self) -> Dict[int, str]:
        """Generate fixed daily schedule for stay-at-home: always home."""
        schedule = {}
        for hour in range(24):
            schedule[hour] = "home"
        return schedule

    def simulate_hour(self) -> None:
        """Simulate one hour of agent behavior using the new memory-driven lifecycle."""
        hour_of_day = self.current_hour % 24

        # Morning routine: daily planning and news
        if hour_of_day == 7:
            self._handle_morning_routine()

        # Hourly actions for all agents
        self._process_hourly_actions(hour_of_day)

        # Interactions and epidemic transmission
        self._handle_interactions_and_transmission()

        # End of day reflection and cleanup
        if hour_of_day == 23:
            self._handle_end_of_day()

        # Update metrics and advance time
        self._update_metrics_and_advance_time()

    def _handle_morning_routine(self) -> None:
        """Handle morning routine: news, wake up agents, daily planning."""
        self.daily_news = self.government.generate_daily_news()
        living_agents = self._get_living_agents()
        
        # Generate epidemic context
        epidemic_context = self._get_epidemic_context(living_agents)
        
        # Update rule-based decision maker with epidemic context if applicable
        if self.llm_decision_maker and hasattr(self.llm_decision_maker, 'update_epidemic_context'):
            infection_rate = epidemic_context.get('infection_percentage', 0) / 100.0
            self.llm_decision_maker.update_epidemic_context(infection_rate, self.current_day)
        
        # Wake up all agents
        for agent in living_agents:
            agent.wake_up(self.daily_news, self.current_day, 7, epidemic_context, 
                         self.llm_decision_maker, self.government_config.policy_style)

        # Process daily plans using decision service
        self.decision_service.process_daily_plans(living_agents, self.current_day)
        
        # Track daily behavior patterns
        self.track_daily_behaviors(self.current_day)

        # NOTE: QoL assessment moved to end of simulation (see save_quality_of_life_data)
        # Agents will reflect on the ENTIRE 30-day experience in one final assessment
        # instead of evaluating each day independently

    def _process_hourly_actions(self, hour_of_day: int) -> None:
        """Process hourly actions for all living agents."""
        living_agents = self._get_living_agents()

        for agent in living_agents:
            # Execute plans during active hours
            if 8 <= hour_of_day < 22:
                agent.execute_plan(current_hour=hour_of_day)
            
            # Enforce night curfew
            if hour_of_day >= 22 or hour_of_day < 6:
                if agent.state == AgentState.OUTSIDE:
                    agent.go_home(current_day=self.current_day)

            agent.update_time_tracking()

    def _handle_interactions_and_transmission(self) -> None:
        """Handle agent interactions and disease transmission."""
        # Use interaction service for social dynamics
        self.interaction_service.detect_and_process_interactions(
            self.agents, self.current_hour, self.current_day)

        # Handle epidemic transmission separately
        if self.epidemic_config.enabled and self.transmission_engine:
            # Process household transmission for agents at home
            for agent in self.agents:
                if agent.state == AgentState.AT_HOME and agent.health_state == HealthState.SUSCEPTIBLE:
                    event = self.transmission_engine.attempt_household_transmission(
                        agent, self.agents, self.current_hour, self.current_day)
                    if event:
                        self.metrics.epidemic_metrics.transmission_events.append(event)

            # Process disease state transitions (SEIRD)
            self.transmission_engine.process_disease_progression(
                self.agents, self.current_day, self.current_hour)

    def _handle_end_of_day(self) -> None:
        """Handle end of day reflections and data collection."""
        living_agents = self._get_living_agents()

        # Use decision service for end-of-day reflections (pass today's news)
        valid_reflections = self.decision_service.process_end_of_day_reflections(
            living_agents, self.current_day, self.daily_news
        )
        
        # Record comprehensive daily data if we have reflections
        if valid_reflections:
            self.enhanced_metrics.record_daily_data(
                agents=living_agents,
                current_day=self.current_day,
                news_text=self.daily_news,
                policy_style=self.government_config.policy_style,
                reflections=valid_reflections
            )
        
        for agent in living_agents:
            agent.end_of_day_cleanup()

    def _update_metrics_and_advance_time(self) -> None:
        """Update metrics and advance simulation time."""
        self.metrics.update(self.agents, self.current_hour, self.current_day)
        
        if self.epidemic_config.enabled:
            self._update_epidemic_metrics()
        
        # Advance time
        self.current_hour += 1
        if self.current_hour % 24 == 0:
            self.current_day += 1
        
        self._log_agent_memory()

    def _get_living_agents(self) -> List[Agent]:
        """Get all living agents."""
        return [agent for agent in self.agents if agent.is_alive()]

    def _get_epidemic_context(self, living_agents: List[Agent]) -> Dict:
        """Generate epidemic context for agent awareness."""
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
        return epidemic_context




    def _update_epidemic_metrics(self) -> None:
        """Update epidemic metrics and tracking data."""
        self.metrics.epidemic_metrics.update_from_agents(self.agents)
        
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

    def _log_agent_memory(self) -> None:
        """Log agent memory for debugging purposes."""
        if self.agents:
            agent_0 = self.agents[0]
            if agent_0.memory.history:
                latest_memory = agent_0.memory.history[-1]
                if latest_memory.content != self._last_logged_memory_content:
                    logging.info(f"Agent 0 Memory: {latest_memory}")
                    self._last_logged_memory_content = latest_memory.content
    
    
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
        """Save LLM-based Quality of Life data (self-assessed)."""
        results_dir = self.output_dir
        os.makedirs(results_dir, exist_ok=True)

        # Collect final QoL assessment from LLM agents (once at end of simulation)
        if self.llm_qol_service:
            living_agents = self._get_living_agents()
            self.llm_qol_service.collect_final_qol(living_agents, self.current_day)

            # Save QoL data
            self.llm_qol_service.save_qol_data(results_dir)

            # Print cost summary for QoL assessments
            cost_impact = self.llm_qol_service.get_cost_impact()
            if cost_impact['qol_calls'] > 0:
                print(f"💰 QoL Assessment Cost: {cost_impact['qol_calls']} calls, "
                      f"~${cost_impact['estimated_cost']:.4f}")
        else:
            # No LLM QoL service - create empty files for consistency
            print("📊 No LLM QoL service - creating empty QoL files")
            empty_summary = {
                'recent_economic_avg': 0.0,
                'recent_psychological_avg': 0.0,
                'recent_social_avg': 0.0, 
                'recent_health_avg': 0.0,
                'recent_total_avg': 0.0,
                'total_days_tracked': 0,
                'agent_type': 'rule_based'
            }
            summary_df = pd.DataFrame([empty_summary])
            summary_path = os.path.join(results_dir, "quality_of_life_summary.csv")
            summary_df.to_csv(summary_path, index=False)
            print(f"📊 Empty QoL summary saved for rule-based agents")
        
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
            'household_transmission_rate': self.epidemic_config.household_transmission_rate,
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
            'attack_rate': (epidemic.total_infections / self.sim_config.num_agents) * 100,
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

        # Initialize daily plans for Day 0 to prevent unprotected transmission hours 0-6
        # This ensures agents have their masks set from the beginning
        living_agents = self._get_living_agents()
        self.decision_service.process_daily_plans(living_agents, self.current_day)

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

            # Initialize daily plans for Day 0 to prevent unprotected transmission hours 0-6
            # This ensures agents have their masks set from the beginning
            living_agents = self._get_living_agents()
            self.decision_service.process_daily_plans(living_agents, self.current_day)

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

        # Save all data (same as run_simulation)
        self.save_agent_memories()
        self.save_quality_of_life_data()
        if self.epidemic_config.enabled:
            self.save_epidemic_dynamics()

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