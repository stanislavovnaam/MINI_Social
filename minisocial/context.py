from flask import session

from .config import MAX_IMAGES_PER_POST, MAX_POST_CONTENT_LENGTH
from .db import get_db_connection


def register_context_processors(app):
    @app.context_processor
    def inject_globals():
        user = None
        uid = session.get("user_id")
        if uid:
            with get_db_connection() as db:
                user = db.execute(
                    "SELECT id, username, role, status, avatar_blob FROM users WHERE id=?",
                    (uid,),
                ).fetchone()
        return {
            "max_post_content_length": MAX_POST_CONTENT_LENGTH,
            "max_images_per_post": MAX_IMAGES_PER_POST,
            "current_user": user,
        }
