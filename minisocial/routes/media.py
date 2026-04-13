from flask import Response, abort, redirect, request, session, url_for

from ..auth import login_required
from ..config import ALLOWED_IMAGE_MIME_TYPES, AVATAR_MIME, MAX_AVATAR_BYTES, PIXEL_ART_SIZE
from ..db import get_db_connection, validate_png_dimensions


def register_routes(app):
    @app.get("/user-avatar/<int:user_id>")
    def user_avatar(user_id: int):
        with get_db_connection() as db:
            row = db.execute(
                """
                SELECT avatar_blob, avatar_mime, status
                FROM users
                WHERE id=?
                """,
                (user_id,),
            ).fetchone()
        if not row or row["status"] != "active" or row["avatar_mime"] != AVATAR_MIME or not row["avatar_blob"]:
            abort(404)
        return Response(
            row["avatar_blob"],
            mimetype=AVATAR_MIME,
            headers={"Cache-Control": "private, no-cache"},
        )

    @app.post("/profile/avatar")
    @login_required
    def upload_avatar():
        avatar = request.files.get("avatar")
        if not avatar or avatar.mimetype != AVATAR_MIME:
            return redirect(url_for("feed_newest"))
        data = avatar.read(MAX_AVATAR_BYTES + 1)
        if len(data) > MAX_AVATAR_BYTES:
            return redirect(url_for("feed_newest"))
        if not validate_png_dimensions(data, PIXEL_ART_SIZE, PIXEL_ART_SIZE):
            return redirect(url_for("feed_newest"))
        with get_db_connection() as db:
            db.execute(
                "UPDATE users SET avatar_blob=?, avatar_mime=? WHERE id=?",
                (data, AVATAR_MIME, session["user_id"]),
            )
            db.commit()
        return redirect(url_for("feed_newest"))

    @app.get("/post-image/<int:post_id>/<int:slot>")
    def post_image(post_id: int, slot: int):
        if slot < 0 or slot >= app.config.get("MAX_IMAGES_PER_POST", 4):
            abort(404)
        with get_db_connection() as db:
            row = db.execute(
                """
                SELECT pi.image_blob, pi.image_mime, p.author_state
                FROM post_images pi
                JOIN posts p ON p.id = pi.post_id
                WHERE pi.post_id=? AND pi.position=?
                """,
                (post_id, slot),
            ).fetchone()
        if (
            not row
            or row["author_state"] != "active"
            or not row["image_blob"]
            or row["image_mime"] not in ALLOWED_IMAGE_MIME_TYPES
        ):
            abort(404)
        return Response(
            row["image_blob"],
            mimetype=row["image_mime"],
            headers={"Cache-Control": "public, max-age=3600"},
        )
