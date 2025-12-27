"""Base exporter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from places_scraper.core.models import Place, Review


class BaseExporter(ABC):
    """Base class for data exporters."""

    def __init__(self, output_path: str | Path):
        self.output_path = Path(output_path)

    @abstractmethod
    def export_places(self, places: list[Place]) -> Path:
        """
        Export places data.

        Args:
            places: List of Place objects

        Returns:
            Path to the exported file
        """
        pass

    @abstractmethod
    def export_reviews(self, reviews: list[Review]) -> Path:
        """
        Export reviews data.

        Args:
            reviews: List of Review objects

        Returns:
            Path to the exported file
        """
        pass

    def ensure_directory(self):
        """Ensure the output directory exists."""
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
