"""WSGI para servidores de produção (gunicorn, waitress etc.)."""

from app import create_app

app = create_app()
