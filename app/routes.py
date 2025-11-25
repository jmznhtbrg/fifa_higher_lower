from flask import Blueprint, render_template, request, redirect, session, url_for, current_app, flash
from app.score_manager import update_user_score, load_scores, get_user_score
from app.models import GameState, Player
from app.game_mode import (
    filter_classic_mode,
    filter_custom_mode,
    build_country_league_options,
    TOP_5_LEAGUES,
    LEAGUE_KEY_LOOKUP,
)
from app.game_history import add_game_session, get_user_statistics, get_all_statistics
from app.achievements import check_achievements, get_user_achievements

bp = Blueprint("main", __name__)


def get_filtered_players() -> list:
    """Get filtered players based on selected game mode."""
    all_players = current_app.config.get("PLAYERS", [])
    game_mode = session.get("game_mode", "classic")
    
    if game_mode == "classic":
        return filter_classic_mode(all_players)
    elif game_mode == "custom":
        selected_leagues = session.get("selected_leagues", [])
        min_rating = session.get("min_rating", 0)
        return filter_custom_mode(all_players, selected_leagues, min_rating)
    else:
        return all_players


def get_or_create_game_state() -> GameState:
    """Get or create a game state for the current session."""
    players = get_filtered_players()
    
    if not players:
        raise ValueError("No players available for selected game mode")
    
    # Get game state from session or create new one
    if "game_state" in session:
        try:
            game_state = GameState.from_dict(session["game_state"], players)
        except (KeyError, ValueError, TypeError):
            # If deserialization fails, create new state
            game_state = GameState(players)
    else:
        game_state = GameState(players)
    
    return game_state


def save_game_state(game_state: GameState):
    """Save game state to session."""
    session["game_state"] = game_state.to_dict()


def initialize_game_session():
    """Initialize game session tracking."""
    if "game_session" not in session:
        session["game_session"] = {
            "total_rounds": 0,
            "correct_guesses": 0,
            "started": False,
            "saved": False
        }
    else:
        # Ensure saved flag is reset when starting a new session
        if not session["game_session"].get("started", False):
            session["game_session"]["saved"] = False


def save_active_game_session_if_exists():
    """
    Save game session statistics if an active game exists and user is navigating away.
    This ensures stats are saved even if user doesn't explicitly click 'End Game'.
    """
    # Only save if user is logged in
    if "user" not in session:
        return False
    
    # Only save if navigating to certain routes (not game-related routes)
    game_routes = {"main.play", "main.guess", "main.end_game", "main.reset", "main.game_result", "main.select_mode", "main.set_mode"}
    if request.endpoint in game_routes:
        return False
    
    # Check if there's an active game session that hasn't been saved yet
    game_session = session.get("game_session", {})
    total_rounds = game_session.get("total_rounds", 0)
    
    # Only save if there are rounds played and game was started
    if total_rounds > 0 and game_session.get("started", False):
        # Check if already saved (by checking if there's a saved flag)
        if game_session.get("saved", False):
            return False
        
        username = session["user"]
        game_mode = session.get("game_mode", "classic")
        
        # Get game state
        try:
            game_state = get_or_create_game_state()
            final_streak = game_state.current_streak
            best_streak = game_state.best_streak
        except:
            final_streak = 0
            best_streak = 0
        
        correct_guesses = game_session.get("correct_guesses", 0)
        
        # Save game history
        add_game_session(
            username=username,
            game_mode=game_mode,
            final_streak=final_streak,
            best_streak=best_streak,
            total_rounds=total_rounds,
            correct_guesses=correct_guesses
        )
        
        # Check achievements
        newly_unlocked = check_achievements(
            username=username,
            game_mode=game_mode,
            best_streak=best_streak,
            total_rounds=total_rounds,
            correct_guesses=correct_guesses
        )
        
        if newly_unlocked:
            achievement_names = [get_user_achievements(username)["all_achievements"][aid]["name"] 
                              for aid in newly_unlocked]
            flash(f"🎉 Achievement Unlocked: {', '.join(achievement_names)}!", "success")
        
        # Mark as saved to prevent duplicate saves
        session["game_session"]["saved"] = True
        
        return True
    
    return False


# -------------------------------------------------
# Login-Schutz
# -------------------------------------------------
@bp.before_request
def require_login():
    open_routes = {"auth.login", "auth.register", "static", "main.select_mode", "main.set_mode"}
    if session.get("user") is None and request.endpoint not in open_routes:
        return redirect(url_for("auth.login"))
    
    # Auto-save game session if user navigates away from game
    save_active_game_session_if_exists()


# -------------------------------------------------
# Index
# -------------------------------------------------
@bp.route("/")
def index():
    players = current_app.config.get("PLAYERS", [])
    username = session.get("user", "Guest")
    
    # Get current best streak from session game state if available
    best_streak = 0
    if "game_state" in session:
        try:
            game_state = get_or_create_game_state()
            best_streak = game_state.best_streak
        except:
            pass
    
    # Get user statistics
    stats = None
    if username != "Guest":
        stats = get_user_statistics(username)
    
    return render_template(
        "home.html", 
        player_count=len(players),
        username=username,
        best_streak=best_streak,
        stats=stats,
        current_route="index"
    )


# -------------------------------------------------
# Select Game Mode
# -------------------------------------------------
@bp.route("/select-mode")
def select_mode():
    """Show game mode selection page."""
    all_players = current_app.config.get("PLAYERS", [])
    country_leagues = build_country_league_options(all_players)
    
    # Count players in classic mode
    classic_players = filter_classic_mode(all_players)
    
    return render_template(
        "select_mode.html",
        classic_player_count=len(classic_players),
        country_leagues=country_leagues,
        top_5_leagues=TOP_5_LEAGUES,
        selected_leagues=session.get("selected_leagues", []),
        current_route="play"
    )


# -------------------------------------------------
# Set Game Mode
# -------------------------------------------------
@bp.route("/set-mode", methods=["POST"])
def set_mode():
    """Set the game mode and filter players."""
    game_mode = request.form.get("game_mode", "classic")
    
    if game_mode == "classic":
        session["game_mode"] = "classic"
        session.pop("selected_leagues", None)
        session.pop("min_rating", None)
        flash("Classic Mode selected! Top 5 Leagues, Rating >= 75", "success")
    elif game_mode == "custom":
        selected_leagues = request.form.getlist("leagues")
        min_rating = int(request.form.get("min_rating", 0))
        
        valid_leagues = [key for key in selected_leagues if key in LEAGUE_KEY_LOOKUP]
        if not valid_leagues:
            flash("Please select at least one league for Custom Mode.", "error")
            return redirect(url_for("main.select_mode"))
        
        session["game_mode"] = "custom"
        session["selected_leagues"] = valid_leagues
        session["min_rating"] = min_rating
        flash(f"Custom Mode selected! {len(valid_leagues)} league(s), Rating >= {min_rating}", "success")
    else:
        flash("Invalid game mode selected.", "error")
        return redirect(url_for("main.select_mode"))
    
    # Save current session before changing mode if there are rounds played
    game_session = session.get("game_session", {})
    total_rounds = game_session.get("total_rounds", 0)
    
    if total_rounds > 0 and game_session.get("started", False) and not game_session.get("saved", False):
        # Save the session before changing mode
        if "user" in session:
            username = session["user"]
            old_game_mode = session.get("game_mode", "classic")
            
            try:
                game_state = get_or_create_game_state()
                final_streak = game_state.current_streak
                best_streak = game_state.best_streak
            except:
                final_streak = 0
                best_streak = 0
            
            correct_guesses = game_session.get("correct_guesses", 0)
            
            add_game_session(
                username=username,
                game_mode=old_game_mode,
                final_streak=final_streak,
                best_streak=best_streak,
                total_rounds=total_rounds,
                correct_guesses=correct_guesses
            )
            
            check_achievements(
                username=username,
                game_mode=old_game_mode,
                best_streak=best_streak,
                total_rounds=total_rounds,
                correct_guesses=correct_guesses
            )
    
    # Reset game state when changing mode
    session.pop("game_state", None)
    session.pop("game_session", None)
    
    return redirect(url_for("main.play"))


# -------------------------------------------------
# Play
# -------------------------------------------------
@bp.route("/play")
def play():
    # Check if game mode is set
    if "game_mode" not in session:
        flash("Please select a game mode first!", "info")
        return redirect(url_for("main.select_mode"))
    
    try:
        # Initialize game session tracking
        initialize_game_session()
        session["game_session"]["started"] = True
        
        game_state = get_or_create_game_state()
        p1, p2 = game_state.new_round()
        save_game_state(game_state)
        feedback = session.pop("last_feedback", None)
        game_over_pending = bool(session.get("game_over_payload")) and feedback and feedback.get("outcome") == "incorrect"
        
        return render_template(
            "game.html",
            p1=p1,
            p2=p2,
            streak=game_state.current_streak,
            best=game_state.best_streak,
            game_mode=session.get("game_mode", "classic"),
            feedback=feedback,
            game_over_pending=game_over_pending,
            current_route="play"
        )
    except (ValueError, IndexError) as e:
        flash(f"Error starting game: {str(e)}. Please select a different mode.", "error")
        return redirect(url_for("main.select_mode"))
    except Exception as e:
        flash(f"An unexpected error occurred: {str(e)}", "error")
        return redirect(url_for("main.index"))


# -------------------------------------------------
# Guess / Score speichern
# -------------------------------------------------
@bp.route("/guess", methods=["POST"])
def guess():
    if "user" not in session:
        return redirect(url_for("auth.login"))

    try:
        # Initialize game session if not exists
        initialize_game_session()
        
        game_state = get_or_create_game_state()
        
        # Validate input
        try:
            chosen_id = int(request.form.get("chosen_id", 0))
            other_id = int(request.form.get("other_id", 0))
            guess_value = request.form.get("guess", "").lower()
        except (ValueError, KeyError):
            flash("Invalid input. Please try again.", "error")
            return redirect(url_for("main.play"))
        
        if guess_value not in ["higher", "lower"]:
            flash("Invalid guess. Please choose higher or lower.", "error")
            return redirect(url_for("main.play"))

        # Check guess
        result = game_state.check_guess(chosen_id, guess_value, other_id)
        save_game_state(game_state)

        # Update game session tracking
        session["game_session"]["total_rounds"] += 1
        if result["correct"]:
            session["game_session"]["correct_guesses"] += 1

        # Update high score
        username = session["user"]
        update_user_score(username, result["best_streak"])

        # Get player objects for display
        p_map = {p.id: p for p in game_state.players}
        
        if chosen_id not in p_map or other_id not in p_map:
            flash("Invalid player IDs.", "error")
            return redirect(url_for("main.play"))

        if result["correct"]:
            session["last_feedback"] = {"outcome": "correct"}
            return redirect(url_for("main.play"))
        else:
            serializable_result = {
                "correct": result["correct"],
                "chosen_value": result["chosen_value"],
                "other_value": result["other_value"],
                "current_streak": result["current_streak"],
                "best_streak": result["best_streak"]
            }
            session["last_feedback"] = {"outcome": "incorrect"}
            session["game_over_payload"] = {
                "result": serializable_result,
                "chosen_player": p_map[chosen_id].to_dict(),
                "other_player": p_map[other_id].to_dict()
            }
            return redirect(url_for("main.play"))
    except ValueError as e:
        flash(f"Error: {str(e)}", "error")
        return redirect(url_for("main.play"))
    except Exception as e:
        flash(f"An unexpected error occurred: {str(e)}", "error")
        return redirect(url_for("main.index"))


# -------------------------------------------------
# Game Result View
# -------------------------------------------------
@bp.route("/game-result")
def game_result():
    """Render the last stored game result."""
    data = session.get("game_over_payload")
    if not data:
        flash("No recent result available.", "info")
        return redirect(url_for("main.play"))
    
    session.pop("game_over_payload", None)
    result = data.get("result", {})
    p1 = data.get("chosen_player")
    p2 = data.get("other_player")
    
    return render_template(
        "result.html",
        result=result,
        p1=p1,
        p2=p2,
        game_mode=session.get("game_mode", "classic"),
        current_route="play"
    )


# -------------------------------------------------
# End Game / Save Session
# -------------------------------------------------
@bp.route("/end-game")
def end_game():
    """End current game and save statistics."""
    if "user" not in session:
        return redirect(url_for("auth.login"))
    
    username = session["user"]
    game_mode = session.get("game_mode", "classic")
    
    # Get game state
    try:
        game_state = get_or_create_game_state()
        final_streak = game_state.current_streak
        best_streak = game_state.best_streak
    except:
        final_streak = 0
        best_streak = 0
    
    # Get session stats
    game_session = session.get("game_session", {})
    total_rounds = game_session.get("total_rounds", 0)
    correct_guesses = game_session.get("correct_guesses", 0)
    
    # Check if already saved (to avoid duplicate saves)
    game_session = session.get("game_session", {})
    already_saved = game_session.get("saved", False)
    
    # Save game history
    if total_rounds > 0 and not already_saved:
        add_game_session(
            username=username,
            game_mode=game_mode,
            final_streak=final_streak,
            best_streak=best_streak,
            total_rounds=total_rounds,
            correct_guesses=correct_guesses
        )
        
        # Check achievements
        newly_unlocked = check_achievements(
            username=username,
            game_mode=game_mode,
            best_streak=best_streak,
            total_rounds=total_rounds,
            correct_guesses=correct_guesses
        )
        
        if newly_unlocked:
            achievement_names = [get_user_achievements(username)["all_achievements"][aid]["name"] 
                              for aid in newly_unlocked]
            flash(f"🎉 Achievement Unlocked: {', '.join(achievement_names)}!", "success")
        
        # Mark as saved
        session["game_session"]["saved"] = True
    
    # Reset game state
    session.pop("game_state", None)
    session.pop("game_session", None)
    
    flash("Game ended! Statistics saved.", "info")
    return redirect(url_for("main.statistics"))


# -------------------------------------------------
# Reset Game
# -------------------------------------------------
@bp.route("/reset")
def reset_game():
    """Reset the current game state."""
    # Save current session before resetting if there are rounds played
    game_session = session.get("game_session", {})
    total_rounds = game_session.get("total_rounds", 0)
    
    if total_rounds > 0 and game_session.get("started", False) and not game_session.get("saved", False):
        # Save the session before resetting
        if "user" in session:
            username = session["user"]
            game_mode = session.get("game_mode", "classic")
            
            try:
                game_state = get_or_create_game_state()
                final_streak = game_state.current_streak
                best_streak = game_state.best_streak
            except:
                final_streak = 0
                best_streak = 0
            
            correct_guesses = game_session.get("correct_guesses", 0)
            
            add_game_session(
                username=username,
                game_mode=game_mode,
                final_streak=final_streak,
                best_streak=best_streak,
                total_rounds=total_rounds,
                correct_guesses=correct_guesses
            )
            
            check_achievements(
                username=username,
                game_mode=game_mode,
                best_streak=best_streak,
                total_rounds=total_rounds,
                correct_guesses=correct_guesses
            )
    
    if "game_state" in session:
        try:
            game_state = get_or_create_game_state()
            game_state.reset_game()
            save_game_state(game_state)
            flash("Game reset successfully!", "success")
        except:
            session.pop("game_state", None)
    
    # Reset session tracking
    session.pop("game_session", None)
    
    return redirect(url_for("main.index"))


# -------------------------------------------------
# Leaderboard
# -------------------------------------------------
@bp.route("/leaderboard")
def leaderboard():
    try:
        scores = load_scores()
        all_stats = get_all_statistics()
        current_user = session.get("user")
        
        # Create leaderboard entries with accuracy
        leaderboard_data = []
        for username, best_streak in scores.items():
            user_stats = get_user_statistics(username)
            accuracy = float(user_stats.get("overall_accuracy", 0.0)) if user_stats else 0.0
            leaderboard_data.append({
                "username": username,
                "best_streak": best_streak,
                "accuracy": accuracy
            })
        
        # Sort by best_streak (desc), then by accuracy (desc)
        sorted_scores = sorted(leaderboard_data, key=lambda x: (x["best_streak"], x["accuracy"]), reverse=True)
        
        return render_template(
            "leaderboard.html", 
            scores=sorted_scores,
            current_user=current_user,
            current_route="leaderboard"
        )
    except Exception as e:
        flash(f"Error loading leaderboard: {str(e)}", "error")
        return redirect(url_for("main.index"))


# -------------------------------------------------
# Statistics
# -------------------------------------------------
@bp.route("/statistics")
def statistics():
    """Show user statistics page."""
    username = session.get("user")
    
    if not username:
        flash("Please login to view statistics.", "error")
        return redirect(url_for("auth.login"))
    
    stats = get_user_statistics(username)
    current_score = get_user_score(username)
    
    if not stats:
        stats = {
            "total_games": 0,
            "total_rounds": 0,
            "total_correct": 0,
            "overall_accuracy": 0,
            "best_streak_all_time": current_score,
            "avg_rounds_per_game": 0,
            "game_modes_played": [],
            "recent_sessions": []
        }
    
    return render_template(
        "statistics.html",
        stats=stats,
        current_score=current_score,
        username=username,
        current_route="statistics"
    )


# -------------------------------------------------
# Achievements
# -------------------------------------------------
@bp.route("/achievements")
def achievements():
    """Show user achievements page."""
    username = session.get("user")
    
    if not username:
        flash("Please login to view achievements.", "error")
        return redirect(url_for("auth.login"))
    
    achievements_data = get_user_achievements(username)
    
    return render_template(
        "achievements.html",
        achievements_data=achievements_data,
        username=username,
        current_route="achievements"
    )
