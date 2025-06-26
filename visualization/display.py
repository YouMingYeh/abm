"""
Display utilities and legend management for the ABM visualization.
"""

from typing import List, Dict
from models.enums import HealthState, AgentState, MaskBehavior


class LegendManager:
    """Manages different legend styles and formats"""
    
    def __init__(self, colorizer_func=None):
        self.colorize = colorizer_func or (lambda text, color: text)
    
    def get_legend(self, style: str = "detailed", use_colors: bool = True) -> List[str]:
        """Get legend lines based on style"""
        if style == "detailed":
            return self._get_detailed_legend(use_colors)
        else:
            return self._get_simple_legend(use_colors)
    
    def _get_detailed_legend(self, use_colors: bool) -> List[str]:
        """Get a comprehensive, categorized legend"""
        lines = []
        
        # Single compact line with key symbols only
        if use_colors:
            legend = (f"Key: {self.colorize('S', 'green')}=Susceptible "
                     f"{self.colorize('E', 'yellow')}=Exposed "
                     f"{self.colorize('I', 'bright_red')}=Infected "
                     f"{self.colorize('R', 'bright_magenta')}=Recovered "
                     f"{self.colorize('✗', 'white')}=Dead "
                     f"{self.colorize('H', 'blue')}=Home "
                     f"{self.colorize('.', 'dim')}=Empty "
                     f"| Numbers show group size, colored by health state")
        else:
            legend = "Key: S=Susceptible E=Exposed I=Infected R=Recovered ✗=Dead H=Home .=Empty | Numbers=Groups"
        
        lines.append(legend)
        return lines
    
    def _get_simple_legend(self, use_colors: bool) -> List[str]:
        """Get a compact, single-line legend"""
        if use_colors:
            legend = (f"Legend: {self.colorize('.', 'dim')}=Empty "
                     f"{self.colorize('H', 'blue')}=Home "
                     f"{self.colorize('S', 'green')}=Susceptible "
                     f"{self.colorize('E', 'yellow')}=Exposed "
                     f"{self.colorize('I', 'bright_red')}=Infected "
                     f"{self.colorize('R', 'bright_magenta')}=Recovered "
                     f"{self.colorize('✗', 'white')}=Dead "
                     f"{self.colorize('2-9', 'green')}=Groups")
        else:
            legend = "Legend: .=Empty H=Home S=Susceptible E=Exposed I=Infected R=Recovered ✗=Dead 2-9=Groups"
        
        return [legend]


class StatusPanel:
    """Manages the status panel display"""
    
    def __init__(self, colorizer_func=None):
        self.colorize = colorizer_func or (lambda text, color: text)
    
    def format_epidemic_status(self, epidemic_metrics, use_colors: bool = True) -> List[str]:
        """Format epidemic status with better readability"""
        lines = []
        
        # Single compact line with SEIRD and key metrics
        if use_colors:
            status_line = (f"🦠 S:{self.colorize(str(epidemic_metrics.susceptible), 'green')} "
                          f"E:{self.colorize(str(epidemic_metrics.exposed), 'yellow')} "
                          f"I:{self.colorize(str(epidemic_metrics.infected), 'red')} "
                          f"R:{self.colorize(str(epidemic_metrics.recovered), 'magenta')} "
                          f"D:{self.colorize(str(epidemic_metrics.dead), 'white')} | "
                          f"😷{epidemic_metrics.mask_wearing_rate:.0f}% | "
                          f"📈{epidemic_metrics.infection_rate:.1f}%")
        else:
            status_line = (f"🦠 S:{epidemic_metrics.susceptible} "
                          f"E:{epidemic_metrics.exposed} "
                          f"I:{epidemic_metrics.infected} "
                          f"R:{epidemic_metrics.recovered} "
                          f"D:{epidemic_metrics.dead} | "
                          f"😷{epidemic_metrics.mask_wearing_rate:.0f}% | "
                          f"📈{epidemic_metrics.infection_rate:.1f}%")
        
        lines.append(status_line)
        
        # Always show recent transmissions count, even if 0
        recent_transmissions = [e for e in epidemic_metrics.transmission_events[-5:] if e.successful] if len(epidemic_metrics.transmission_events) > 0 else []
        transmission_count = len(recent_transmissions)
        
        if use_colors:
            lines.append(f"🔗 Recent Transmissions: {self.colorize(str(transmission_count), 'red' if transmission_count > 0 else 'dim')}")
        else:
            lines.append(f"🔗 Recent Transmissions: {transmission_count}")
        
        return lines
