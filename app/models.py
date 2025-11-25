from dataclasses import dataclass, asdict
from typing import List, Tuple, Dict, Set, Optional
import random


@dataclass
class Player:
    id: int
    name: str
    overall: int
    club: str
    nation: str
    image: str
    league: str = ""  # League name
    league_id: int = 0  # League identifier from dataset

    def to_dict(self):
        """Convert Player to dictionary for serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict):
        """Create Player from dictionary."""
        return cls(**data)


class GameState:
    """Manages game state for a single user session."""
    
    def __init__(self, players: List[Player], used_ids: Set[int] = None, 
                 current_streak: int = 0, best_streak: int = 0, 
                 current_left_player: Optional[Player] = None):
        self.players = players
        self.used_ids = used_ids if used_ids is not None else set()
        self.current_streak = current_streak
        self.best_streak = best_streak
        self.current_left_player = current_left_player  # Winner moves left

    def _random_player(self, exclude_overall: Optional[int] = None) -> Player:
        """Get a random player that hasn't been used recently."""
        available = [p for p in self.players if p.id not in self.used_ids]
        
        # Exclude players with same overall rating if specified
        if exclude_overall is not None:
            available = [p for p in available if p.overall != exclude_overall]

        # Reset if we've used too many players
        if len(available) < 2:
            self.used_ids.clear()
            available = [p for p in self.players if exclude_overall is None or p.overall != exclude_overall]

        if not available:
            # Fallback: return first player if somehow empty
            return self.players[0] if self.players else None

        p = random.choice(available)
        self.used_ids.add(p.id)
        return p

    def new_round(self) -> Tuple[Player, Player]:
        """Generate a new round with two different players."""
        if len(self.players) < 2:
            raise ValueError("Not enough players to start a game")
        
        # If we have a winner from previous round, use it as left player
        if self.current_left_player is not None:
            p1 = self.current_left_player
            # Get a new right player with different rating
            p2 = self._random_player(exclude_overall=p1.overall)
            
            # Ensure different players and different ratings
            max_attempts = 20
            attempts = 0
            while (p2.id == p1.id or p2.overall == p1.overall) and attempts < max_attempts:
                p2 = self._random_player(exclude_overall=p1.overall)
                attempts += 1
            
            if p2.id == p1.id or p2.overall == p1.overall:
                raise ValueError("Cannot find a player with different rating")
            
            return p1, p2
        else:
            # First round: get two random players with different ratings
            p1 = self._random_player()
            p2 = self._random_player(exclude_overall=p1.overall)
            
            # Ensure different players and different ratings
            max_attempts = 20
            attempts = 0
            while (p2.id == p1.id or p2.overall == p1.overall) and attempts < max_attempts:
                p2 = self._random_player(exclude_overall=p1.overall)
                attempts += 1
            
            if p2.id == p1.id or p2.overall == p1.overall:
                raise ValueError("Cannot find two players with different ratings")
            
            return p1, p2

    def check_guess(self, chosen_id: int, guess: str, other_id: int) -> Dict:
        """Check if the user's guess is correct."""
        p_map = {p.id: p for p in self.players}
        
        if chosen_id not in p_map or other_id not in p_map:
            raise ValueError("Invalid player IDs")
        
        p1 = p_map[chosen_id]
        p2 = p_map[other_id]

        v1, v2 = p1.overall, p2.overall

        # Ratings should never be equal due to new_round logic, but handle it anyway
        if v1 == v2:
            correct = True  # Both answers would be correct, but we prevent this
        else:
            correct = (guess == "higher" and v1 > v2) or \
                      (guess == "lower" and v1 < v2)

        # Update streaks
        if correct:
            self.current_streak += 1
            self.best_streak = max(self.best_streak, self.current_streak)
            # Winner moves left: the chosen player becomes the new left player
            self.current_left_player = p1
        else:
            self.current_streak = 0
            # Reset left player on wrong answer
            self.current_left_player = None

        return {
            "correct": correct,
            "chosen_value": v1,
            "other_value": v2,
            "current_streak": self.current_streak,
            "best_streak": self.best_streak,
            "winner_player": p1 if correct else None
        }

    def reset_game(self):
        """Reset the game state for a new game."""
        self.used_ids.clear()
        self.current_streak = 0
        self.current_left_player = None
        # Keep best_streak as it's the user's record

    def to_dict(self) -> Dict:
        """Convert GameState to dictionary for session storage."""
        return {
            "used_ids": list(self.used_ids),
            "current_streak": self.current_streak,
            "best_streak": self.best_streak,
            "current_left_player": self.current_left_player.to_dict() if self.current_left_player else None
        }

    @classmethod
    def from_dict(cls, data: Dict, players: List[Player]):
        """Create GameState from dictionary."""
        used_ids = set(data.get("used_ids", []))
        current_streak = data.get("current_streak", 0)
        best_streak = data.get("best_streak", 0)
        
        # Restore left player if exists
        left_player_data = data.get("current_left_player")
        current_left_player = None
        if left_player_data:
            # Find the player by ID
            player_id = left_player_data.get("id")
            for p in players:
                if p.id == player_id:
                    current_left_player = p
                    break
        
        return cls(players, used_ids, current_streak, best_streak, current_left_player)
