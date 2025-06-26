"""
Enhanced terminal renderer with modular design and improved visualization.
"""

import os
from typing import List, Dict, TYPE_CHECKING

from models.enums import AgentState, HealthState, MaskBehavior
from visualization.display import LegendManager, StatusPanel

if TYPE_CHECKING:
    from models.agent import Agent
    from models.metrics import SimulationMetrics


class ColorfulTerminalRenderer:
    """Advanced terminal renderer with color support and modular design"""
    
    def __init__(self, grid_size: int):
        self.grid_size = grid_size
        self.display_size = min(grid_size, 50)  # Limit display size for readability
        
        # Color definitions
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
        
        # Initialize display components
        self.legend_manager = LegendManager(self.colorize)
        self.status_panel = StatusPanel(self.colorize)
        
    @staticmethod
    def clear_screen() -> None:
        """Clear the terminal screen using multiple methods for compatibility"""
        # Try ANSI escape codes first (works in most modern terminals)
        print('\033[2J\033[H', end='')
        
        # Fallback to system command
        try:
            os.system('clear' if os.name == 'posix' else 'cls')
        except:
            # Final fallback - print newlines to push content up
            print('\n' * 50)
    
    def colorize(self, text: str, color: str) -> str:
        """Apply color to text"""
        return f"{self.colors.get(color, '')}{text}{self.colors['reset']}"
    
    def create_progress_bar(self, percentage: float, width: int = 20) -> str:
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
    
    def _get_agent_symbol(self, agent: 'Agent') -> str:
        """Get display symbol for a single agent - use single characters with color to show state"""
        # Use consistent symbols with color differentiation
        if agent.health_state == HealthState.DEAD:
            return '✗'
        elif agent.health_state == HealthState.INFECTED:
            return 'I'
        elif agent.health_state == HealthState.EXPOSED:
            return 'E'
        elif agent.health_state == HealthState.RECOVERED:
            return 'R'
        else:  # Susceptible (Healthy)
            return 'S'

    def _get_group_symbol(self, agents_at_pos: List['Agent']) -> str:
        """Get display symbol for multiple agents - show count with most critical health state color"""
        count = min(9, len(agents_at_pos))
        
        # Find the most critical health state in the group
        has_dead = any(a.health_state == HealthState.DEAD for a in agents_at_pos)
        has_infected = any(a.health_state == HealthState.INFECTED for a in agents_at_pos)
        has_exposed = any(a.health_state == HealthState.EXPOSED for a in agents_at_pos)
        has_recovered = any(a.health_state == HealthState.RECOVERED for a in agents_at_pos)
        
        # Return count with the most critical state type
        if has_dead:
            return str(count)  # Will be colored white (dead)
        elif has_infected:
            return str(count)  # Will be colored red (infected)
        elif has_exposed:
            return str(count)  # Will be colored yellow (exposed)
        elif has_recovered:
            return str(count)  # Will be colored magenta (recovered)
        else:
            return str(count)  # Will be colored green (all susceptible)
    
    def _colorize_cell(self, cell: str, x: int = None, y: int = None) -> str:
        """Apply appropriate colors to grid cells based on health states"""
        # Basic single characters
        color_map = {
            '.': 'dim',        # Empty space
            'H': 'blue',       # Empty home
            'S': 'green',      # Susceptible (healthy)
            'E': 'yellow',     # Exposed (incubating)
            'I': 'bright_red', # Infected (contagious)  
            'R': 'bright_magenta', # Recovered (immune)
            '✗': 'white'       # Dead
        }
        
        # Handle basic single characters
        if cell in color_map:
            return self.colorize(cell, color_map[cell])
        
        # Handle numbers (group counts) - color based on most critical health state
        if cell.isdigit() and x is not None and y is not None:
            # Check if we have health state info for this group
            if hasattr(self, 'group_health_states') and (x, y) in self.group_health_states:
                health_state = self.group_health_states[(x, y)]
                if health_state == 'dead':
                    return self.colorize(cell, 'white')
                elif health_state == 'infected':
                    return self.colorize(cell, 'bright_red')
                elif health_state == 'exposed':
                    return self.colorize(cell, 'yellow')
                elif health_state == 'recovered':
                    return self.colorize(cell, 'bright_magenta')
                else:  # susceptible
                    return self.colorize(cell, 'green')
            else:
                # Default to green for groups
                return self.colorize(cell, 'green')
        
        return self.colorize(cell, 'dim')
    
    def render_grid(self, agents: List['Agent'], use_colors: bool = True) -> List[str]:
        """Render the agent grid with enhanced visualization"""
        # Initialize grid
        grid = [['.' for _ in range(self.display_size)] for _ in range(self.display_size)]
        
        # Track group health states for coloring
        self.group_health_states = {}
        
        # Mark home positions first
        homes = {agent.home_position for agent in agents}
        for home in homes:
            if 0 <= home.x < self.display_size and 0 <= home.y < self.display_size:
                grid[home.y][home.x] = 'H'
        
        # Group agents by position
        agent_count = {}
        for agent in agents:
            pos = agent.current_position
            if 0 <= pos.x < self.display_size and 0 <= pos.y < self.display_size:
                key = (pos.x, pos.y)
                if key not in agent_count:
                    agent_count[key] = []
                agent_count[key].append(agent)
        
        # Place agents on grid with health state visualization
        for (x, y), agents_at_pos in agent_count.items():
            if len(agents_at_pos) == 1:
                agent = agents_at_pos[0]
                symbol = self._get_agent_symbol(agent)
                grid[y][x] = symbol
            else:
                # Multiple agents - use numbers with color based on most critical health state
                count = min(9, len(agents_at_pos))  # Cap at 9 for single digit
                
                # Find the most critical health state to determine color
                has_dead = any(a.health_state == HealthState.DEAD for a in agents_at_pos)
                has_infected = any(a.health_state == HealthState.INFECTED for a in agents_at_pos)
                has_exposed = any(a.health_state == HealthState.EXPOSED for a in agents_at_pos)
                has_recovered = any(a.health_state == HealthState.RECOVERED for a in agents_at_pos)
                
                # Store the number and health state for coloring
                grid[y][x] = str(count)
                
                # Store health state for coloring
                if has_dead:
                    self.group_health_states[(x, y)] = 'dead'
                elif has_infected:
                    self.group_health_states[(x, y)] = 'infected'
                elif has_exposed:
                    self.group_health_states[(x, y)] = 'exposed'
                elif has_recovered:
                    self.group_health_states[(x, y)] = 'recovered'
                else:
                    self.group_health_states[(x, y)] = 'susceptible'
        
        # Convert to colored string representation
        lines = ["╔" + "═" * (self.display_size * 2 + 1) + "╗"]
        
        for y, row in enumerate(grid):
            line = "║ "
            for x, cell in enumerate(row):
                if use_colors:
                    colored_cell = self._colorize_cell(cell, x, y)
                    line += colored_cell + " "
                else:
                    line += f"{cell} "
            line += "║"
            lines.append(line)
        
        lines.append("╚" + "═" * (self.display_size * 2 + 1) + "╝")
        return lines
    
    def render_statistics(self, metrics: 'SimulationMetrics', use_colors: bool = True, 
                         legend_style: str = "detailed", show_home_interactions: bool = False) -> List[str]:
        """Render comprehensive statistics with improved layout"""
        from models.enums import TimeOfDay  # Avoid circular import
        
        time_period = TimeOfDay.get_current_period(metrics.current_hour)
        lines = []
        
        # For minimal style, show almost nothing
        if legend_style == "minimal":
            # Only show time and epidemic status
            if use_colors:
                time_line = f"📅 {self.colorize(metrics.time_display, 'cyan')} | ⏰ {time_period.emoji}"
            else:
                time_line = f"📅 {metrics.time_display} | ⏰ {time_period.emoji}"
            lines.append(time_line)
            
            # Epidemic status only
            if hasattr(metrics, 'epidemic_metrics') and metrics.epidemic_metrics:
                epidemic = metrics.epidemic_metrics
                if use_colors:
                    epidemic_line = (f"🦠 S:{self.colorize(str(epidemic.susceptible), 'green')} "
                                   f"E:{self.colorize(str(epidemic.exposed), 'yellow')} "
                                   f"I:{self.colorize(str(epidemic.infected), 'red')} "
                                   f"R:{self.colorize(str(epidemic.recovered), 'magenta')} "
                                   f"D:{self.colorize(str(epidemic.dead), 'white')}")
                else:
                    epidemic_line = f"🦠 S:{epidemic.susceptible} E:{epidemic.exposed} I:{epidemic.infected} R:{epidemic.recovered} D:{epidemic.dead}"
                lines.append(epidemic_line)
            
            return lines
        
        time_period = TimeOfDay.get_current_period(metrics.current_hour)
        lines = []
        
        # Compact legend - always show regardless of style
        legend_lines = self.legend_manager.get_legend("simple", use_colors)
        lines.extend(legend_lines)
        lines.append("")  # Single separator
        
        # Single line with time and basic stats
        if use_colors:
            info_line = (f"📅 {self.colorize(metrics.time_display, 'cyan')} | "
                        f"� {metrics.total_agents} agents | "
                        f"🏠 {self.colorize(str(metrics.agents_at_home), 'green')}({metrics.agents_at_home/metrics.total_agents*100:.0f}%) | "
                        f"🚶 {self.colorize(str(metrics.agents_outside), 'yellow')}({metrics.agents_outside/metrics.total_agents*100:.0f}%) | "
                        f"⏰ {time_period.display_name} {time_period.emoji}")
        else:
            info_line = (f"� {metrics.time_display} | "
                        f"👥 {metrics.total_agents} agents | "
                        f"🏠 {metrics.agents_at_home}({metrics.agents_at_home/metrics.total_agents*100:.0f}%) | "
                        f"🚶 {metrics.agents_outside}({metrics.agents_outside/metrics.total_agents*100:.0f}%) | "
                        f"⏰ {time_period.display_name} {time_period.emoji}")
        
        lines.append(info_line)
        
        # Activity bar
        if use_colors:
            activity_line = f"📊 Activity: {self.create_progress_bar(metrics.activity_percentage)}"
        else:
            activity_line = f"📊 Activity: [{'█' * int(metrics.activity_percentage / 5)}{'░' * (20 - int(metrics.activity_percentage / 5))}] {metrics.activity_percentage:.1f}%"
        lines.append(activity_line)
        
        # Interaction statistics (always show)
        if use_colors:
            lines.append(f"🤝 Total Interactions: {self.colorize(str(metrics.total_interactions), 'bright_cyan')}")
        else:
            lines.append(f"🤝 Total Interactions: {metrics.total_interactions}")
        
        # Calculate and show outside interactions
        outside_interactions = sum(1 for interaction in metrics.interaction_history 
                                 if interaction.interaction_type != "home_gathering")
        
        if use_colors:
            lines.append(f"🌍 Outside Interactions: {self.colorize(str(outside_interactions), 'bright_yellow')}")
        else:
            lines.append(f"🌍 Outside Interactions: {outside_interactions}")
        
        # Show recent interactions (always show 3 lines to prevent layout shift)
        lines.append(f"📋 Recent {'Interactions' if show_home_interactions else 'Outside Interactions'}:")
        
        # Fixed number of interaction lines (always 3 to prevent layout shift)
        interaction_lines = []
        
        if show_home_interactions:
            # Show all interactions (both home and outside)
            recent_interactions = metrics.interaction_history[-3:] if len(metrics.interaction_history) > 0 else []
        else:
            # Filter to only show outside interactions (default behavior)
            outside_recent = [interaction for interaction in metrics.interaction_history[-10:] 
                            if interaction.interaction_type != "home_gathering"][-3:] if len(metrics.interaction_history) > 0 else []
            recent_interactions = outside_recent
        
        # Format interaction lines
        for interaction in recent_interactions:
            agent_count = len(interaction.agent_ids)
            if show_home_interactions:
                type_emoji = "🏠" if interaction.interaction_type == "home_gathering" else "🌍"
                if use_colors:
                    interaction_lines.append(f"   {type_emoji} {interaction.timestamp}: {agent_count} agents at ({interaction.position.x},{interaction.position.y})")
                else:
                    type_desc = "Home" if interaction.interaction_type == "home_gathering" else "Outside"
                    interaction_lines.append(f"   {interaction.timestamp}: {agent_count} agents ({type_desc}) at ({interaction.position.x},{interaction.position.y})")
            else:
                if use_colors:
                    interaction_lines.append(f"   🌍 {interaction.timestamp}: {agent_count} agents at ({interaction.position.x},{interaction.position.y})")
                else:
                    interaction_lines.append(f"   {interaction.timestamp}: {agent_count} agents (Outside) at ({interaction.position.x},{interaction.position.y})")
        
        # Pad with empty lines to always show exactly 3 lines
        while len(interaction_lines) < 3:
            if use_colors:
                interaction_lines.append(f"   {self.colorize('(none)', 'dim')}")
            else:
                interaction_lines.append(f"   (none)")
        
        # Add all interaction lines
        lines.extend(interaction_lines)
        
        # Epidemic status (if available) - compact format
        if hasattr(metrics, 'epidemic_metrics') and metrics.epidemic_metrics:
            epidemic_lines = self.status_panel.format_epidemic_status(metrics.epidemic_metrics, use_colors)
            lines.extend(epidemic_lines)
        
        return lines
    
    def display_simulation(self, agents: List['Agent'], metrics: 'SimulationMetrics', 
                          use_colors: bool = True, legend_style: str = "detailed", 
                          show_home_interactions: bool = False, clear_screen: bool = True) -> None:
        """Display the complete simulation state with enhanced layout"""
        if clear_screen:
            self.clear_screen()
        
        # Compact title
        if use_colors:
            title = self.colorize("🏠 ABM Epidemic Simulation", 'bright_cyan')
            separator = self.colorize("=" * 50, 'dim')
        else:
            title = "🏠 ABM Epidemic Simulation"
            separator = "=" * 50
        
        print(title)
        print(separator)
        
        # Display grid
        grid_lines = self.render_grid(agents, use_colors)
        for line in grid_lines:
            print(line)
        
        # Display compact statistics
        stats_lines = self.render_statistics(metrics, use_colors, legend_style, show_home_interactions)
        for line in stats_lines:
            print(line)
        
        # Control hint
        if use_colors:
            print(f"\n⌨️  {self.colorize('Press Ctrl+C to stop', 'dim')}")
        else:
            print("\n⌨️  Press Ctrl+C to stop")
