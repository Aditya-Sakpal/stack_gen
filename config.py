from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ANTHROPIC_API_KEY: str

    GITHUB_USER1_USERNAME: str
    GITHUB_USER1_TOKEN: str
    GITHUB_USER2_USERNAME: str
    GITHUB_USER2_TOKEN: str

    LINEAR_USER1_USERNAME: str
    LINEAR_USER1_API_KEY: str
    LINEAR_USER2_USERNAME: str
    LINEAR_USER2_API_KEY: str

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# ------------------------------------------------------------------
# Extensible user mappings (built dynamically from env vars)
# ------------------------------------------------------------------
# To add a new user, add their username + token to .env and Settings,
# then add a single entry here. No service code changes needed.

GITHUB_USERS: dict[str, str] = {
    settings.GITHUB_USER1_USERNAME: settings.GITHUB_USER1_TOKEN,
    settings.GITHUB_USER2_USERNAME: settings.GITHUB_USER2_TOKEN,
}

LINEAR_USERS: dict[str, str] = {
    settings.LINEAR_USER1_USERNAME: settings.LINEAR_USER1_API_KEY,
    settings.LINEAR_USER2_USERNAME: settings.LINEAR_USER2_API_KEY,
}
