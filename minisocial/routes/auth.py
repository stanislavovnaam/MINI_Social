import re

from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth import login_required
from ..config import USERNAME_PATTERN
from ..db import get_db_connection


def is_registration_enabled() -> bool:
    with get_db_connection() as db:
        row = db.execute(
            "SELECT value FROM app_settings WHERE key='registration_enabled'"
        ).fetchone()
    return row is None or row["value"] == "1"


def register_routes(app):
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            if not is_registration_enabled():
                flash("Регистрация отключена.", "error")
                return redirect(url_for("login"))
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not re.match(USERNAME_PATTERN, username):
                flash("Неверный формат логина.", "error")
                return redirect(url_for("register"))
            if len(password) < 8:
                flash("Пароль должен быть не короче 8 символов.", "error")
                return redirect(url_for("register"))
            try:
                with get_db_connection() as db:
                    db.execute(
                        """
                        INSERT INTO users (username, password_hash, role, status)
                        VALUES (?, ?, 'user', 'active')
                        """,
                        (username, generate_password_hash(password)),
                    )
                    db.commit()
            except Exception:
                flash("Не удалось зарегистрироваться.", "error")
                return redirect(url_for("register"))
            flash("Регистрация успешна.", "success")
            return redirect(url_for("login"))
        return render_template("register.html", registration_enabled=is_registration_enabled())

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            with get_db_connection() as db:
                user = db.execute(
                    """
                    SELECT id, username, password_hash, role, status
                    FROM users WHERE username=?
                    """,
                    (username,),
                ).fetchone()
            if not user or not check_password_hash(user["password_hash"], password):
                flash("Неверный логин или пароль.", "error")
                return redirect(url_for("login"))
            if user["status"] != "active":
                session.clear()
                flash("Ваш аккаунт находится в архиве.", "error")
                return redirect(url_for("login"))
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("feed_newest"))
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("login"))
