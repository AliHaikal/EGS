from .base import *  # noqa: F401, F403

DEBUG = False

# Refuse to start in production with a missing or default secret key.
if SECRET_KEY in ("", DEV_FALLBACK_SECRET_KEY) or SECRET_KEY.startswith("change-me"):  # noqa: F405
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("Set a strong SECRET_KEY in the environment for production.")

# NFR 3.1: HTTPS / TLS enforcement in production
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Plain-HTTP probes from inside the Docker network (health checks) must not be redirected.
SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]

# Admin / form POSTs over HTTPS need the public origin, e.g. https://egs.example.com
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]  # noqa: F405
