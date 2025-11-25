from flask import Flask
import os
from .data_loader import load_players


def create_app():
    app = Flask(__name__,
        static_folder="static",
        template_folder="templates"
    )
    app.config["SECRET_KEY"] = "secret"
    
    # Load players data
    try:
        csv_path = os.path.join(os.path.dirname(__file__), "..", "Data", "players_clean.csv")
        players = load_players(csv_path)
        if not players:
            raise ValueError("No players loaded from CSV file")
        app.config["PLAYERS"] = players
    except Exception as e:
        # Log error in production
        print(f"Error loading players: {e}")
        app.config["PLAYERS"] = []

    # Register blueprints
    from app.auth.routes_auth import bp_auth
    from app.routes import bp as main_bp

    app.register_blueprint(bp_auth)
    app.register_blueprint(main_bp)

    return app
