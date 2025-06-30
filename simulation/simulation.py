"""
Main simulation controller with modular design.
"""

import time
import random
from typing import List

from config.settings import SimulationConfig, EpidemicConfig, VisualizationConfig
from models.agent import Agent
from models.position import Position
from models.metrics import SimulationMetrics, Interaction
from models.enums import AgentState, TimeOfDay, HealthState
from epidemic.transmission import TransmissionEngine
from visualization.renderer import ColorfulTerminalRenderer

class Government:
    """Represents the government, which can issue news and policies."""
    def __init__(self, simulation_metrics: SimulationMetrics):
        self.metrics = simulation_metrics

    def generate_daily_news(self) -> str:
        """Generate a daily news bulletin with epidemic statistics."""
        epidemic_metrics = self.metrics.epidemic_metrics
        if not epidemic_metrics:
            return "All is well. No health concerns to report."

        return (
            f"Government News: Day {self.metrics.current_day} - "
            f"{epidemic_metrics.infected} active cases, "
            f"{epidemic_metrics.total_deaths} total deaths. "
            f"Stay vigilant!"
        )



import logging

# Set up logging
logging.basicConfig(filename='simulation_log.txt', level=logging.INFO, 
                    format='%(asctime)s - %(message)s', filemode='w')

class ABMSimulation:
    """Main simulation controller with enhanced features and epidemic transmission"""
    
    def __init__(self, 
                 sim_config: SimulationConfig = None,
                 epidemic_config: EpidemicConfig = None,
                 viz_config: VisualizationConfig = None):
        
        # Use provided configs or defaults
        self.sim_config = sim_config or SimulationConfig()
        self.epidemic_config = epidemic_config or EpidemicConfig()
        self.viz_config = viz_config or VisualizationConfig()
        
        # Core simulation components
        self.agents: List[Agent] = []
        self.home_positions: List[Position] = []
        self.metrics = SimulationMetrics()
        self.renderer = ColorfulTerminalRenderer(self.sim_config.grid_size)
        self.government = Government(self.metrics)
        
        # Epidemic components
        self.transmission_engine = None
        if self.epidemic_config.enabled:
            self.transmission_engine = TransmissionEngine(
                base_transmission_rate=self.epidemic_config.base_transmission_rate,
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
        """Create agents and assign them to homes"""
        # First, assign one agent to each home
        for i in range(min(self.sim_config.num_homes, self.sim_config.num_agents)):
            home_position = self.home_positions[i]
            agent = Agent(i, home_position)
            self.agents.append(agent)
        
        # Then, randomly assign remaining agents to any home
        for i in range(self.sim_config.num_homes, self.sim_config.num_agents):
            home_position = random.choice(self.home_positions)
            agent = Agent(i, home_position)
            self.agents.append(agent)
    
    def simulate_hour(self) -> None:
        """Simulate one hour of agent behavior with epidemic transmission"""
        current_period = TimeOfDay.get_current_period(self.current_hour % 24)
        
        # Agent behavior simulation
        for agent in self.agents:
            # Update score based on state
            if agent.state == AgentState.OUTSIDE:
                agent.score += self.epidemic_config.timescore_point
            if agent.health_state == HealthState.INFECTED:
                agent.score += self.epidemic_config.timepenalty_infected
            
            # Update time tracking
            agent.update_time_tracking()
            
            # Make behavioral decisions
            if agent.state == AgentState.AT_HOME:
                if agent.should_leave_home(current_period, self.current_day, self.current_hour):
                    agent.leave_home(self.sim_config.grid_size)
            else:
                # Move randomly
                agent.move_randomly(self.sim_config.grid_size, self.home_positions)
                
                # Consider returning home
                if agent.should_return_home(current_period, self.current_day, self.current_hour):
                    agent.go_home(self.current_day)
        
        # Detect interactions and handle transmission
        self._detect_interactions_and_transmission()
        
        # Process disease progression (if epidemic is enabled)
        if self.epidemic_config.enabled and self.transmission_engine:
            progression_events = self.transmission_engine.process_disease_progression(self.agents, self.current_day, self.current_hour)
            # Could log these events if needed
        
        # Advance time
        self.current_hour += 1
        if self.current_hour >= 24:
            self.current_hour = 0
            self.current_day += 1
            
            # Broadcast daily news
            news = self.government.generate_daily_news()
            for agent in self.agents:
                agent.memory.add_memory("news", news, self.current_day, self.current_hour)

            # Daily reset for all agents
            for agent in self.agents:
                agent.daily_reset(self.current_day, self.current_hour)
        
        # Log memories for Agent 0
        if self.agents:
            agent_0 = self.agents[0]
            if agent_0.memory.history:
                latest_memory = agent_0.memory.history[-1]
                if latest_memory.content != self._last_logged_memory_content:
                    logging.info(f"Agent 0 Memory: {latest_memory}")
                    self._last_logged_memory_content = latest_memory.content

        # Update metrics
        self.metrics.update(self.agents, self.current_hour, self.current_day)
        if self.epidemic_config.enabled:
            self.metrics.epidemic_metrics.update_from_agents(self.agents)
    
    def _detect_interactions_and_transmission(self) -> None:
        """Detect agent interactions and handle disease transmission"""
        position_agents = {}
        
        # Group agents by position
        for agent in self.agents:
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
                
                # Record daily interactions
                for agent in agents_at_pos:
                    for other_agent in agents_at_pos:
                        if agent.agent_id != other_agent.agent_id:
                            agent.daily_interactions.add(other_agent.agent_id)

                # Exchange messages with a certain probability
                if random.random() < 0.1: # 10% chance to exchange messages
                    self._exchange_messages(agents_at_pos)

                # Handle disease transmission if epidemic is enabled
                if self.epidemic_config.enabled and self.transmission_engine:
                    self._process_transmission_at_location(agents_at_pos)

    def _exchange_messages(self, agents_at_location: List[Agent]) -> None:
        """Simulate message exchange between agents at the same location."""
        for i in range(len(agents_at_location)):
            for j in range(i + 1, len(agents_at_location)):
                agent1 = agents_at_location[i]
                agent2 = agents_at_location[j]

                # Agent 1 sends a message to Agent 2
                message = f"Hello from Agent {agent1.agent_id}!"
                agent2.memory.add_memory("message", message, self.current_day, self.current_hour)

                # Agent 2 sends a message to Agent 1
                message = f"Hello from Agent {agent2.agent_id}!"
                agent1.memory.add_memory("message", message, self.current_day, self.current_hour)
    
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
            print(f"   Transmission rate: {self.epidemic_config.base_transmission_rate}")
        print("=" * 80)

        # Seed initial infection if epidemic is enabled
        if self.epidemic_config.enabled and self.transmission_engine:
            self.transmission_engine.seed_infection(self.agents, self.epidemic_config.initial_infected, self.current_day, self.current_hour)
        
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
            self._display_final_summary()
    
    def generate_report(self, hours: int = 24) -> None:
        """Generate a comprehensive activity report"""
        print("📊 Generating Activity Report...")
        print("=" * 60)
        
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
            print("------|------|-----|---------------------|----------")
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
