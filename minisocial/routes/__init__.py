from .admin import register_routes as register_admin_routes
from .auth import register_routes as register_auth_routes
from .feed import register_routes as register_feed_routes
from .media import register_routes as register_media_routes
from .posts import register_routes as register_posts_routes


def register_all_routes(app):
    register_feed_routes(app)
    register_auth_routes(app)
    register_posts_routes(app)
    register_media_routes(app)
    register_admin_routes(app)
