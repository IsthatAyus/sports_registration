"""Entry point for the online version."""
from app import create_app

application = create_app(online=True)
