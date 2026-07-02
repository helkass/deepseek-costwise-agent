"""
WSGI entry point for gunicorn.
Usage: gunicorn wsgi:app
"""
from .main import create_app
from .client import setup_logging

setup_logging()
app = create_app()
