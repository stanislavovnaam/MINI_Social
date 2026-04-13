from pathlib import Path

from flask import Flask

from .config import MAX_IMAGES_PER_POST, build_flask_config, validate_production_requirements
from .context import register_context_processors
from .db import init_db
from .routes import register_all_routes


def create_app() -> Flask:
    root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(root / "templates"),
        static_folder=str(root / "static"),
    )
    app.config.update(build_flask_config())
    app.config["MAX_IMAGES_PER_POST"] = MAX_IMAGES_PER_POST
    validate_production_requirements(app.config)

    register_context_processors(app)
    register_all_routes(app)

    with app.app_context():
        init_db()
        if not app.config.get("MINISOCIAL_SKIP_AUTO_DEMO_SEED"):
            try:
                from seed_demo import run_demo_seed

                run_demo_seed(auto=True)
            except Exception:
                pass
    return app
