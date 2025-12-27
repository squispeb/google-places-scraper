"""JSON exporter for places and reviews data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from places_scraper.exporters.base import BaseExporter

if TYPE_CHECKING:
    from places_scraper.core.models import Place, Review


class JSONExporter(BaseExporter):
    """Export data to JSON format."""

    def __init__(
        self,
        output_path: str | Path,
        indent: int = 2,
        ensure_ascii: bool = False,
    ):
        super().__init__(output_path)
        self.indent = indent
        self.ensure_ascii = ensure_ascii

    def export_places(self, places: list[Place]) -> Path:
        """
        Export places to JSON.

        Args:
            places: List of Place objects

        Returns:
            Path to the exported JSON file
        """
        self.ensure_directory()

        data = [self._place_to_dict(place) for place in places]

        with open(self.output_path, "w", encoding="utf-8") as f:
            json.dump(
                data, f, indent=self.indent, ensure_ascii=self.ensure_ascii, default=str
            )

        print(f"Exported {len(places)} places to {self.output_path}")
        return self.output_path

    def export_reviews(self, reviews: list[Review]) -> Path:
        """
        Export reviews to JSON.

        Args:
            reviews: List of Review objects

        Returns:
            Path to the exported JSON file
        """
        self.ensure_directory()

        data = [review.model_dump() for review in reviews]

        with open(self.output_path, "w", encoding="utf-8") as f:
            json.dump(
                data, f, indent=self.indent, ensure_ascii=self.ensure_ascii, default=str
            )

        print(f"Exported {len(reviews)} reviews to {self.output_path}")
        return self.output_path

    def _place_to_dict(self, place: Place) -> dict[str, Any]:
        """Convert a Place to a dictionary for JSON export."""
        data = place.model_dump()

        # Convert reviews to dicts
        if place.reviews:
            data["reviews"] = [r.model_dump() for r in place.reviews]

        return data


def export_places_to_json(
    places: list[Place],
    output_path: str | Path,
    deduplicate: bool = True,
    indent: int = 2,
) -> Path:
    """
    Convenience function to export places to JSON.

    Args:
        places: List of Place objects
        output_path: Path for the output JSON file
        deduplicate: Whether to remove duplicate places by place_id
        indent: JSON indentation level

    Returns:
        Path to the exported file
    """
    if deduplicate:
        seen_ids = set()
        unique_places = []
        for place in places:
            if place.place_id not in seen_ids:
                seen_ids.add(place.place_id)
                unique_places.append(place)
        places = unique_places

    exporter = JSONExporter(output_path, indent=indent)
    return exporter.export_places(places)


def export_reviews_to_json(
    reviews: list[Review],
    output_path: str | Path,
    indent: int = 2,
) -> Path:
    """
    Convenience function to export reviews to JSON.

    Args:
        reviews: List of Review objects
        output_path: Path for the output JSON file
        indent: JSON indentation level

    Returns:
        Path to the exported file
    """
    exporter = JSONExporter(output_path, indent=indent)
    return exporter.export_reviews(reviews)
