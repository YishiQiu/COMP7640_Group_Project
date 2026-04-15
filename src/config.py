import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


def load_env_file():
    """Load simple KEY=VALUE pairs from the project .env file."""
    values = {}

    if not ENV_FILE.exists():
        return values

    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("'").strip('"')

    return values


ENV_VALUES = load_env_file()


def get_setting(key, default):
    value = os.getenv(key, ENV_VALUES.get(key, default))
    if value is None:
        return default
    if isinstance(value, str) and value.strip() == "":
        return default
    return value


DB_CONFIG = {
    "host": get_setting("DB_HOST", "127.0.0.1"),
    "port": int(get_setting("DB_PORT", "3306")),
    "user": get_setting("DB_USER", "root"),
    "password": get_setting("DB_PASSWORD", "your_password_here"),
    "database": get_setting("DB_NAME", "comp7640_marketplace"),
    "charset": get_setting("DB_CHARSET", "utf8mb4"),
}
