from functools import wraps

from flask import flash, redirect, session, url_for

from .db import get_db_connection


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            flash("Сначала войдите в аккаунт.", "error")
            return redirect(url_for("login"))
        with get_db_connection() as db:
            user = db.execute(
                "SELECT id, username, role, status FROM users WHERE id=?",
                (user_id,),
            ).fetchone()
        if not user:
            session.clear()
            flash("Сессия больше не действительна.", "error")
            return redirect(url_for("login"))
        if user["status"] != "active":
            session.clear()
            flash("Ваш аккаунт находится в архиве.", "error")
            return redirect(url_for("login"))
        session["username"] = user["username"]
        session["role"] = user["role"]
        return view(*args, **kwargs)

    return wrapped


def admin_or_master_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") not in {"admin", "master"}:
            flash("Доступ запрещен.", "error")
            return redirect(url_for("feed_newest"))
        return view(*args, **kwargs)

    return wrapped


def master_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") != "master":
            flash("Требуются права master.", "error")
            return redirect(url_for("admin"))
        return view(*args, **kwargs)

    return wrapped


def current_user_can_manage_post(post) -> bool:
    current_role = session.get("role")
    current_user_id = session.get("user_id")
    if not current_user_id:
        return False
    if current_role in {"admin", "master"}:
        return True
    return post["author_id"] == current_user_id


def count_master_accounts(conn=None) -> int:
    if conn is not None:
        row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role='master'").fetchone()
        return int(row["c"])
    with get_db_connection() as db:
        row = db.execute("SELECT COUNT(*) AS c FROM users WHERE role='master'").fetchone()
    return int(row["c"])
