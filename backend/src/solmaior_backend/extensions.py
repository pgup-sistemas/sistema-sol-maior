"""Flask extensions initialization."""

from __future__ import annotations

try:  # pragma: no cover - optional dependency shim
    from flask_caching import Cache, SimpleCache  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class Cache:  # type: ignore
        def init_app(self, app, *_, **__):
            return None

    class SimpleCache:  # type: ignore
        pass


try:  # pragma: no cover
    from flask_compress import Compress  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class Compress:  # type: ignore
        def init_app(self, app, *_, **__):
            return None


try:  # pragma: no cover
    from flask_cors import CORS  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class CORS:  # type: ignore
        def init_app(self, app, *_, **__):
            return None


try:  # pragma: no cover
    from flask_limiter import Limiter  # type: ignore
    from flask_limiter.util import get_remote_address  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    def get_remote_address():  # type: ignore
        return "0.0.0.0"

    class Limiter:  # type: ignore
        def __init__(self, *_, **__):
            pass

        def init_app(self, app, *_, **__):
            return None


try:  # pragma: no cover
    from flask_sqlalchemy import SQLAlchemy
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("SQLAlchemy é obrigatório para o backend") from exc

try:  # pragma: no cover
    from flask_login import LoginManager  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class LoginManager:  # type: ignore
        def __init__(self, *_, **__):
            pass

        def init_app(self, app, *_, **__):
            return None

try:  # pragma: no cover
    from flask_migrate import Migrate  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class Migrate:  # type: ignore
        def init_app(self, app, *_, **__):
            return None

try:  # pragma: no cover
    from flask_wtf.csrf import CSRFProtect  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    class CSRFProtect:  # type: ignore
        def init_app(self, app, *_, **__):
            return None

from solmaior_backend.db.base import Base

cache = Cache()
compress = Compress()
cors = CORS()
csrf = CSRFProtect()
db = SQLAlchemy(model_class=Base, session_options={"expire_on_commit": False})
limiter = Limiter(key_func=get_remote_address)
login_manager = LoginManager()
migrate = Migrate()

__all__ = ["cache", "compress", "cors", "csrf", "db", "limiter", "login_manager", "migrate"]
