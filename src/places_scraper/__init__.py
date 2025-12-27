"""
Google Places Scraper - A general-purpose toolkit for extracting data from Google Places API.
"""

from places_scraper.core.scraper import GooglePlacesScraper
from places_scraper.core.models import Place, Review, Location, SearchPoint
from places_scraper.config.settings import Config, load_config

__version__ = "0.1.0"
__all__ = [
    "GooglePlacesScraper",
    "Place",
    "Review",
    "Location",
    "SearchPoint",
    "Config",
    "load_config",
]
