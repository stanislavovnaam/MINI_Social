from flask import flash, jsonify, redirect, request, session, url_for
from urllib.parse import urlparse
from werkzeug.utils import secure_filename

from ..auth import current_user_can_manage_post, login_required
from ..config import (
    ALLOWED_IMAGE_MIME_TYPES,
    MAX_IMAGE_URL_LENGTH,
    MAX_IMAGES_PER_POST,
    MAX_POST_CONTENT_LENGTH,
    MAX_POST_IMAGE_BYTES,
)
from ..db import get_db_connection
from ..services.feed import toggle_post_like

MAX_COMMENT_CONTENT_LENGTH = 280


def _read_file_with_limit(file_storage, max_bytes: int) -> bytes | None:
    data = file_storage.read(max_bytes + 1)
    if len(data) > max_bytes:
        return None
    return data


def register_routes(app):
    @app.post("/create-post")
    @login_required
    def create_post():
        content = request.form.get("content", "").strip()
        if not content or len(content) > MAX_POST_CONTENT_LENGTH:
            flash("Недопустимая длина текста поста.", "error")
            return redirect(url_for("feed_newest"))

        user_id = session["user_id"]
        username = session.get("username")
        gallery_items = []
        try:
            gallery_count = int(request.form.get("gallery_count", "0"))
        except ValueError:
            gallery_count = 0
        gallery_count = max(0, min(MAX_IMAGES_PER_POST, gallery_count))

        for i in range(gallery_count):
            kind = request.form.get(f"gallery_slot_{i}_kind", "").strip()
            if kind == "url":
                image_url = request.form.get(f"gallery_url_{i}", "").strip()
                parsed = urlparse(image_url)
                if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                    flash("Ссылка на изображение должна начинаться с http/https.", "error")
                    return redirect(url_for("feed_newest"))
                if len(image_url) > MAX_IMAGE_URL_LENGTH:
                    flash("Ссылка на изображение слишком длинная.", "error")
                    return redirect(url_for("feed_newest"))
                gallery_items.append((i, None, None, image_url))
            elif kind == "file":
                file = request.files.get(f"gallery_file_{i}")
                if not file or not file.filename:
                    flash("Некорректное вложение в галерее.", "error")
                    return redirect(url_for("feed_newest"))
                _ = secure_filename(file.filename)
                if file.mimetype not in ALLOWED_IMAGE_MIME_TYPES:
                    flash("Неподдерживаемый формат изображения.", "error")
                    return redirect(url_for("feed_newest"))
                data = _read_file_with_limit(file, MAX_POST_IMAGE_BYTES)
                if data is None:
                    flash("Файл изображения слишком большой.", "error")
                    return redirect(url_for("feed_newest"))
                gallery_items.append((i, data, file.mimetype, None))
            else:
                flash("Некорректный тип элемента галереи.", "error")
                return redirect(url_for("feed_newest"))

        with get_db_connection() as db:
            cur = db.execute(
                """
                INSERT INTO posts (content, author_id, author_name_snapshot, author_state)
                VALUES (?, ?, ?, 'active')
                """,
                (content, user_id, username),
            )
            post_id = cur.lastrowid
            for pos, blob, mime, url in gallery_items:
                db.execute(
                    """
                    INSERT INTO post_images (post_id, position, image_blob, image_mime, image_url)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (post_id, pos, blob, mime, url),
                )
            db.commit()
        flash("Пост опубликован.", "success")
        return redirect(url_for("feed_newest"))

    @app.post("/delete-post/<int:post_id>")
    @login_required
    def delete_post(post_id: int):
        with get_db_connection() as db:
            post = db.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
            if not post:
                flash("Пост не найден.", "error")
                return redirect(url_for("feed_newest"))
            if not current_user_can_manage_post(post):
                flash("Доступ запрещен.", "error")
                return redirect(url_for("feed_newest"))
            db.execute("DELETE FROM posts WHERE id=?", (post_id,))
            db.commit()
        flash("Пост удален.", "success")
        return redirect(url_for("feed_newest"))

    @app.post("/like-post/<int:post_id>")
    @login_required
    def like_post(post_id: int):
        _, likes = toggle_post_like(post_id, session["user_id"])
        if likes < 0:
            flash("Пост не найден.", "error")
        return redirect(request.referrer or url_for("feed_newest"))

    @app.post("/api/posts/<int:post_id>/like")
    @login_required
    def api_like_post(post_id: int):
        liked, likes = toggle_post_like(post_id, session["user_id"])
        if likes < 0:
            return jsonify({"ok": False}), 404
        return jsonify({"ok": True, "likes": likes, "liked": liked})

    @app.post("/comment-post/<int:post_id>")
    @login_required
    def comment_post(post_id: int):
        content = request.form.get("content", "").strip()
        if not content or len(content) > MAX_COMMENT_CONTENT_LENGTH:
            flash("Недопустимая длина комментария.", "error")
            return redirect(request.referrer or url_for("feed_newest"))

        user_id = session["user_id"]
        username = session.get("username")
        with get_db_connection() as db:
            post = db.execute("SELECT id FROM posts WHERE id=?", (post_id,)).fetchone()
            if not post:
                flash("Пост не найден.", "error")
                return redirect(url_for("feed_newest"))
            db.execute(
                """
                INSERT INTO post_comments (post_id, user_id, author_name_snapshot, content)
                VALUES (?, ?, ?, ?)
                """,
                (post_id, user_id, username, content),
            )
            db.commit()
        return redirect(request.referrer or url_for("feed_newest"))
