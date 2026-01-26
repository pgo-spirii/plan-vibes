"""Configuration management with environment-based settings."""

import os
from typing import Literal

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Environment
    env: Literal["development", "production"] = Field(
        default="development",
        description="Runtime environment"
    )

    # Database (PostgreSQL for local, Firestore for production)
    database_url: str = Field(
        default="postgresql://crawler:crawler@localhost:5432/bolig_crawler",
        description="PostgreSQL connection string for local development"
    )

    # MinIO settings (local S3-compatible storage)
    minio_endpoint: str = Field(default="localhost:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin")
    minio_bucket: str = Field(default="property-images")
    minio_secure: bool = Field(default=False)

    # GCP settings (production)
    gcp_project_id: str = Field(default="")
    gcs_bucket: str = Field(default="")

    # Crawler settings
    rate_limit_per_domain: float = Field(
        default=1.0,
        description="Requests per second per domain"
    )
    concurrent_requests: int = Field(default=8)
    download_delay: float = Field(default=1.0)

    # Classifier settings
    floorplan_confidence_threshold_high: float = Field(
        default=0.7,
        description="Above this, trust FloorplanValidator alone"
    )
    floorplan_confidence_threshold_low: float = Field(
        default=0.3,
        description="Below this, classify as not a floor plan"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    @property
    def storage_backend(self) -> Literal["minio", "gcs"]:
        """Determine storage backend based on environment."""
        return "minio" if self.env == "development" else "gcs"

    @property
    def database_backend(self) -> Literal["postgres", "firestore"]:
        """Determine database backend based on environment."""
        return "postgres" if self.env == "development" else "firestore"


# Global settings instance
settings = Settings()
