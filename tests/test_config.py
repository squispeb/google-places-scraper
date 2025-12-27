"""Tests for configuration module."""

import pytest
from pathlib import Path
import tempfile

from places_scraper.config import (
    Config,
    ApiConfig,
    SearchConfig,
    RateLimitsConfig,
    ExportConfig,
    ScrapeConfig,
    load_config_from_yaml,
)
from places_scraper.core.models import SearchPoint


class TestApiConfig:
    """Tests for ApiConfig."""

    def test_default_version(self):
        config = ApiConfig()
        assert config.version == "classic"

    def test_v1_version(self):
        config = ApiConfig(version="v1")
        assert config.version == "v1"


class TestSearchConfig:
    """Tests for SearchConfig."""

    def test_defaults(self):
        config = SearchConfig()
        assert config.radius == 1500
        assert config.max_places == 200
        assert config.default_types == ["cafe"]

    def test_custom_values(self):
        config = SearchConfig(
            radius=3000,
            max_places=100,
            default_types=["restaurant"],
        )
        assert config.radius == 3000
        assert config.max_places == 100


class TestConfig:
    """Tests for main Config class."""

    def test_default_config(self):
        config = Config()
        assert config.name == "Google Places Scraper"
        assert config.api.version == "classic"
        assert config.search.radius == 1500

    def test_nested_config(self):
        config = Config(
            name="Custom Config",
            api=ApiConfig(version="v1"),
            search=SearchConfig(radius=2000),
        )
        assert config.name == "Custom Config"
        assert config.api.version == "v1"
        assert config.search.radius == 2000


class TestScrapeConfig:
    """Tests for ScrapeConfig."""

    def test_create_scrape_config(self):
        config = ScrapeConfig(
            search_points=[
                SearchPoint(name="Test", lat=40.0, lng=-74.0),
            ],
            query="coffee",
            place_types=["cafe"],
            radius=1500,
            max_places=100,
        )
        assert len(config.search_points) == 1
        assert config.query == "coffee"

    def test_from_dict(self):
        data = {
            "name": "Test Config",
            "locations": [
                {"name": "Point 1", "lat": 40.0, "lng": -74.0},
                {"name": "Point 2", "lat": 41.0, "lng": -75.0},
            ],
            "search": {
                "query": "restaurants",
                "types": ["restaurant"],
                "radius": 2000,
                "max_places": 50,
            },
        }

        config = ScrapeConfig.from_dict(data)
        assert len(config.search_points) == 2
        assert config.query == "restaurants"
        assert config.radius == 2000
        assert config.search_location == "Test Config"


class TestLoadConfigFromYaml:
    """Tests for YAML config loading."""

    def test_load_yaml_config(self):
        yaml_content = """
name: "Test Config"

api:
  version: "classic"

search:
  query: "test query"
  types: ["cafe"]
  radius: 1500
  max_places: 100

locations:
  - name: "Test Point"
    lat: 40.7128
    lng: -74.0060

rate_limits:
  delay_between_searches: 0.5
  delay_between_details: 0.2

export:
  formats: ["csv", "json"]
  directory: "./output"
  deduplicate: true
"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(yaml_content)
            f.flush()

            config, scrape_config = load_config_from_yaml(f.name)

            assert config.name == "Test Config"
            assert config.api.version == "classic"
            assert config.search.radius == 1500
            assert len(scrape_config.search_points) == 1
            assert scrape_config.query == "test query"

            # Cleanup
            Path(f.name).unlink()
