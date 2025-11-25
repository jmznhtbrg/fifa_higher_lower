import csv
import os
from app.models import Player


def load_players(path):
    """
    Load players from CSV file with proper error handling.
    
    Args:
        path: Path to the CSV file
        
    Returns:
        List of Player objects
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file is empty or invalid
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Player data file not found: {path}")
    
    players = []
    default_image = "/static/images/no_image.png"  # Fallback image
    
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            
            if not reader.fieldnames:
                raise ValueError("CSV file is empty or invalid")

            required_fields = ["player_id", "short_name", "overall", "club_name", "nationality_name"]
            missing_fields = [field for field in required_fields if field not in reader.fieldnames]
            
            if missing_fields:
                raise ValueError(f"Missing required fields in CSV: {', '.join(missing_fields)}")

            for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                try:
                    # Validate and convert player_id
                    player_id = int(row["player_id"])
                    
                    # Validate name
                    name = row["short_name"].strip()
                    if not name:
                        continue  # Skip rows with empty names
                    
                    # Validate overall rating
                    overall = int(row["overall"])
                    if overall < 0 or overall > 100:
                        continue  # Skip invalid ratings
                    
                    # Get image URL or use default
                    image = row.get("player_face_url", "").strip()
                    if not image or image == "None" or not image.startswith("http"):
                        image = default_image
                    
                    # Get club, nation, and league (with fallbacks)
                    club = row.get("club_name", "").strip() or "Unknown Club"
                    nation = row.get("nationality_name", "").strip() or "Unknown Nation"
                    league = row.get("league_name", "").strip() or "Unknown League"
                    league_id = row.get("league_id", "").strip()
                    league_id = int(league_id) if league_id.isdigit() else 0
                    
                    players.append(
                        Player(
                            id=player_id,
                            name=name,
                            overall=overall,
                            club=club,
                            nation=nation,
                            image=image,
                            league=league,
                            league_id=league_id
                        )
                    )
                except (ValueError, KeyError) as e:
                    # Skip invalid rows but continue processing
                    continue
                except Exception as e:
                    # Log unexpected errors but continue
                    print(f"Warning: Error processing row {row_num}: {e}")
                    continue
        
        if not players:
            raise ValueError("No valid players found in CSV file")
        
        return players
        
    except FileNotFoundError:
        raise
    except Exception as e:
        raise ValueError(f"Error reading player data: {str(e)}")
