from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    supabase_url: str
    supabase_anon_key: str = ""
    supabase_service_role_key: str
    supabase_jwt_secret: str = ""  # Legacy HS256; leave empty to use JWKS (ECC P-256)
    emergent_llm_key: str = ""
    e2b_api_key: str = ""
    github_oauth_client_id: str = ""
    github_oauth_client_secret: str = ""
    frontend_origin: str = "http://localhost:3000"
    build_timeout_seconds: int = 300
    max_debug_iterations: int = 3
    max_builds_per_user_per_day: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()
