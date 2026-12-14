import os
import sys
from .base import *  # noqa: F401, F403

DEBUG = True

# Tests use SQLite for speed unless USE_SQLITE=False is set explicitly (then they run on PostgreSQL).
_use_sqlite = os.environ.get("USE_SQLITE")
if (_use_sqlite or "").lower() == "true" or ("pytest" in sys.modules and _use_sqlite is None):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# Use in-memory Channels layer during pytest runs so tests don't require live Redis
if "pytest" in sys.modules or os.environ.get("USE_INMEMORY_CHANNELS", "False").lower() == "true":
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }

EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
