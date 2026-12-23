"""Entry point used by gunicorn inside the container."""
from app import app, init_db

init_db()

__all__ = ["app"]
