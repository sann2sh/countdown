import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
EVENTS_FILE = BASE_DIR / "events.json"
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"

# Bcrypt hash for /manage admin login (set via COUNTDOWN_PASSWORD_HASH env var)
PASSWORD_HASH = os.environ.get("COUNTDOWN_PASSWORD_HASH", "")

SESSION_COOKIE_NAME = "countdown_session"


def get_session_secret() -> bytes:
    """Return a persistent secret key for signing session cookies."""
    env_secret = os.environ.get("SESSION_SECRET")
    if env_secret:
        return env_secret.encode("utf-8")

    secret_file = BASE_DIR / ".session_secret"
    if secret_file.exists():
        secret = secret_file.read_text(encoding="utf-8").strip()
        if secret:
            return secret.encode("utf-8")

    secret = secrets.token_hex(32)
    try:
        secret_file.write_text(secret, encoding="utf-8")
        os.chmod(secret_file, 0o600)
    except OSError:
        pass
    return secret.encode("utf-8")

