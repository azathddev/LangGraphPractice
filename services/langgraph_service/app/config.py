from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8080, alias="APP_PORT")

    llm_model_analysis: str = Field(alias="LLM_MODEL_ANALYSIS")
    llm_model_recipes: str = Field(alias="LLM_MODEL_RECIPES")
    llm_model_supplement: str = Field(alias="LLM_MODEL_SUPPLEMENT")
    llm_api_key: str = Field(alias="LLM_API_KEY")
    llm_base_url: str = Field(alias="LLM_BASE_URL")
    llm_request_timeout_seconds: float = Field(default=45.0, alias="LLM_REQUEST_TIMEOUT_SECONDS")

    recipe_api_base_url: str = Field(default="", alias="RECIPE_API_BASE_URL")
    django_base_url: str = Field(alias="DJANGO_BASE_URL")

    sparse_min_recipes: int = Field(default=3, alias="SPARSE_MIN_RECIPES")
    sparse_relevance_threshold: float = Field(default=0.65, alias="SPARSE_RELEVANCE_THRESHOLD")


@lru_cache
def get_settings() -> Settings:
    return Settings()
