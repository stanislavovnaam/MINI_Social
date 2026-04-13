import os
import sys

try:
    from minisocial import create_app
except ModuleNotFoundError as exc:
    if exc.name in {"flask", "dotenv", "werkzeug"}:
        print(
            "Missing Python dependencies. Run:\n"
            "  python -m pip install -r requirements.txt",
            file=sys.stderr,
        )
    raise


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


app = create_app()


if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_RUN_PORT", "5000"))
    debug = _env_bool("FLASK_DEBUG", True)
    app.run(host=host, port=port, debug=debug)
