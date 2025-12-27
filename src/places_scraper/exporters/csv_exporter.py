"""CSV exporter for places and reviews data."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import TYPE_CHECKING

from places_scraper.exporters.base import BaseExporter

if TYPE_CHECKING:
    from places_scraper.core.models import Place, Review


class CSVExporter(BaseExporter):
    """Export data to CSV format."""

    PLACE_FIELDS = [
        "place_id",
        "name",
        "formatted_address",
        "rating",
        "user_ratings_total",
        "price_level",
        "latitude",
        "longitude",
        "types",
        "phone_number",
        "website",
        "opening_hours",
        "business_status",
        "search_location",
        "place_type_searched",
        "extraction_date",
    ]

    REVIEW_FIELDS = [
        "place_id",
        "place_name",
        "author_name",
        "author_url",
        "profile_photo_url",
        "rating",
        "text",
        "time",
        "review_date",
        "relative_time_description",
        "language",
    ]

    def export_places(self, places: list[Place]) -> Path:
        """
        Export places to CSV.

        Args:
            places: List of Place objects

        Returns:
            Path to the exported CSV file
        """
        self.ensure_directory()

        with open(self.output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.PLACE_FIELDS)
            writer.writeheader()

            for place in places:
                writer.writerow(place.to_csv_dict())

        print(f"Exported {len(places)} places to {self.output_path}")
        return self.output_path

    def export_reviews(self, reviews: list[Review]) -> Path:
        """
        Export reviews to CSV.

        Args:
            reviews: List of Review objects

        Returns:
            Path to the exported CSV file
        """
        self.ensure_directory()

        with open(self.output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.REVIEW_FIELDS)
            writer.writeheader()

            for review in reviews:
                writer.writerow(review.to_csv_dict())

        print(f"Exported {len(reviews)} reviews to {self.output_path}")
        return self.output_path


def export_places_to_csv(
    places: list[Place],
    output_path: str | Path,
    deduplicate: bool = True,
) -> Path:
    """
    Convenience function to export places to CSV.

    Args:
        places: List of Place objects
        output_path: Path for the output CSV file
        deduplicate: Whether to remove duplicate places by place_id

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

    exporter = CSVExporter(output_path)
    return exporter.export_places(places)


def export_reviews_to_csv(
    reviews: list[Review],
    output_path: str | Path,
) -> Path:
    """
    Convenience function to export reviews to CSV.

    Args:
        reviews: List of Review objects
        output_path: Path for the output CSV file

    Returns:
        Path to the exported file
    """
    exporter = CSVExporter(output_path)
    return exporter.export_reviews(reviews)
