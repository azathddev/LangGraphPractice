import pytest
from pydantic import ValidationError

from app.config import Settings


def test_settings_fail_without_required_env(monkeypatch):
    keys = [
        "LLM_MODEL_ANALYSIS",
        "LLM_MODEL_RECIPES",
        "LLM_MODEL_SUPPLEMENT",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "DJANGO_BASE_URL",
    ]
    for key in keys:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValidationError):
        Settings()
