"""
Memory module for agents, using Pydantic for data validation.
"""

from datetime import datetime
from typing import List, Literal
from pydantic import BaseModel, Field

# Define memory types
MemoryType = Literal[
    "message", 
    "thought", 
    "news", 
    "state_change", 
    "observation", 
    "outcome",
    "behavior",
    "reflection"
]

class MemoryItem(BaseModel):
    """A single memory item with timestamp and metadata"""
    memory_type: MemoryType
    content: str
    day: int
    hour: int
    
    def __str__(self):
        return f"[Day {self.day}, {self.hour:02d}:00] ({self.memory_type}): {self.content}"

    def to_dict(self):
        """Convert the memory item to a dictionary."""
        return self.model_dump()

class AgentMemory:
    """Manages an agent's collection of memories"""
    
    def __init__(self, max_size: int = 1000):
        self.history: List[MemoryItem] = []
        self.max_size = max_size  # Prevent unbounded growth
    
    def add_memory(self, memory_type: MemoryType, content: str, day: int, hour: int):
        """Add a new memory to the agent's history with size limit"""
        memory_item = MemoryItem(memory_type=memory_type, content=content, day=day, hour=hour)
        self.history.append(memory_item)
        
        # Keep only the most recent memories if we exceed max_size
        if len(self.history) > self.max_size:
            # Keep last max_size items
            self.history = self.history[-self.max_size:]
    
    def get_recent_memories(self, count: int) -> List[MemoryItem]:
        """Retrieve the most recent memories"""
        return self.history[-count:]
    
    def get_memories_last_n_days(self, days: int, current_day: int) -> List[MemoryItem]:
        """Get memories from the last n days"""
        cutoff_day = current_day - days
        return [m for m in self.history if m.day >= cutoff_day]
    
    def get_memories_by_type(self, memory_type: MemoryType) -> List[MemoryItem]:
        """Filter memories by a specific type"""
        return [mem for mem in self.history if mem.memory_type == memory_type]

