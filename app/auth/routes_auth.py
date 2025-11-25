from flask import Blueprint, render_template, request, redirect, session, url_for
from app.auth.user_manager import load_users, register_user, authenticate

bp_auth = Blueprint("auth", __name__)


# ---------------------------
# LOGIN
# ---------------------------
@bp_auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if authenticate(username, password):
            session["user"] = username
            return redirect(url_for("main.index"))

        return render_template("login.html", error="Invalid username or password.")

    return render_template("login.html")


# ---------------------------
# REGISTER
# ---------------------------
@bp_auth.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        success, msg = register_user(username, password)

        if success:
            # Redirect to login page after successful registration
            return redirect(url_for("auth.login"))
        else:
            return render_template("register.html", error=msg)

    return render_template("register.html")


# ---------------------------
# LOGOUT
# ---------------------------
@bp_auth.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
