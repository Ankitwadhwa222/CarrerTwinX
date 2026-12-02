import os
from urllib.parse import urlsplit


DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


def get_cors_origins() -> list[str]:
    configured = os.environ.get("CAREERTWIN_CORS_ORIGINS")
    origins = configured.split(",") if configured is not None else DEFAULT_CORS_ORIGINS
    normalized = [origin.strip().rstrip("/") for origin in origins if origin.strip()]
    if not normalized:
        raise RuntimeError(
            "CAREERTWIN_CORS_ORIGINS must contain at least one allowed origin."
        )
    return normalized


def get_session_cookie_settings() -> tuple[bool, str]:
    same_site = os.environ.get("CAREERTWIN_COOKIE_SAMESITE", "lax").strip().lower()
    if same_site not in {"lax", "strict", "none"}:
        raise RuntimeError(
            "CAREERTWIN_COOKIE_SAMESITE must be 'lax', 'strict', or 'none'."
        )

    secure_value = os.environ.get("CAREERTWIN_COOKIE_SECURE")
    if secure_value is None:
        frontend_url = urlsplit(
            os.environ.get("FRONTEND_URL", "http://localhost:5173")
        )
        secure = not (
            frontend_url.scheme == "http"
            and frontend_url.hostname in {"localhost", "127.0.0.1", "::1"}
        )
    elif secure_value.strip().lower() in {"true", "1", "yes"}:
        secure = True
    elif secure_value.strip().lower() in {"false", "0", "no"}:
        secure = False
    else:
        raise RuntimeError("CAREERTWIN_COOKIE_SECURE must be a boolean value.")

    if same_site == "none" and not secure:
        raise RuntimeError(
            "CAREERTWIN_COOKIE_SECURE must be true when SameSite=None is used."
        )
    return secure, same_site
