import json
import os

SCORES_PATH = os.path.join(os.path.dirname(__file__), "..", "Data", "scores.json")


def load_scores():
    """Load scores from JSON file."""
    if not os.path.exists(SCORES_PATH):
        return {}
    
    try:
        with open(SCORES_PATH, "r", encoding="utf-8") as f:
            data = f.read().strip()
            if data == "":
                return {}
            return json.loads(data)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading scores: {e}")
        return {}


def save_scores(scores):
    """Save scores to JSON file."""
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(SCORES_PATH), exist_ok=True)
        
        with open(SCORES_PATH, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=4, ensure_ascii=False)
    except IOError as e:
        print(f"Error saving scores: {e}")
        raise


def update_user_score(username, new_score):
    """
    Update user's high score if the new score is higher.
    
    Args:
        username: Username of the player
        new_score: New score to potentially save
        
    Returns:
        bool: True if score was updated, False otherwise
    """
    if not username:
        return False
    
    try:
        new_score = int(new_score)
        if new_score < 0:
            return False
    except (ValueError, TypeError):
        return False
    
    scores = load_scores()
    old_score = scores.get(username, 0)

    if new_score > old_score:
        scores[username] = new_score
        try:
            save_scores(scores)
            return True
        except Exception as e:
            print(f"Error saving score: {e}")
            return False
    
    return False


def get_user_score(username):
    """Get the current high score for a user."""
    if not username:
        return 0
    
    scores = load_scores()
    return scores.get(username, 0)
