"""Test bootstrap: app.core.config builds Settings() at import time, so the
required variables must exist before any test imports the app. Also puts this
directory on sys.path so `import app` works when pytest runs from server/."""

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("ML_SERVICE_URL", "http://localhost:8001")
