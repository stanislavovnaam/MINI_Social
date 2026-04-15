import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

IS_PRODUCTION = os.getenv("FLASK_ENV", "").lower() == "production"

USERNAME_PATTERN = r"^[a-zA-Z0-9_]{3,32}$"
MAX_POST_CONTENT_LENGTH = 280
MAX_POST_IMAGE_BYTES = 300 * 1024
MAX_IMAGES_PER_POST = 4
MAX_IMAGE_URL_LENGTH = 1024
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
PIXEL_ART_SIZE = 8
MAX_AVATAR_BYTES = 64 * 1024
AVATAR_MIME = "image/png"
TRENDING_LIKE_WEIGHT = 3.0
TRENDING_DECAY_PER_HOUR = 0.25

DEFAULT_DEV_SECRET_KEY = "dev-secret-key-change-me"
DEFAULT_MASTER_USERNAME = "admin"
DEFAULT_MASTER_PASSWORD = "admin12345"


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def build_flask_config() -> dict:
    secret_key = os.getenv("FLASK_SECRET_KEY")
    if IS_PRODUCTION and not secret_key:
        raise RuntimeError("FLASK_SECRET_KEY is required in production")

    return {
        "SECRET_KEY": secret_key or DEFAULT_DEV_SECRET_KEY,
        "DATABASE_PATH": os.getenv("DATABASE_PATH", str(ROOT_DIR / "minisocial.db")),
        "REGISTRATION_ENABLED_DEFAULT": env_bool("REGISTRATION_ENABLED_DEFAULT", True),
        "MASTER_ADMIN_USERNAME": os.getenv("MASTER_ADMIN_USERNAME", DEFAULT_MASTER_USERNAME),
        "MASTER_ADMIN_PASSWORD": os.getenv("MASTER_ADMIN_PASSWORD", DEFAULT_MASTER_PASSWORD),
        "MINISOCIAL_SKIP_AUTO_DEMO_SEED": env_bool("MINISOCIAL_SKIP_AUTO_DEMO_SEED", False),
    }


def validate_production_requirements(app_config: dict) -> None:
    if not IS_PRODUCTION:
        return
    master_username = app_config.get("MASTER_ADMIN_USERNAME")
    master_password = app_config.get("MASTER_ADMIN_PASSWORD")
    if not master_username or not master_password:
        raise RuntimeError("MASTER_ADMIN_USERNAME and MASTER_ADMIN_PASSWORD are required in production")
    if master_username == DEFAULT_MASTER_USERNAME or master_password == DEFAULT_MASTER_PASSWORD:
        raise RuntimeError("Default master credentials are forbidden in production")
