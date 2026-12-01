"""Settings must refuse a weak JWT secret anywhere except local dev and tests."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

BASE = {"database_url": "sqlite:///./t.db", "ml_service_url": "http://ml:8001"}
STRONG = "x" * 48


@pytest.mark.parametrize("env", ["development", "test", "DEVELOPMENT"])
def test_placeholder_secret_allowed_in_dev_and_test(env):
    settings = Settings(_env_file=None, app_env=env, secret_key="super-secret-change-me", **BASE)
    assert settings.secret_key == "super-secret-change-me"


@pytest.mark.parametrize("secret", ["super-secret-change-me", "change-me", "short-but-unique"])
def test_weak_secret_rejected_in_production(secret):
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(_env_file=None, app_env="production", secret_key=secret, **BASE)


def test_strong_secret_accepted_in_production():
    settings = Settings(_env_file=None, app_env="production", secret_key=STRONG, **BASE)
    assert settings.app_env == "production"


def test_boundary_exactly_min_length_is_accepted():
    Settings(_env_file=None, app_env="staging", secret_key="y" * 32, **BASE)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="staging", secret_key="y" * 31, **BASE)
