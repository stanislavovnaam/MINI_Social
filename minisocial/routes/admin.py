import re
import sqlite3

from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from ..auth import admin_or_master_required, count_master_accounts, master_required
from ..config import USERNAME_PATTERN
from ..db import get_db_connection


def _can_manage(actor_role: str, target) -> bool:
    if target["role"] == "master":
        return False
    if actor_role == "admin":
        return target["role"] == "user"
    return actor_role == "master"


def _prevent_last_master_change(conn, user) -> bool:
    return user["role"] == "master" and count_master_accounts(conn) <= 1


def register_routes(app):
    @app.get("/admin")
    @admin_or_master_required
    def admin():
        with get_db_connection() as db:
            users = db.execute(
                """
                SELECT id, username, role, status, created_at
                FROM users
                ORDER BY CASE role WHEN 'master' THEN 0 WHEN 'admin' THEN 1 ELSE 2 END, username
                """
            ).fetchall()
            reg = db.execute(
                "SELECT value FROM app_settings WHERE key='registration_enabled'"
            ).fetchone()
        return render_template(
            "admin.html",
            users=users,
            registration_enabled=(reg is None or reg["value"] == "1"),
            can_manage_master_controls=(session.get("role") == "master"),
        )

    @app.post("/admin/toggle-registration")
    @master_required
    def toggle_registration():
        action = request.form.get("action")
        if action not in {"on", "off"}:
            flash("Некорректное значение переключателя регистрации.", "error")
            return redirect(url_for("admin"))
        value = "1" if action == "on" else "0"
        with get_db_connection() as db:
            db.execute(
                """
                INSERT INTO app_settings (key, value) VALUES ('registration_enabled', ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value
                """,
                (value,),
            )
            db.commit()
        return redirect(url_for("admin"))

    @app.post("/admin/create-user")
    @master_required
    def create_user():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")
        if role not in {"user", "admin"} or not re.match(USERNAME_PATTERN, username) or len(password) < 8:
            flash("Неверные данные пользователя.", "error")
            return redirect(url_for("admin"))
        try:
            with get_db_connection() as db:
                db.execute(
                    "INSERT INTO users (username, password_hash, role, status) VALUES (?, ?, ?, 'active')",
                    (username, generate_password_hash(password), role),
                )
                db.commit()
        except sqlite3.IntegrityError:
            flash("Пользователь с таким логином уже существует.", "error")
            return redirect(url_for("admin"))
        return redirect(url_for("admin"))

    @app.post("/admin/users/<int:user_id>/archive")
    @admin_or_master_required
    def archive_user(user_id: int):
        actor_id = session["user_id"]
        actor_role = session["role"]
        with get_db_connection() as db:
            user = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
            if not user or user["id"] == actor_id or not _can_manage(actor_role, user):
                flash("Операция запрещена.", "error")
                return redirect(url_for("admin"))
            if _prevent_last_master_change(db, user):
                flash("Нельзя архивировать последний аккаунт master.", "error")
                return redirect(url_for("admin"))
            if user["status"] != "active":
                flash("Пользователь уже в архиве.", "error")
                return redirect(url_for("admin"))
            db.execute("UPDATE users SET status='archived' WHERE id=?", (user_id,))
            db.execute(
                """
                UPDATE posts
                SET content_backup = COALESCE(content_backup, content),
                    content='[post from archived user]',
                    author_state='archived'
                WHERE author_id=?
                """,
                (user_id,),
            )
            db.commit()
        return redirect(url_for("admin"))

    @app.post("/admin/users/<int:user_id>/restore")
    @admin_or_master_required
    def restore_user(user_id: int):
        actor_role = session["role"]
        with get_db_connection() as db:
            user = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
            if not user or not _can_manage(actor_role, user):
                flash("Операция запрещена.", "error")
                return redirect(url_for("admin"))
            if user["status"] != "archived":
                flash("Пользователь уже активен.", "error")
                return redirect(url_for("admin"))
            db.execute("UPDATE users SET status='active' WHERE id=?", (user_id,))
            db.execute(
                """
                UPDATE posts
                SET content = COALESCE(content_backup, content),
                    content_backup = NULL,
                    author_state='active'
                WHERE author_id=? AND author_state='archived'
                """,
                (user_id,),
            )
            db.commit()
        return redirect(url_for("admin"))

    @app.post("/admin/users/<int:user_id>/delete")
    @admin_or_master_required
    def delete_user(user_id: int):
        if session.get("role") != "master":
            flash("Удалять пользователей может только master.", "error")
            return redirect(url_for("admin"))
        actor_id = session["user_id"]
        with get_db_connection() as db:
            user = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
            if not user or user["id"] == actor_id or user["role"] == "master":
                flash("Операция запрещена.", "error")
                return redirect(url_for("admin"))
            db.execute(
                """
                UPDATE posts
                SET author_id=NULL,
                    author_name_snapshot='user deleted',
                    content='[post from deleted user]',
                    author_state='deleted'
                WHERE author_id=?
                """,
                (user_id,),
            )
            db.execute("DELETE FROM users WHERE id=?", (user_id,))
            db.commit()
        return redirect(url_for("admin"))
