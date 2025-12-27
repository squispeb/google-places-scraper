"""Extract reviews from JSON place data."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from places_scraper.core.models import Review


class ReviewsExtractor:
    """Extract reviews from JSON files containing place data."""

    def __init__(self, data_folder: str | Path = "data"):
        self.data_folder = Path(data_folder)

    def load_json_file(self, json_path: str | Path) -> list[dict[str, Any]]:
        """Load place data from a JSON file."""
        json_path = Path(json_path)

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        print(f"Loaded {len(data)} places from {json_path.name}")
        return data

    def extract_reviews(self, places_data: list[dict[str, Any]]) -> list[Review]:
        """
        Extract all reviews from place data.

        Args:
            places_data: List of place dictionaries with nested reviews

        Returns:
            List of Review objects
        """
        reviews: list[Review] = []

        for place in places_data:
            place_id = place.get("place_id", "")
            place_name = place.get("name", "Unknown")

            # Try to get reviews from details or directly
            details = place.get("details", {})
            raw_reviews = details.get("reviews", []) or place.get("reviews", [])

            for r in raw_reviews:
                review = Review(
                    place_id=place_id,
                    place_name=place_name,
                    author_name=r.get("author_name", "Anonymous"),
                    author_url=r.get("author_url"),
                    profile_photo_url=r.get("profile_photo_url"),
                    rating=r.get("rating", 5),
                    text=r.get("text", ""),
                    time=r.get("time", 0),
                    relative_time_description=r.get("relative_time_description", ""),
                    language=r.get("language", ""),
                )
                reviews.append(review)

        return reviews

    def extract_from_file(self, json_path: str | Path) -> list[Review]:
        """
        Extract reviews from a JSON file.

        Args:
            json_path: Path to the JSON file

        Returns:
            List of Review objects
        """
        places_data = self.load_json_file(json_path)
        reviews = self.extract_reviews(places_data)

        print(f"Extracted {len(reviews)} reviews from {len(places_data)} places")
        return reviews

    def find_json_files(self) -> list[Path]:
        """Find all JSON files in the data folder."""
        return list(self.data_folder.glob("*.json"))

    def extract_all(self) -> dict[str, list[Review]]:
        """
        Extract reviews from all JSON files in the data folder.

        Returns:
            Dictionary mapping filename to list of reviews
        """
        results: dict[str, list[Review]] = {}

        json_files = self.find_json_files()
        print(f"Found {len(json_files)} JSON files in {self.data_folder}")

        for json_file in json_files:
            try:
                reviews = self.extract_from_file(json_file)
                results[json_file.name] = reviews
            except Exception as e:
                print(f"Error processing {json_file.name}: {e}")

        return results

    def get_stats(self, reviews: list[Review]) -> dict[str, Any]:
        """Get statistics about extracted reviews."""
        if not reviews:
            return {
                "total_reviews": 0,
                "unique_places": 0,
                "rating_distribution": {},
            }

        place_ids = set(r.place_id for r in reviews)

        rating_dist: dict[int, int] = {}
        for r in reviews:
            rating_dist[r.rating] = rating_dist.get(r.rating, 0) + 1

        return {
            "total_reviews": len(reviews),
            "unique_places": len(place_ids),
            "rating_distribution": dict(sorted(rating_dist.items())),
            "avg_rating": sum(r.rating for r in reviews) / len(reviews),
        }


def extract_reviews_from_json(
    json_path: str | Path,
) -> list[Review]:
    """
    Convenience function to extract reviews from a JSON file.

    Args:
        json_path: Path to the JSON file

    Returns:
        List of Review objects
    """
    extractor = ReviewsExtractor()
    return extractor.extract_from_file(json_path)
