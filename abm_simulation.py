#!/usr/bin/env python3
"""
Agent-Based Model (ABM) Terminal Simulation
A clean, colorful terminal-based visualization system for agent behavior modeling
"""

import random
import time
import os
import sys
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from enum import Enum
import argparse


class AgentState(Enum):
    """Agent activity states"""
    AT_HOME = "home"
    OUTSIDE = "outside"


class TimeOfDay(Enum):
    """Time periods with activity characteristics"""
    NIGHT = (0, 5, "Night", "🌌", 0.05)
    DAWN = (6, 8, "Dawn", "🌅", 0.25)
    MORNING = (9, 11, "Morning", "☀️", 0.65)
    NOON = (12, 14, "Noon", "🌞", 0.60)
    AFTERNOON = (15, 17, "Afternoon", "☀️", 0.55)
    EVENING = (18, 20, "Evening", "🌇", 0.40)
    LATE_NIGHT = (21, 23, "Late Night", "🌙", 0.15)

    def __init__(self, start_hour: int, end_hour: int, display_name: str, emoji: str, activity_rate: float):
        self.start_hour = start_hour
        self.end_hour = end_hour
        self.display_name = display_name
        self.emoji = emoji
        self.activity_rate = activity_rate

    @classmethod
    def get_current_period(cls, hour: int) -> 'TimeOfDay':
        """Get the time period for a given hour"""
        for period in cls:
            if period.start_hour <= hour <= period.end_hour:
                return period
        return cls.NIGHT


@dataclass(frozen=True)
class Position:
    """2D position with utility methods"""
    x: int
    y: int

    def get_neighbors(self, grid_size: int) -> List['Position']:
        """Get all valid neighboring positions (8-directional movement)"""
        neighbors = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:  # Skip current position
                    continue
                new_x, new_y = self.x + dx, self.y + dy
                if 0 <= new_x < grid_size and 0 <= new_y < grid_size:
                    neighbors.append(Position(new_x, new_y))
        return neighbors

    def distance_to(self, other: 'Position') -> float:
        """Calculate Euclidean distance to another position"""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5


@dataclass
class SimulationMetrics:
    """Comprehensive simulation statistics"""
    total_agents: int = 0
    agents_at_home: int = 0
    agents_outside: int = 0
    current_hour: int = 0
    current_day: int = 0
    activity_percentage: float = 0.0
    peak_activity: float = 0.0
    total_trips: int = 0
    total_interactions: int = 0  # 新增：總互動次數
    interaction_history: List['Interaction'] = None  # 新增：互動歷史

    def __post_init__(self):
        if self.interaction_history is None:
            self.interaction_history = []

    @property
    def time_display(self) -> str:
        """Format time for display"""
        return f"Day {self.current_day}, {self.current_hour:02d}:00"

    def update(self, agents: List['Agent'], hour: int, day: int) -> None:
        """Update metrics from current agent states"""
        self.total_agents = len(agents)
        self.agents_at_home = sum(1 for agent in agents if agent.state == AgentState.AT_HOME)
        self.agents_outside = self.total_agents - self.agents_at_home
        self.current_hour = hour
        self.current_day = day
        self.activity_percentage = (self.agents_outside / self.total_agents * 100) if self.total_agents > 0 else 0
        self.peak_activity = max(self.peak_activity, self.activity_percentage)
        self.total_trips = sum(agent.trip_count for agent in agents)


@dataclass
class Interaction:
    """Record of agent interactions"""
    timestamp: str
    hour: int
    day: int
    position: Position
    agent_ids: List[int]
    interaction_type: str  # "home_gathering", "outside_meeting"


class Agent:
    """Individual agent with realistic behavior patterns"""
    
    def __init__(self, agent_id: int, home_position: Position, personality: Optional[Dict] = None):
        self.agent_id = agent_id
        self.home_position = home_position
        self.current_position = home_position
        self.state = AgentState.AT_HOME
        
        # Behavioral parameters
        self.personality = personality or self._generate_personality()
        
        # Activity tracking
        self.hours_at_home = 0
        self.hours_outside = 0
        self.trip_count = 0
        self.last_home_day = 0  # 新增：記錄最後回家的日子
        
    def _generate_personality(self) -> Dict[str, float]:
        """Generate realistic personality traits"""
        return {
            'sociability': random.uniform(0.1, 1.0),          # How social the agent is
            'routine_strength': random.uniform(0.3, 1.0),     # How much they stick to routines
            'exploration_tendency': random.uniform(0.1, 0.8), # How much they explore
            'home_preference': random.uniform(0.2, 0.9),      # How much they prefer staying home
            'energy_level': random.uniform(0.5, 1.0)          # Overall activity level
        }
    
    def should_leave_home(self, time_period: TimeOfDay) -> bool:
        """Determine if agent should leave home based on time and personality"""
        if self.hours_at_home < 2:  # 減少最少休息時間 (從4小時改為2小時)
            return False
            
        # 增加基礎出門機率
        base_probability = time_period.activity_rate * 1.5  # 提高 50% 基礎活動率
        
        # 調整個性權重，讓更容易出門
        personality_modifier = (
            self.personality['sociability'] * 0.4 +        # 增加社交影響力
            self.personality['exploration_tendency'] * 0.4 + # 增加探索影響力
            self.personality['energy_level'] * 0.3 +        # 增加活力影響力
            (1 - self.personality['home_preference']) * 0.3  # 增加反居家偏好影響力
        )
        
        # 確保最低出門機率
        final_probability = max(0.2, base_probability * personality_modifier)  # 至少20%機率
        return random.random() < final_probability
    
    def should_return_home(self, time_period: TimeOfDay, current_hour: int, current_day: int) -> bool:
        """Determine if agent should return home"""
        # Mandatory return conditions
        
        # -1. Must stay outside for at least 2 hours after leaving (防止剛出門就回家)
        if self.hours_outside < 2:
            return False
        
        # 0. Must return home at least once per day (每天至少回家一次)
        if current_day > self.last_home_day and self.state == AgentState.OUTSIDE:
            # If we haven't been home today, force return after 10pm (延後到22點)
            if current_hour >= 22:
                return True
        
        # 1. Must return during deep night (強制夜晚回家)
        if time_period == TimeOfDay.NIGHT:
            return True
            
        # 2. Must return if been outside too long (超過 20 小時強制回家)
        if self.hours_outside > 20:  # 增加外出時間限制 (從16改為20)
            return True
            
        # 3. Daily mandatory return at late night (每晚 23:00 強制回家)
        if current_hour == 23:
            return True
            
        # 4. Distance-based return (距離太遠要回家)
        distance_to_home = self.current_position.distance_to(self.home_position)
        max_distance = 40  # 增加最大允許距離 (從20改為40)
        if distance_to_home > max_distance:
            return True
            
        # 5. High chance to return during late night
        if time_period == TimeOfDay.LATE_NIGHT:
            return random.random() < 0.9  # 90% 機率回家
            
        # Calculate normal return probability based on personality and tiredness
        return_probability = (
            self.personality['home_preference'] * 0.2 +  # 減少居家偏好影響 (從0.4改為0.2)
            self.personality['routine_strength'] * 0.2 +  # 減少規律性影響 (從0.3改為0.2)
            min(self.hours_outside / 30, 0.2)  # 減少疲勞影響 (從20改為30，從0.3改為0.2)
        )
        
        return random.random() < return_probability
    
    def move_randomly(self, grid_size: int, all_home_positions: List[Position] = None) -> None:
        """Move to a random neighboring position, with bias towards home if too far"""
        if self.state == AgentState.OUTSIDE:
            # Multiple moves per hour to make agents more mobile
            moves_per_hour = random.randint(1, 3)  # 每小時移動 1-3 步
            
            for _ in range(moves_per_hour):
                neighbors = self.current_position.get_neighbors(grid_size)
                if not neighbors:
                    continue
                
                # Filter out neighbors that are other agents' homes
                if all_home_positions:
                    valid_neighbors = [n for n in neighbors if self.can_move_to_position(n, all_home_positions)]
                    if not valid_neighbors:
                        continue  # No valid moves available
                    neighbors = valid_neighbors
                    
                # Check if we're too far from home
                distance_to_home = self.current_position.distance_to(self.home_position)
                
                # If far from home, bias movement towards home
                if distance_to_home > 25:  # 增加距離門檻 (從15改為25)
                    # Find neighbors that are closer to home
                    closer_neighbors = []
                    for neighbor in neighbors:
                        if neighbor.distance_to(self.home_position) < distance_to_home:
                            closer_neighbors.append(neighbor)
                    
                    # 減少回家傾向 (從70%改為40%)
                    if closer_neighbors and random.random() < 0.4:
                        self.current_position = random.choice(closer_neighbors)
                    else:
                        self.current_position = random.choice(neighbors)
                else:
                    # Normal random movement when close to home
                    self.current_position = random.choice(neighbors)
    
    def go_home(self, current_day: int = None) -> None:
        """Return to home position"""
        self.current_position = self.home_position
        self.state = AgentState.AT_HOME
        self.hours_outside = 0
        if current_day is not None:
            self.last_home_day = current_day  # 更新最後回家的日子
    
    def leave_home(self, grid_size: int) -> None:
        """Leave home and move to a nearby position"""
        self.state = AgentState.OUTSIDE
        self.hours_at_home = 0
        self.trip_count += 1
        
        # Move to a random position at least 2-3 steps away from home initially
        # This prevents immediate return to home
        attempts = 0
        max_attempts = 20
        
        while attempts < max_attempts:
            # Try to find a position that's at least 2 steps away
            target_x = self.home_position.x + random.randint(-3, 3)
            target_y = self.home_position.y + random.randint(-3, 3)
            
            # Ensure position is within grid
            target_x = max(0, min(grid_size - 1, target_x))
            target_y = max(0, min(grid_size - 1, target_y))
            
            target_position = Position(target_x, target_y)
            
            # Check if it's at least 2 steps away from home
            if target_position.distance_to(self.home_position) >= 2.0:
                self.current_position = target_position
                return
                
            attempts += 1
        
        # Fallback: if we can't find a good position, just move to a neighbor
        neighbors = self.home_position.get_neighbors(grid_size)
        if neighbors:
            self.current_position = random.choice(neighbors)
        else:
            # If no neighbors, stay at home position initially
            self.current_position = self.home_position
    
    def update_time_tracking(self) -> None:
        """Update time spent in current state"""
        if self.state == AgentState.AT_HOME:
            self.hours_at_home += 1
        else:
            self.hours_outside += 1
    
    def daily_reset(self) -> None:
        """Reset daily statistics (called at midnight)"""
        # Optional: Reset some daily stats but keep cumulative ones
        # For now, we'll just ensure agent is aware of the new day
        pass
    
    def can_move_to_position(self, position: Position, all_home_positions: List[Position]) -> bool:
        """Check if agent can move to a position (not another agent's home)"""
        # Agent can always move to their own home
        if position == self.home_position:
            return True
            
        # Agent cannot move to other agents' homes
        if position in all_home_positions:
            return False
            
        return True


class ColorfulTerminalRenderer:
    """Advanced terminal renderer with color support"""
    
    def __init__(self, grid_size: int):
        self.grid_size = grid_size
        self.display_size = grid_size
        self.colors = {
            'reset': '\033[0m',
            'bold': '\033[1m',
            'dim': '\033[2m',
            'red': '\033[31m',
            'green': '\033[32m',
            'yellow': '\033[33m',
            'blue': '\033[34m',
            'magenta': '\033[35m',
            'cyan': '\033[36m',
            'white': '\033[37m',
            'bright_red': '\033[91m',
            'bright_green': '\033[92m',
            'bright_yellow': '\033[93m',
            'bright_blue': '\033[94m',
            'bright_magenta': '\033[95m',
            'bright_cyan': '\033[96m',
        }
        
    @staticmethod
    def clear_screen() -> None:
        """Clear the terminal screen"""
        os.system('clear' if os.name == 'posix' else 'cls')
    
    def colorize(self, text: str, color: str) -> str:
        """Apply color to text"""
        return f"{self.colors.get(color, '')}{text}{self.colors['reset']}"
    
    def create_progress_bar(self, percentage: float, width: int = 20, color: str = 'green') -> str:
        """Create a colored progress bar"""
        filled = int(percentage / 100 * width)
        empty = width - filled
        
        if percentage < 30:
            bar_color = 'blue'
        elif percentage < 60:
            bar_color = 'yellow'
        else:
            bar_color = 'red'
            
        filled_bar = self.colorize('█' * filled, bar_color)
        empty_bar = self.colorize('░' * empty, 'dim')
        
        return f"[{filled_bar}{empty_bar}] {percentage:.1f}%"
    
    def render_grid(self, agents: List[Agent], use_colors: bool = True) -> List[str]:
        """Render the agent grid with colors"""
        # Initialize grid
        grid = [['.' for _ in range(self.display_size)] for _ in range(self.display_size)]
        
        # Mark home positions first
        homes = {agent.home_position for agent in agents}
        for home in homes:
            if 0 <= home.x < self.display_size and 0 <= home.y < self.display_size:
                grid[home.y][home.x] = 'H'
        
        # Mark agent positions (this will override home markers if agent is home)
        agent_count = {}
        for agent in agents:
            pos = agent.current_position
            if 0 <= pos.x < self.display_size and 0 <= pos.y < self.display_size:
                key = (pos.x, pos.y)
                if key not in agent_count:
                    agent_count[key] = []
                agent_count[key].append(agent)
        
        # Place agents on grid
        for (x, y), agents_at_pos in agent_count.items():
            if len(agents_at_pos) == 1:
                agent = agents_at_pos[0]
                if agent.state == AgentState.AT_HOME:
                    grid[y][x] = '█'  # Single agent at home
                else:
                    grid[y][x] = 'A'  # Single agent outside
            else:
                # Multiple agents at same position
                home_count = sum(1 for a in agents_at_pos if a.state == AgentState.AT_HOME)
                if home_count > 0:
                    # 有人在家：顯示數字，用綠色表示在家聚會
                    grid[y][x] = ('G' + str(min(9, len(agents_at_pos))))  # G + number for home gathering
                else:
                    # 全部都在外面：顯示數字，用黃色表示戶外聚會  
                    grid[y][x] = ('O' + str(min(9, len(agents_at_pos))))  # O + number for outside meeting
        
        # Convert to colored string representation
        lines = ["╔" + "═" * (self.display_size * 2 + 1) + "╗"]
        
        for row in grid:
            line = "║ "
            for cell in row:
                if use_colors:
                    if cell == '█':
                        line += self.colorize(cell, 'bright_green') + " "
                    elif cell == 'A':
                        line += self.colorize(cell, 'bright_yellow') + " "
                    elif cell == 'H':
                        line += self.colorize(cell, 'bright_blue') + " "
                    elif cell.startswith('G'):
                        # G + number = 在家聚會 (綠色)
                        line += self.colorize(cell[1], 'bright_green') + " "
                    elif cell.startswith('O'):
                        # O + number = 戶外聚會 (黃色)
                        line += self.colorize(cell[1], 'bright_yellow') + " "
                    elif cell.isdigit():
                        # 單純數字 (備用，應該不會用到)
                        line += self.colorize(cell, 'bright_magenta') + " "
                    else:
                        line += self.colorize(cell, 'dim') + " "
                else:
                    line += f"{cell} "
            line += "║"
            lines.append(line)
        
        lines.append("╚" + "═" * (self.display_size * 2 + 1) + "╝")
        return lines
    
    def render_statistics(self, metrics: SimulationMetrics, use_colors: bool = True) -> List[str]:
        """Render comprehensive statistics"""
        time_period = TimeOfDay.get_current_period(metrics.current_hour)
        
        lines = [""]
        
        # Legend
        if use_colors:
            legend = (f"Legend: {self.colorize('.', 'dim')} = Empty  "
                     f"{self.colorize('H', 'bright_blue')} = Home (empty)  "
                     f"{self.colorize('█', 'bright_green')} = At home  "
                     f"{self.colorize('A', 'bright_yellow')} = Outside  "
                     f"{self.colorize('3', 'bright_green')} = Home gathering  "
                     f"{self.colorize('3', 'bright_yellow')} = Outside meeting")
        else:
            legend = "Legend: . = Empty  H = Home (empty)  █ = At home  A = Outside  Number = Multiple agents"
        
        lines.extend([legend, ""])
        
        # Time and basic stats
        if use_colors:
            lines.append(f"📅 {self.colorize(metrics.time_display, 'cyan')}")
            lines.append(f"👥 Total Agents: {self.colorize(str(metrics.total_agents), 'bold')}")
        else:
            lines.append(f"📅 {metrics.time_display}")
            lines.append(f"👥 Total Agents: {metrics.total_agents}")
        
        # Agent distribution
        if metrics.total_agents > 0:
            home_pct = metrics.agents_at_home / metrics.total_agents * 100
            outside_pct = metrics.agents_outside / metrics.total_agents * 100
            
            if use_colors:
                lines.append(f"🏠 At Home: {self.colorize(str(metrics.agents_at_home), 'green')} ({home_pct:.1f}%)")
                lines.append(f"🚶 Outside: {self.colorize(str(metrics.agents_outside), 'yellow')} ({outside_pct:.1f}%)")
            else:
                lines.append(f"🏠 At Home: {metrics.agents_at_home} ({home_pct:.1f}%)")
                lines.append(f"🚶 Outside: {metrics.agents_outside} ({outside_pct:.1f}%)")
        else:
            lines.extend(["🏠 At Home: 0 (0.0%)", "🚶 Outside: 0 (0.0%)"])
        
        # Time period and activity
        if use_colors:
            lines.append(f"⏰ Period: {self.colorize(time_period.display_name, 'cyan')} {time_period.emoji}")
            lines.append(f"📊 Activity Level: {self.create_progress_bar(metrics.activity_percentage)}")
        else:
            lines.append(f"⏰ Period: {time_period.display_name} {time_period.emoji}")
            lines.append(f"📊 Activity Level: [{'█' * int(metrics.activity_percentage / 5)}{'░' * (20 - int(metrics.activity_percentage / 5))}] {metrics.activity_percentage:.1f}%")
        
        # Additional metrics
        if metrics.peak_activity > 0:
            if use_colors:
                lines.append(f"🔥 Peak Activity: {self.colorize(f'{metrics.peak_activity:.1f}%', 'red')}")
            else:
                lines.append(f"🔥 Peak Activity: {metrics.peak_activity:.1f}%")
        
        if metrics.total_trips > 0:
            if use_colors:
                lines.append(f"🎯 Total Trips: {self.colorize(str(metrics.total_trips), 'magenta')}")
            else:
                lines.append(f"🎯 Total Trips: {metrics.total_trips}")
        
        # 新增：顯示互動統計
        if metrics.total_interactions > 0:
            if use_colors:
                lines.append(f"🤝 Total Interactions: {self.colorize(str(metrics.total_interactions), 'bright_cyan')}")
            else:
                lines.append(f"🤝 Total Interactions: {metrics.total_interactions}")
            
            # 顯示最近的互動
            if len(metrics.interaction_history) > 0:
                recent_interactions = metrics.interaction_history[-3:]  # 最近3次互動
                if use_colors:
                    lines.append(f"📋 Recent Interactions:")
                    for interaction in recent_interactions:
                        agent_count = len(interaction.agent_ids)
                        type_emoji = "🏠" if interaction.interaction_type == "home_gathering" else "🌍"
                        lines.append(f"   {type_emoji} {interaction.timestamp}: {agent_count} agents at ({interaction.position.x},{interaction.position.y})")
                else:
                    lines.append(f"📋 Recent Interactions:")
                    for interaction in recent_interactions:
                        agent_count = len(interaction.agent_ids)
                        type_desc = "Home" if interaction.interaction_type == "home_gathering" else "Outside"
                        lines.append(f"   {interaction.timestamp}: {agent_count} agents ({type_desc}) at ({interaction.position.x},{interaction.position.y})")
        
        return lines
    
    def display_simulation(self, agents: List[Agent], metrics: SimulationMetrics, use_colors: bool = True) -> None:
        """Display the complete simulation state"""
        self.clear_screen()
        
        # Display title
        if use_colors:
            title = self.colorize("🏠 Agent-Based Model Terminal Simulation", 'bright_cyan')
            separator = self.colorize("=" * 60, 'dim')
        else:
            title = "🏠 Agent-Based Model Terminal Simulation"
            separator = "=" * 60
        
        print(title)
        print(separator)
        
        # Display grid
        grid_lines = self.render_grid(agents, use_colors)
        for line in grid_lines:
            print(line)
        
        # Display statistics
        stats_lines = self.render_statistics(metrics, use_colors)
        for line in stats_lines:
            print(line)
        
        # Control hint
        if use_colors:
            print(f"\n⌨️  {self.colorize('Press Ctrl+C to stop simulation', 'dim')}")
        else:
            print("\n⌨️  Press Ctrl+C to stop simulation")


class ABMSimulation:
    """Main simulation controller with enhanced features"""
    
    def __init__(self, grid_size: int = 50, num_agents: int = 50, num_homes: int = 20):
        self.grid_size = grid_size
        self.num_agents = num_agents
        self.num_homes = num_homes  # 新增：設定家的數量
        self.agents: List[Agent] = []
        self.home_positions: List[Position] = []  # 新增：儲存所有家的位置
        self.metrics = SimulationMetrics()
        self.renderer = ColorfulTerminalRenderer(grid_size)
        
        self.current_hour = 0
        self.current_day = 0
        
        self._initialize_homes()  # 先創建家
        self._initialize_agents()  # 再分配 agents
    
    def _initialize_homes(self) -> None:
        """Create fixed number of home positions"""
        used_positions = set()
        
        for _ in range(self.num_homes):
            while True:
                x = random.randint(0, self.grid_size - 1)
                y = random.randint(0, self.grid_size - 1)
                pos_tuple = (x, y)
                
                if pos_tuple not in used_positions:
                    used_positions.add(pos_tuple)
                    self.home_positions.append(Position(x, y))
                    break
    
    def _initialize_agents(self) -> None:
        """Create agents and assign them to homes, ensuring each home has at least one agent"""
        # First, assign one agent to each home
        for i in range(min(self.num_homes, self.num_agents)):
            home_position = self.home_positions[i]
            agent = Agent(i, home_position)
            self.agents.append(agent)
        
        # Then, randomly assign remaining agents to any home
        for i in range(self.num_homes, self.num_agents):
            home_position = random.choice(self.home_positions)
            agent = Agent(i, home_position)
            self.agents.append(agent)
    
    def simulate_hour(self) -> None:
        """Simulate one hour of agent behavior"""
        current_period = TimeOfDay.get_current_period(self.current_hour % 24)
        
        for agent in self.agents:
            # Update time tracking
            agent.update_time_tracking()
            
            # Make behavioral decisions
            if agent.state == AgentState.AT_HOME:
                if agent.should_leave_home(current_period):
                    agent.leave_home(self.grid_size)
            else:
                # Move randomly
                agent.move_randomly(self.grid_size, self.home_positions)
                
                # Consider returning home
                if agent.should_return_home(current_period, self.current_hour % 24, self.current_day):
                    agent.go_home(self.current_day)
        
        # 檢測互動 (同一位置的多個 agents)
        self._detect_interactions()
        
        # Advance time
        self.current_hour += 1
        if self.current_hour >= 24:
            self.current_hour = 0
            self.current_day += 1
            
            # Daily reset for all agents
            for agent in self.agents:
                agent.daily_reset()
        
        # Update metrics
        self.metrics.update(self.agents, self.current_hour, self.current_day)
    
    def run_simulation(self, max_hours: int = 72, delay: float = 0.5, use_colors: bool = True) -> None:
        """Run the simulation with real-time visualization"""
        print(f"🏠 Starting ABM Simulation")
        print(f"Grid: {self.grid_size}x{self.grid_size}, Agents: {self.num_agents}, Homes: {self.num_homes}, Hours: {max_hours}")
        print("=" * 60)
        
        try:
            for step in range(max_hours):
                self.simulate_hour()
                self.renderer.display_simulation(self.agents, self.metrics, use_colors)
                
                # Show progress
                progress = (step + 1) / max_hours * 100
                print(f"Progress: {step + 1}/{max_hours} ({progress:.1f}%)")
                
                time.sleep(delay)
                
        except KeyboardInterrupt:
            print("\n\n✋ Simulation stopped by user!")
            self._display_final_summary(use_colors)
    
    def generate_report(self, hours: int = 24) -> None:
        """Generate a comprehensive activity report"""
        print("📊 Generating Daily Activity Report...")
        print("=" * 60)
        
        hourly_data = []
        
        for _ in range(hours):
            self.simulate_hour()
            hourly_data.append({
                'hour': self.current_hour,
                'at_home': self.metrics.agents_at_home,
                'outside': self.metrics.agents_outside,
                'activity': self.metrics.activity_percentage
            })
        
        # Display report
        print("\nHour  | Home | Out | Activity Level")
        print("------|------|-----|" + "-" * 20)
        
        for data in hourly_data:
            activity_bar = "█" * int(data['activity'] / 5) + "░" * (20 - int(data['activity'] / 5))
            print(f"{data['hour']:02d}:00 | {data['at_home']:4d} | {data['outside']:3d} | [{activity_bar}]")
        
        # Summary
        avg_activity = sum(d['activity'] for d in hourly_data) / len(hourly_data)
        peak_hour = max(hourly_data, key=lambda x: x['activity'])
        quiet_hour = min(hourly_data, key=lambda x: x['activity'])
        
        print(f"\n📈 Summary:")
        print(f"Average Activity: {avg_activity:.1f}%")
        print(f"Peak Activity: {peak_hour['activity']:.1f}% at {peak_hour['hour']:02d}:00")
        print(f"Quiet Period: {quiet_hour['activity']:.1f}% at {quiet_hour['hour']:02d}:00")
    
    def _display_final_summary(self, use_colors: bool = True) -> None:
        """Display final simulation summary"""
        if use_colors:
            print(f"\n📊 {self.renderer.colorize('Final Summary:', 'bright_cyan')}")
        else:
            print(f"\n📊 Final Summary:")
            
        print(f"   Simulated Time: {self.current_day} days, {self.current_hour} hours")
        print(f"   Peak Activity: {self.metrics.peak_activity:.1f}%")
        print(f"   Total Trips: {self.metrics.total_trips}")
        print(f"   Final Activity: {self.metrics.activity_percentage:.1f}%")
    
    def generate_interaction_report(self) -> None:
        """Generate a detailed interaction report"""
        print("🤝 Interaction Analysis Report")
        print("=" * 60)
        
        if not self.metrics.interaction_history:
            print("No interactions recorded.")
            return
        
        # Basic stats
        total_interactions = len(self.metrics.interaction_history)
        home_interactions = sum(1 for i in self.metrics.interaction_history if i.interaction_type == "home_gathering")
        outside_interactions = total_interactions - home_interactions
        
        print(f"Total Interactions: {total_interactions}")
        print(f"Home Gatherings: {home_interactions} ({home_interactions/total_interactions*100:.1f}%)")
        print(f"Outside Meetings: {outside_interactions} ({outside_interactions/total_interactions*100:.1f}%)")
        
        # Most active positions
        position_counts = {}
        for interaction in self.metrics.interaction_history:
            pos_key = (interaction.position.x, interaction.position.y)
            position_counts[pos_key] = position_counts.get(pos_key, 0) + 1
        
        if position_counts:
            print(f"\n📍 Most Active Locations:")
            sorted_positions = sorted(position_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            for (x, y), count in sorted_positions:
                print(f"   ({x},{y}): {count} interactions")
        
        # Largest gatherings
        largest_interactions = sorted(self.metrics.interaction_history, 
                                    key=lambda x: len(x.agent_ids), reverse=True)[:5]
        if largest_interactions:
            print(f"\n👥 Largest Gatherings:")
            for interaction in largest_interactions:
                agent_count = len(interaction.agent_ids)
                type_desc = "🏠 Home" if interaction.interaction_type == "home_gathering" else "🌍 Outside"
                print(f"   {interaction.timestamp}: {agent_count} agents {type_desc} at ({interaction.position.x},{interaction.position.y})")
    
    def _detect_interactions(self) -> None:
        """Detect and record agent interactions (multiple agents at same position)"""
        position_agents = {}
        
        # Group agents by position
        for agent in self.agents:
            pos_key = (agent.current_position.x, agent.current_position.y)
            if pos_key not in position_agents:
                position_agents[pos_key] = []
            position_agents[pos_key].append(agent)
        
        # Record interactions where 2+ agents are at same position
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


def main():
    """Main application entry point with argument parsing"""
    parser = argparse.ArgumentParser(
        description='Agent-Based Model Terminal Simulation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python abm_simulation.py                    # Default simulation
  python abm_simulation.py --grid 40 --agents 30 --homes 10 --hours 48
  python abm_simulation.py --no-colors --delay 1.0
  python abm_simulation.py --report           # Generate report only
        """
    )
    
    parser.add_argument('--grid', type=int, default=50, 
                       help='Grid size (default: 50)')
    parser.add_argument('--agents', type=int, default=100, 
                       help='Number of agents (default: 100)')
    parser.add_argument('--homes', type=int, default=20, 
                       help='Number of homes (default: 20)')
    parser.add_argument('--hours', type=int, default=72, 
                       help='Simulation duration in hours (default: 72)')
    parser.add_argument('--delay', type=float, default=0.5, 
                       help='Delay between steps in seconds (default: 0.5)')
    parser.add_argument('--no-colors', action='store_true', 
                       help='Disable color output')
    parser.add_argument('--report', action='store_true', 
                       help='Generate report instead of real-time simulation')
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.grid < 10:
        print("❌ Error: Grid size must be at least 10")
        return
    
    if args.agents > args.grid * args.grid:
        print("❌ Error: Too many agents for grid size")
        return
        
    if args.homes > args.grid * args.grid:
        print("❌ Error: Too many homes for grid size")
        return
        
    if args.agents < args.homes:
        print("❌ Error: Number of agents must be at least equal to number of homes")
        print(f"   You have {args.agents} agents but {args.homes} homes")
        print(f"   Each home needs at least one agent")
        return
    
    # Create simulation
    simulation = ABMSimulation(
        grid_size=args.grid,
        num_agents=args.agents,
        num_homes=args.homes
    )
    
    # Run simulation or generate report
    if args.report:
        simulation.generate_report(hours=24)
    else:
        simulation.run_simulation(
            max_hours=args.hours,
            delay=args.delay,
            use_colors=not args.no_colors
        )


if __name__ == "__main__":
    main()