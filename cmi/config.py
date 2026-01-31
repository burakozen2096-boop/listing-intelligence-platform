"""Configuration management for the Listing Intelligence Platform."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="CMI_",
        case_sensitive=False,
    )

    # Database settings
    postgres_user: str = Field(default="cmi", alias="POSTGRES_USER")
    postgres_password: str = Field(default="cmi_dev_password", alias="POSTGRES_PASSWORD")
    postgres_db: str = Field(default="cmi", alias="POSTGRES_DB")
    postgres_host: str = Field(default="127.0.0.1", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5433, alias="POSTGRES_PORT")

    # Application settings
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="text")
    debug: bool = Field(default=False)

    # Ingestion settings
    request_timeout: int = Field(default=30)
    request_delay: float = Field(default=2.0)
    max_retries: int = Field(default=3)

    @property
    def database_url(self) -> str:
        """Construct database URL from components."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def project_root(self) -> Path:
        """Return the project root directory."""
        return Path(__file__).parent.parent

    @property
    def migrations_dir(self) -> Path:
        """Return the migrations directory."""
        return self.project_root / "cmi" / "db" / "migrations"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings
