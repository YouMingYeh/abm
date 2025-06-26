"""
Position and spatial utilities for the ABM simulation.
"""

from dataclasses import dataclass
from typing import List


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
    
    def manhattan_distance_to(self, other: 'Position') -> int:
        """Calculate Manhattan distance to another position"""
        return abs(self.x - other.x) + abs(self.y - other.y)
    
    def is_adjacent_to(self, other: 'Position') -> bool:
        """Check if this position is adjacent to another"""
        return self.distance_to(other) <= 1.5  # Covers 8-directional adjacency
