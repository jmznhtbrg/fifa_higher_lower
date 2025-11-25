"""
Game History and Statistics Manager.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "..", "Data", "game_history.json")


def load_history() -> Dict:
    """Load game history from JSON file."""
    if not os.path.exists(HISTORY_FILE):
        return {}
    
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = f.read().strip()
            if data == "":
                return {}
            return json.loads(data)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading game history: {e}")
        return {}


def save_history(history: Dict):
    """Save game history to JSON file."""
    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=4, ensure_ascii=False)
    except IOError as e:
        print(f"Error saving game history: {e}")
        raise


def add_game_session(username: str, game_mode: str, final_streak: int, 
                    best_streak: int, total_rounds: int, correct_guesses: int):
    """
    Add a completed game session to history.
    
    Args:
        username: Username of the player
        game_mode: Game mode used (e.g., "classic", "custom")
        final_streak: Final streak when game ended
        best_streak: Best streak achieved in this session
        total_rounds: Total number of rounds played
        correct_guesses: Number of correct guesses
    """
    history = load_history()
    
    if username not in history:
        history[username] = {
            "sessions": [],
            "total_games": 0,
            "total_rounds": 0,
            "total_correct": 0,
            "best_streak_all_time": 0,
            "game_modes_played": []
        }
    
    # Add session
    session = {
        "timestamp": datetime.now().isoformat(),
        "game_mode": game_mode,
        "final_streak": final_streak,
        "best_streak": best_streak,
        "total_rounds": total_rounds,
        "correct_guesses": correct_guesses,
        "accuracy": round((correct_guesses / total_rounds * 100) if total_rounds > 0 else 0, 2)
    }
    
    history[username]["sessions"].append(session)
    
    # Update statistics
    history[username]["total_games"] += 1
    history[username]["total_rounds"] += total_rounds
    history[username]["total_correct"] += correct_guesses
    history[username]["best_streak_all_time"] = max(
        history[username]["best_streak_all_time"], 
        best_streak
    )
    
    # Ensure game_modes_played is a list
    if not isinstance(history[username]["game_modes_played"], list):
        if isinstance(history[username]["game_modes_played"], set):
            history[username]["game_modes_played"] = list(history[username]["game_modes_played"])
        else:
            history[username]["game_modes_played"] = []
    
    if game_mode not in history[username]["game_modes_played"]:
        history[username]["game_modes_played"].append(game_mode)
    
    save_history(history)


def get_user_statistics(username: str) -> Optional[Dict]:
    """
    Get statistics for a specific user.
    
    Returns:
        Dictionary with user statistics or None if user has no history
    """
    history = load_history()
    
    if username not in history:
        return None
    
    user_data = history[username]
    sessions = user_data.get("sessions", [])
    
    if not sessions:
        return None
    
    # Calculate additional statistics
    total_games = user_data.get("total_games", 0)
    total_rounds = user_data.get("total_rounds", 0)
    total_correct = user_data.get("total_correct", 0)
    
    overall_accuracy = round((total_correct / total_rounds * 100) if total_rounds > 0 else 0.0, 2)
    
    # Average rounds per game
    avg_rounds = round(total_rounds / total_games, 2) if total_games > 0 else 0
    
    # Recent games (last 10)
    recent_sessions = sorted(sessions, key=lambda x: x.get("timestamp", ""), reverse=True)[:10]
    
    return {
        "total_games": total_games,
        "total_rounds": total_rounds,
        "total_correct": total_correct,
        "overall_accuracy": overall_accuracy,
        "best_streak_all_time": user_data.get("best_streak_all_time", 0),
        "avg_rounds_per_game": avg_rounds,
        "game_modes_played": user_data.get("game_modes_played", []),
        "recent_sessions": recent_sessions
    }


def get_all_statistics() -> Dict:
    """Get statistics for all users."""
    return load_history()

