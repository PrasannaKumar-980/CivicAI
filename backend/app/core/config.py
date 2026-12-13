from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "CivicAI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    API_PREFIX: str = "/api/v1"
    DATABASE_URL: str | None = None
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    GEMINI_API_KEY: SecretStr = SecretStr("")
    GEMINI_MODEL: str = Field(default="gemini-4-neon", min_length=1)
    GEMINI_TIMEOUT_SECONDS: int = Field(default=20, ge=1, le=120)
    AI_CATEGORY_DEPARTMENT_MAPPING: dict[str, str] = Field(
        default_factory=lambda: {
            "Water Supply": "Water Resources Department",
            "Electricity": "Electricity Department",
            "Roads and Infrastructure": "Public Works Department",
            "Sanitation": "Municipal Administration",
            "Public Health": "Public Health Department",
            "Agriculture": "Agriculture Department",
            "Education": "Education Department",
            "Pensions and Welfare": "Pensions and Welfare Department",
            "Public Safety": "Public Safety Department",
            "Other": "General Public Services Department",
        }
    )
    DOCUMENT_STORAGE_PATH: Path = (
        Path(__file__).resolve().parents[2] / "private_documents"
    )
    DOCUMENT_MAX_UPLOAD_SIZE_BYTES: int = Field(
        default=10 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024
    )
    DOCUMENT_SCANNER_COMMAND: str = ""
    DOCUMENT_SCANNER_TIMEOUT_SECONDS: int = Field(default=30, ge=1, le=300)

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        extra="ignore",
    )

    @field_validator("DOCUMENT_STORAGE_PATH", mode="before")
    @classmethod
    def resolve_storage_path(cls, value: Path | str) -> Path:
        value = Path(value)
        if not value.is_absolute():
            return Path(__file__).resolve().parents[2] / value
        return value


settings = Settings()
