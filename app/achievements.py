"""
Achievements System for tracking user accomplishments.
"""

import json
import os
from typing import Dict, List, Set
from app.game_history import get_user_statistics
from app.score_manager import get_user_score

ACHIEVEMENTS_FILE = os.path.join(os.path.dirname(__file__), "..", "Data", "achievements.json")

# Define all achievements
ACHIEVEMENTS = {
    "first_game": {
        "name": "First Steps",
        "description": "Play your first game",
        "icon": "🎮"
    },
    "streak_5": {
        "name": "Getting Started",
        "description": "Achieve a streak of 5",
        "icon": "🔥"
    },
    "streak_10": {
        "name": "On Fire",
        "description": "Achieve a streak of 10",
        "icon": "🔥🔥"
    },
    "streak_20": {
        "name": "Unstoppable",
        "description": "Achieve a streak of 20",
        "icon": "🔥🔥🔥"
    },
    "streak_50": {
        "name": "Legendary",
        "description": "Achieve a streak of 50",
        "icon": "👑"
    },
    "games_10": {
        "name": "Veteran",
        "description": "Play 10 games",
        "icon": "🎯"
    },
    "games_50": {
        "name": "Dedicated",
        "description": "Play 50 games",
        "icon": "💪"
    },
    "games_100": {
        "name": "Addicted",
        "description": "Play 100 games",
        "icon": "🏆"
    },
    "accuracy_80": {
        "name": "Sharp Shooter",
        "description": "Achieve 80% accuracy in a game",
        "icon": "🎯"
    },
    "accuracy_90": {
        "name": "Precision Master",
        "description": "Achieve 90% accuracy in a game",
        "icon": "⭐"
    },
    "classic_mode": {
        "name": "Classic Player",
        "description": "Play Classic Mode",
        "icon": "⚽"
    },
    "custom_mode": {
        "name": "Customizer",
        "description": "Play Custom Mode",
        "icon": "🎨"
    }
}


def load_achievements() -> Dict:
    """Load achievements data from JSON file."""
    if not os.path.exists(ACHIEVEMENTS_FILE):
        return {}
    
    try:
        with open(ACHIEVEMENTS_FILE, "r", encoding="utf-8") as f:
            data = f.read().strip()
            if data == "":
                return {}
            return json.loads(data)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading achievements: {e}")
        return {}


def save_achievements(achievements: Dict):
    """Save achievements data to JSON file."""
    try:
        os.makedirs(os.path.dirname(ACHIEVEMENTS_FILE), exist_ok=True)
        with open(ACHIEVEMENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(achievements, f, indent=4, ensure_ascii=False)
    except IOError as e:
        print(f"Error saving achievements: {e}")
        raise


def check_achievements(username: str, game_mode: str, best_streak: int, 
                      total_rounds: int, correct_guesses: int) -> List[str]:
    """
    Check and unlock achievements for a user based on their game session.
    
    Args:
        username: Username of the player
        game_mode: Game mode used
        best_streak: Best streak achieved
        total_rounds: Total rounds played
        correct_guesses: Number of correct guesses
        
    Returns:
        List of newly unlocked achievement IDs
    """
    achievements_data = load_achievements()
    
    if username not in achievements_data:
        achievements_data[username] = {
            "unlocked": [],
            "unlocked_at": {}
        }
    
    unlocked = set(achievements_data[username].get("unlocked", []))
    newly_unlocked = []
    
    # Get user statistics
    stats = get_user_statistics(username)
    user_score = get_user_score(username)
    
    # For streak achievements, check against all-time best streak, not just session best
    # Use the maximum of session best_streak and current user_score to handle cases
    # where the score manager might have a higher value
    all_time_best_streak = max(user_score, best_streak)
    if stats and stats.get("best_streak_all_time"):
        all_time_best_streak = max(all_time_best_streak, stats.get("best_streak_all_time"))
    
    # Check streak achievements against all-time best streak
    if all_time_best_streak >= 5 and "streak_5" not in unlocked:
        unlocked.add("streak_5")
        newly_unlocked.append("streak_5")
    
    if all_time_best_streak >= 10 and "streak_10" not in unlocked:
        unlocked.add("streak_10")
        newly_unlocked.append("streak_10")
    
    if all_time_best_streak >= 20 and "streak_20" not in unlocked:
        unlocked.add("streak_20")
        newly_unlocked.append("streak_20")
    
    if all_time_best_streak >= 50 and "streak_50" not in unlocked:
        unlocked.add("streak_50")
        newly_unlocked.append("streak_50")
    
    # Check game count achievements
    if stats:
        total_games = stats.get("total_games", 0)
        
        if total_games >= 1 and "first_game" not in unlocked:
            unlocked.add("first_game")
            newly_unlocked.append("first_game")
        
        if total_games >= 10 and "games_10" not in unlocked:
            unlocked.add("games_10")
            newly_unlocked.append("games_10")
        
        if total_games >= 50 and "games_50" not in unlocked:
            unlocked.add("games_50")
            newly_unlocked.append("games_50")
        
        if total_games >= 100 and "games_100" not in unlocked:
            unlocked.add("games_100")
            newly_unlocked.append("games_100")
    
    # Check accuracy achievements
    if total_rounds > 0:
        accuracy = (correct_guesses / total_rounds) * 100
        
        if accuracy >= 80 and "accuracy_80" not in unlocked:
            unlocked.add("accuracy_80")
            newly_unlocked.append("accuracy_80")
        
        if accuracy >= 90 and "accuracy_90" not in unlocked:
            unlocked.add("accuracy_90")
            newly_unlocked.append("accuracy_90")
    
    # Check mode achievements
    if game_mode == "classic" and "classic_mode" not in unlocked:
        unlocked.add("classic_mode")
        newly_unlocked.append("classic_mode")
    
    if game_mode == "custom" and "custom_mode" not in unlocked:
        unlocked.add("custom_mode")
        newly_unlocked.append("custom_mode")
    
    # Save updated achievements
    achievements_data[username]["unlocked"] = list(unlocked)
    
    # Record unlock timestamps for newly unlocked achievements
    from datetime import datetime
    for achievement_id in newly_unlocked:
        achievements_data[username]["unlocked_at"][achievement_id] = datetime.now().isoformat()
    
    save_achievements(achievements_data)
    
    return newly_unlocked


def get_user_achievements(username: str) -> Dict:
    """
    Get all achievements for a user.
    Also checks and updates achievements retroactively based on current stats.
    
    Returns:
        Dictionary with unlocked achievements and progress
    """
    achievements_data = load_achievements()
    
    if username not in achievements_data:
        achievements_data[username] = {
            "unlocked": [],
            "unlocked_at": {}
        }
    
    unlocked = set(achievements_data[username].get("unlocked", []))
    
    # Get current stats to check for missing achievements
    stats = get_user_statistics(username)
    user_score = get_user_score(username)
    
    # Determine all-time best streak
    all_time_best_streak = user_score
    if stats and stats.get("best_streak_all_time"):
        all_time_best_streak = max(all_time_best_streak, stats.get("best_streak_all_time"))
    
    # Retroactively check and unlock missing achievements
    newly_unlocked = []
    from datetime import datetime
    
    # Check streak achievements
    if all_time_best_streak >= 5 and "streak_5" not in unlocked:
        unlocked.add("streak_5")
        newly_unlocked.append("streak_5")
    if all_time_best_streak >= 10 and "streak_10" not in unlocked:
        unlocked.add("streak_10")
        newly_unlocked.append("streak_10")
    if all_time_best_streak >= 20 and "streak_20" not in unlocked:
        unlocked.add("streak_20")
        newly_unlocked.append("streak_20")
    if all_time_best_streak >= 50 and "streak_50" not in unlocked:
        unlocked.add("streak_50")
        newly_unlocked.append("streak_50")
    
    # Check game count achievements
    if stats:
        total_games = stats.get("total_games", 0)
        if total_games >= 1 and "first_game" not in unlocked:
            unlocked.add("first_game")
            newly_unlocked.append("first_game")
        if total_games >= 10 and "games_10" not in unlocked:
            unlocked.add("games_10")
            newly_unlocked.append("games_10")
        if total_games >= 50 and "games_50" not in unlocked:
            unlocked.add("games_50")
            newly_unlocked.append("games_50")
        if total_games >= 100 and "games_100" not in unlocked:
            unlocked.add("games_100")
            newly_unlocked.append("games_100")
        
        # Check mode achievements from game_modes_played
        game_modes = stats.get("game_modes_played", [])
        if "classic" in game_modes and "classic_mode" not in unlocked:
            unlocked.add("classic_mode")
            newly_unlocked.append("classic_mode")
        if "custom" in game_modes and "custom_mode" not in unlocked:
            unlocked.add("custom_mode")
            newly_unlocked.append("custom_mode")
        
        # Check accuracy achievements from sessions
        sessions = stats.get("recent_sessions", [])
        for session in sessions:
            session_accuracy = session.get("accuracy", 0)
            if session_accuracy >= 90 and "accuracy_90" not in unlocked:
                unlocked.add("accuracy_90")
                newly_unlocked.append("accuracy_90")
            elif session_accuracy >= 80 and "accuracy_80" not in unlocked:
                unlocked.add("accuracy_80")
                newly_unlocked.append("accuracy_80")
    
    # Save updated achievements if any were newly unlocked
    if newly_unlocked:
        achievements_data[username]["unlocked"] = list(unlocked)
        if "unlocked_at" not in achievements_data[username]:
            achievements_data[username]["unlocked_at"] = {}
        for achievement_id in newly_unlocked:
            if achievement_id not in achievements_data[username]["unlocked_at"]:
                achievements_data[username]["unlocked_at"][achievement_id] = datetime.now().isoformat()
        save_achievements(achievements_data)
    
    # Calculate progress for each achievement
    progress = {}
    for achievement_id, achievement in ACHIEVEMENTS.items():
        progress[achievement_id] = {
            "unlocked": achievement_id in unlocked,
            "progress": 0,
            "max": 1
        }
        
        # Calculate progress for specific achievements
        if achievement_id == "streak_5":
            progress[achievement_id]["progress"] = min(all_time_best_streak, 5)
            progress[achievement_id]["max"] = 5
        elif achievement_id == "streak_10":
            progress[achievement_id]["progress"] = min(all_time_best_streak, 10)
            progress[achievement_id]["max"] = 10
        elif achievement_id == "streak_20":
            progress[achievement_id]["progress"] = min(all_time_best_streak, 20)
            progress[achievement_id]["max"] = 20
        elif achievement_id == "streak_50":
            progress[achievement_id]["progress"] = min(all_time_best_streak, 50)
            progress[achievement_id]["max"] = 50
        elif stats:
            if achievement_id == "games_10":
                progress[achievement_id]["progress"] = min(stats.get("total_games", 0), 10)
                progress[achievement_id]["max"] = 10
            elif achievement_id == "games_50":
                progress[achievement_id]["progress"] = min(stats.get("total_games", 0), 50)
                progress[achievement_id]["max"] = 50
            elif achievement_id == "games_100":
                progress[achievement_id]["progress"] = min(stats.get("total_games", 0), 100)
                progress[achievement_id]["max"] = 100
    
    return {
        "unlocked": list(unlocked),
        "all_achievements": ACHIEVEMENTS,
        "progress": progress,
        "unlocked_at": achievements_data[username].get("unlocked_at", {})
    }

