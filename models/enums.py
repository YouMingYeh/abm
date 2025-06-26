"""
Enumerations for the ABM simulation system.
"""

from enum import Enum


class AgentState(Enum):
    """Agent activity states"""
    AT_HOME = "home"
    OUTSIDE = "outside"


class HealthState(Enum):
    """SEIRD epidemic health states"""
    SUSCEPTIBLE = "S"
    EXPOSED = "E" 
    INFECTED = "I"
    RECOVERED = "R"
    DEAD = "D"
    
    def __str__(self):
        return self.value


class MaskBehavior(Enum):
    """Mask wearing behavior"""
    NO_MASK = "no_mask"
    WEARING_MASK = "wearing_mask"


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
