"""Configuration settings for Google Places Scraper."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from places_scraper.core.models import SearchPoint


# Load environment variables
load_dotenv()


class ApiConfig(BaseModel):
    """API configuration."""

    version: Literal["classic", "v1"] = Field(
        default="classic",
        description="API version to use: 'classic' or 'v1'",
    )


class SearchConfig(BaseModel):
    """Search configuration."""

    radius: int = Field(
        default=1500,
        ge=1,
        le=50000,
        description="Search radius in meters",
    )
    max_places: int = Field(
        default=200,
        ge=1,
        description="Maximum number of places to retrieve",
    )
    default_query: str = Field(
        default="",
        description="Default text search query",
    )
    default_types: list[str] = Field(
        default_factory=lambda: ["cafe"],
        description="Default place types to search for",
    )


class RateLimitsConfig(BaseModel):
    """Rate limiting configuration."""

    delay_between_searches: float = Field(
        default=0.5,
        ge=0,
        description="Delay in seconds between search requests",
    )
    delay_between_details: float = Field(
        default=0.2,
        ge=0,
        description="Delay in seconds between detail requests",
    )


class ExportConfig(BaseModel):
    """Export configuration."""

    directory: str = Field(
        default="output",
        description="Directory to save exported files",
    )
    formats: list[Literal["csv", "json"]] = Field(
        default_factory=lambda: ["csv", "json"],
        description="Export formats",
    )
    deduplicate: bool = Field(
        default=True,
        description="Whether to deduplicate results before export",
    )
    include_timestamp: bool = Field(
        default=True,
        description="Whether to include timestamp in filenames",
    )


class Config(BaseModel):
    """Main configuration object."""

    name: str = Field(
        default="Google Places Scraper",
        description="Name of this configuration",
    )
    api: ApiConfig = Field(default_factory=ApiConfig)
    search: SearchConfig = Field(default_factory=SearchConfig)
    rate_limits: RateLimitsConfig = Field(default_factory=RateLimitsConfig)
    export: ExportConfig = Field(default_factory=ExportConfig)

    @classmethod
    def from_env(cls) -> Config:
        """Create configuration from environment variables."""
        return cls(
            api=ApiConfig(
                version="v1"
                if os.getenv("USE_NEW_API", "false").lower() == "true"
                else "classic",
            ),
            search=SearchConfig(
                radius=int(os.getenv("SEARCH_RADIUS", "1500")),
                max_places=int(os.getenv("MAX_PLACES_PER_TYPE", "200")),
            ),
            rate_limits=RateLimitsConfig(
                delay_between_searches=float(
                    os.getenv("DELAY_BETWEEN_SEARCHES", "0.5")
                ),
                delay_between_details=float(os.getenv("DELAY_BETWEEN_DETAILS", "0.2")),
            ),
            export=ExportConfig(
                directory=os.getenv("EXPORT_DIRECTORY", "output"),
                deduplicate=os.getenv("SKIP_DUPLICATES", "true").lower() == "true",
            ),
        )


class ScrapeConfig(BaseModel):
    """Configuration for a single scrape operation."""

    search_points: list[SearchPoint] = Field(
        default_factory=list,
        description="List of search points with coordinates",
    )
    query: str = Field(
        default="",
        description="Text search query",
    )
    place_types: list[str] = Field(
        default_factory=lambda: ["cafe"],
        description="Place types to search for",
    )
    radius: int = Field(
        default=1500,
        ge=1,
        le=50000,
        description="Search radius in meters",
    )
    max_places: int = Field(
        default=200,
        ge=1,
        description="Maximum number of places to retrieve",
    )
    search_location: str = Field(
        default="",
        description="Human-readable location name for metadata",
    )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScrapeConfig:
        """Create ScrapeConfig from a dictionary."""
        # Convert locations to SearchPoint objects
        search_points = []
        for loc in data.get("locations", []):
            search_points.append(
                SearchPoint(
                    name=loc.get("name", ""),
                    lat=loc["lat"],
                    lng=loc["lng"],
                )
            )

        search_data = data.get("search", {})

        return cls(
            search_points=search_points,
            query=search_data.get("query", ""),
            place_types=search_data.get("types", ["cafe"]),
            radius=search_data.get("radius", 1500),
            max_places=search_data.get("max_places", 200),
            search_location=data.get("name", ""),
        )


def load_config() -> Config:
    """
    Load configuration from environment variables.

    Returns:
        Config object with settings from environment
    """
    return Config.from_env()


def load_config_from_yaml(path: str | Path) -> tuple[Config, ScrapeConfig]:
    """
    Load configuration from a YAML file.

    Args:
        path: Path to the YAML configuration file

    Returns:
        Tuple of (Config, ScrapeConfig)
    """
    path = Path(path)

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    # Build main config
    api_data = data.get("api", {})
    search_data = data.get("search", {})
    rate_limits_data = data.get("rate_limits", {})
    export_data = data.get("export", {})

    config = Config(
        name=data.get("name", "Google Places Scraper"),
        api=ApiConfig(
            version=api_data.get("version", "classic"),
        ),
        search=SearchConfig(
            radius=search_data.get("radius", 1500),
            max_places=search_data.get("max_places", 200),
            default_query=search_data.get("query", ""),
            default_types=search_data.get("types", ["cafe"]),
        ),
        rate_limits=RateLimitsConfig(
            delay_between_searches=rate_limits_data.get("delay_between_searches", 0.5),
            delay_between_details=rate_limits_data.get("delay_between_details", 0.2),
        ),
        export=ExportConfig(
            directory=export_data.get("directory", "output"),
            formats=export_data.get("formats", ["csv", "json"]),
            deduplicate=export_data.get("deduplicate", True),
            include_timestamp=export_data.get("include_timestamp", True),
        ),
    )

    # Build scrape config
    scrape_config = ScrapeConfig.from_dict(data)

    return config, scrape_config


def print_config(config: Config):
    """Print configuration in a readable format."""
    print("Configuration:")
    print("=" * 40)
    print(f"Name: {config.name}")
    print(f"API Version: {config.api.version}")
    print(f"Search Radius: {config.search.radius}m")
    print(f"Max Places: {config.search.max_places}")
    print(f"Delay (searches): {config.rate_limits.delay_between_searches}s")
    print(f"Delay (details): {config.rate_limits.delay_between_details}s")
    print(f"Export Directory: {config.export.directory}")
    print(f"Export Formats: {', '.join(config.export.formats)}")
    print(f"Deduplicate: {config.export.deduplicate}")
    print("=" * 40)
