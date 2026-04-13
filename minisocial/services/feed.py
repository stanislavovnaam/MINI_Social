from flask import session

from ..config import TRENDING_DECAY_PER_HOUR, TRENDING_LIKE_WEIGHT
from ..db import get_db_connection


def attach_post_galleries(posts: list[dict]) -> None:
    if not posts:
        return
    ids = [p["id"] for p in posts]
    placeholders = ",".join(["?"] * len(ids))
    with get_db_connection() as db:
        rows = db.execute(
            f"""
            SELECT post_id, position, image_url, image_mime, image_blob
            FROM post_images
            WHERE post_id IN ({placeholders})
            ORDER BY post_id, position
            """,
            ids,
        ).fetchall()
    by_post = {pid: [] for pid in ids}
    for row in rows:
        by_post[row["post_id"]].append(
            {
                "position": row["position"],
                "has_blob": row["image_blob"] is not None,
                "image_url": row["image_url"],
                "image_mime": row["image_mime"],
            }
        )
    for post in posts:
        post["gallery"] = by_post.get(post["id"], [])


def attach_post_comments(posts: list[dict]) -> None:
    if not posts:
        return
    ids = [p["id"] for p in posts]
    placeholders = ",".join(["?"] * len(ids))
    with get_db_connection() as db:
        rows = db.execute(
            f"""
            SELECT
                pc.post_id,
                pc.id,
                pc.content,
                pc.created_at,
                COALESCE(u.username, pc.author_name_snapshot, 'unknown user') AS author_username
            FROM post_comments pc
            LEFT JOIN users u ON u.id = pc.user_id
            WHERE pc.post_id IN ({placeholders})
            ORDER BY pc.created_at ASC, pc.id ASC
            """,
            ids,
        ).fetchall()
    by_post = {pid: [] for pid in ids}
    for row in rows:
        by_post[row["post_id"]].append(
            {
                "id": row["id"],
                "content": row["content"],
                "created_at": row["created_at"],
                "author_username": row["author_username"],
            }
        )
    for post in posts:
        post["comments"] = by_post.get(post["id"], [])


def fetch_posts(feed_type: str = "newest") -> list[dict]:
    uid = session.get("user_id")
    like_join = "0 AS liked_by_current_user"
    params = []
    if uid:
        like_join = "CASE WHEN user_likes.id IS NULL THEN 0 ELSE 1 END AS liked_by_current_user"
        params = [uid]
    base = f"""
        SELECT
            posts.*,
            users.username AS author_username,
            CASE WHEN users.avatar_blob IS NULL THEN 0 ELSE 1 END AS author_has_avatar,
            {like_join}
        FROM posts
        LEFT JOIN users ON users.id = posts.author_id
        LEFT JOIN post_likes AS user_likes
            ON user_likes.post_id = posts.id
            {"AND user_likes.user_id = ?" if uid else "AND 1=0"}
    """

    if feed_type == "trending":
        query = f"""
            SELECT feed_data.*,
                ROUND(
                    feed_data.likes * {TRENDING_LIKE_WEIGHT}
                    - ((julianday('now') - julianday(feed_data.created_at)) * 24 * {TRENDING_DECAY_PER_HOUR}),
                2) AS trending_score
            FROM ({base}) AS feed_data
            ORDER BY trending_score DESC, created_at DESC, id DESC
        """
    else:
        query = f"""
            SELECT feed_data.*, NULL AS trending_score
            FROM ({base}) AS feed_data
            ORDER BY created_at DESC, id DESC
        """
    with get_db_connection() as db:
        rows = db.execute(query, params).fetchall()
    posts = [dict(r) for r in rows]
    attach_post_galleries(posts)
    attach_post_comments(posts)
    return posts


def toggle_post_like(post_id: int, user_id: int) -> tuple[bool, int]:
    with get_db_connection() as db:
        row = db.execute("SELECT id FROM posts WHERE id=?", (post_id,)).fetchone()
        if not row:
            return False, -1
        existing = db.execute(
            "SELECT id FROM post_likes WHERE post_id=? AND user_id=?", (post_id, user_id)
        ).fetchone()
        if existing:
            db.execute("DELETE FROM post_likes WHERE id=?", (existing["id"],))
            db.execute("UPDATE posts SET likes = MAX(0, likes - 1) WHERE id=?", (post_id,))
            liked = False
        else:
            db.execute(
                "INSERT INTO post_likes (post_id, user_id) VALUES (?, ?)", (post_id, user_id)
            )
            db.execute("UPDATE posts SET likes = likes + 1 WHERE id=?", (post_id,))
            liked = True
        count = db.execute("SELECT likes FROM posts WHERE id=?", (post_id,)).fetchone()["likes"]
        db.commit()
    return liked, int(count)
