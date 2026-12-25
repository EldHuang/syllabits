from flask import Flask, render_template, url_for, redirect
from flask_login import (LoginManager, current_user, login_required, login_user, logout_user)
from tables import db, User, UserSettings, Friend, Course, Grades, Assignments

app = Flask(__name__)
app.config["SECRET_KEY"] = "INPUT HERE"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///syllabits.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))

with app.app_context():
    db.create_all()

@app.route("/")
def home():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(port=1234, debug=True)