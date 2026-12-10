"""Vercel entrypoint.

Vercel detects a FastAPI `app` in main.py / app/main.py relative to the service
root (backend/). The application lives one level deeper in backend/app/main.py,
so this re-exports it. The `app` package resolves because uvicorn and Vercel both
run with backend/ on sys.path.

Locally, keep running `uvicorn app.main:app`.
"""

from app.main import app

__all__ = ["app"]
