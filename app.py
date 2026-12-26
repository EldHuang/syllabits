import secrets

from flask import Flask, render_template, url_for, redirect, flash
from flask_login import (LoginManager, current_user, login_required, login_user, logout_user)

from tables import db, User, UserSettings, Friend, Course, Grades, Assignments
from forms import LoginForm, RegisterForm
import random

from argon2 import PasswordHasher

app = Flask(__name__)
app.config["SECRET_KEY"] = "INPUT_HERE"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///syllabits.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()_+-=[]{}<>?/"
CODE_LEN = 8

db.init_app(app)

ph = PasswordHasher()

login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))

with app.app_context():
    db.create_all()

def generate_random_friend_code(db, User, length: int = CODE_LEN, max_attempts: int = 20) -> str:
    for _ in range(max_attempts):
        code = "FC" + "".join(secrets.choice(CHARACTERS) for _ in range(length))
        exists = db.session.scalar(
            db.select(User.id).where(User.friend_code == code).limit(1)
        )
        if exists is None:
            return code
    raise RuntimeError("Could not generate a unique friend code")


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    loginForm = LoginForm()

    # On Submit
    if loginForm.validate_on_submit():
        # Find User
        user = db.session.execute(db.select(User).filter_by(email=loginForm.email.data)).scalar()

        # If user exists and password is correct, log in
        if user and user.check_password(loginForm.password.data):
            login_user(user)
            return redirect(url_for("dashboard"))
        # If user doesn't exist or password is incorrect, flash error message
        else:
            flash("Invalid email or password.", "danger")
            return render_template("login.html", loginForm=loginForm)

    # On GET request, render the login form
    return render_template("login.html", loginForm=loginForm)

@app.route("/register", methods=["GET", "POST"])
def register():
    registerForm = RegisterForm()
    if registerForm.validate_on_submit():
        # Check if user already exists
        existing_user = db.session.execute(db.select(User).filter_by(email=registerForm.email.data)).scalar()
        if existing_user:
            flash("Email already registered. Please log in.", "danger")
            return redirect(url_for("login"))

        # Create new user
        hashed_password = ph.hash(registerForm.password.data)
        new_user = User(
            email=registerForm.email.data,
            password=hashed_password,
            friend_code=generate_random_friend_code(db, User),
        )

        db.session.add(new_user)
        db.session.commit()

        # FIX RETURN TO SET UP PAGE
        return redirect(url_for("home"))
    
    return render_template("register.html", registerForm=registerForm)

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(port=1234, debug=True)