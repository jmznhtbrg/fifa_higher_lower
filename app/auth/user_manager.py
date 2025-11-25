import json
import os
import hashlib
import re

USERS_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "Data", "users.json")

# Validation constants
MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 20
MIN_PASSWORD_LENGTH = 4
MAX_PASSWORD_LENGTH = 50


def load_users():
    """Load users from JSON file."""
    if not os.path.exists(USERS_FILE):
        return []

    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            data = f.read().strip()
            if data == "":
                return []
            return json.loads(data)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading users: {e}")
        return []


def save_users(users):
    """Save users to JSON file."""
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
        
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=4, ensure_ascii=False)
    except IOError as e:
        print(f"Error saving users: {e}")
        raise


def hash_password(password):
    """Hash password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()


def validate_username(username):
    """Validate username format."""
    if not username:
        return False, "Username cannot be empty."
    
    if len(username) < MIN_USERNAME_LENGTH:
        return False, f"Username must be at least {MIN_USERNAME_LENGTH} characters long."
    
    if len(username) > MAX_USERNAME_LENGTH:
        return False, f"Username must be at most {MAX_USERNAME_LENGTH} characters long."
    
    # Allow alphanumeric, underscore, and hyphen
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, "Username can only contain letters, numbers, underscores, and hyphens."
    
    return True, ""


def validate_password(password):
    """Validate password format."""
    if not password:
        return False, "Password cannot be empty."
    
    if len(password) < MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
    
    if len(password) > MAX_PASSWORD_LENGTH:
        return False, f"Password must be at most {MAX_PASSWORD_LENGTH} characters long."
    
    return True, ""


def register_user(username, password):
    """
    Register a new user.
    
    Returns:
        tuple: (success: bool, message: str)
    """
    # Validate username
    valid, msg = validate_username(username)
    if not valid:
        return False, msg
    
    # Validate password
    valid, msg = validate_password(password)
    if not valid:
        return False, msg
    
    # Normalize username (trim whitespace, lowercase for comparison)
    username_normalized = username.strip()
    
    users = load_users()

    # Check if username already exists (case-insensitive)
    for u in users:
        if u["username"].lower() == username_normalized.lower():
            return False, "Username already exists."

    # Create new user
    users.append({
        "username": username_normalized,
        "password": hash_password(password),
        "best_streak": 0
    })

    try:
        save_users(users)
        return True, "Account created successfully! You can now login."
    except Exception as e:
        return False, f"Error creating account: {str(e)}"


def authenticate(username, password):
    """
    Authenticate a user.
    
    Returns:
        bool: True if authentication successful, False otherwise
    """
    if not username or not password:
        return False
    
    users = load_users()
    pw_hash = hash_password(password)
    username_normalized = username.strip().lower()

    for u in users:
        if u["username"].lower() == username_normalized and u["password"] == pw_hash:
            return True

    return False
