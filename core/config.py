"""
MCPRecorder — BuildwithAiGiri MVP #6
Settings loaded from environment / .env file.
"""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="MCPRECORDER_",
        extra="ignore",
    )

    cassettes_dir: str = "./cassettes"
    default_port: int = 7375
    match_strategy: str = "exact"  # exact | fuzzy | method-only

    @property
    def cassettes_path(self) -> Path:
        return Path(self.cassettes_dir)


settings = Settings()
