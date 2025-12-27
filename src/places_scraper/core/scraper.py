"""Main scraper class for Google Places."""

from __future__ import annotations

import time
from typing import Any, Callable

from places_scraper.config.settings import Config, ScrapeConfig
from places_scraper.core.api_client import GooglePlacesClient
from places_scraper.core.models import Location, Place, Review, SearchPoint


class GooglePlacesScraper:
    """
    General-purpose Google Places scraper.

    Supports searching by text query, nearby search, and fetching place details.
    Works with both Google Places API classic and v1.
    """

    def __init__(
        self,
        api_key: str,
        config: Config | None = None,
    ):
        """
        Initialize the scraper.

        Args:
            api_key: Google Places API key
            config: Optional configuration object
        """
        self.config = config or Config()
        self.client = GooglePlacesClient(
            api_key=api_key,
            api_version=self.config.api.version,
        )
        self._progress_callback: Callable[[str, int, int], None] | None = None

    def set_progress_callback(self, callback: Callable[[str, int, int], None]):
        """Set a callback for progress updates: callback(message, current, total)."""
        self._progress_callback = callback

    def _report_progress(self, message: str, current: int = 0, total: int = 0):
        """Report progress to callback if set."""
        if self._progress_callback:
            self._progress_callback(message, current, total)
        else:
            if total > 0:
                print(f"  {message} ({current}/{total})")
            else:
                print(f"  {message}")

    def scrape(
        self,
        scrape_config: ScrapeConfig | None = None,
        search_points: list[SearchPoint] | None = None,
        query: str | None = None,
        place_types: list[str] | None = None,
        radius: int | None = None,
        max_places: int | None = None,
        fetch_details: bool = True,
    ) -> list[Place]:
        """
        Scrape places based on configuration.

        Args:
            scrape_config: Full scrape configuration (overrides other args)
            search_points: List of search points with coordinates
            query: Text search query
            place_types: List of place types to search for
            radius: Search radius in meters
            max_places: Maximum number of places to return
            fetch_details: Whether to fetch detailed info for each place

        Returns:
            List of Place objects
        """
        # Use provided config or build from individual params
        if scrape_config:
            cfg = scrape_config
        else:
            cfg = ScrapeConfig(
                search_points=search_points or [],
                query=query or "",
                place_types=place_types or ["cafe"],
                radius=radius or self.config.search.radius,
                max_places=max_places or self.config.search.max_places,
            )

        # Validate we have search points
        if not cfg.search_points:
            raise ValueError("At least one search point is required")

        print(f"Starting search with {len(cfg.search_points)} search points...")
        print(f"  Query: {cfg.query or 'N/A'}")
        print(f"  Place types: {', '.join(cfg.place_types)}")
        print(f"  Radius: {cfg.radius}m")
        print(f"  Max places: {cfg.max_places}")

        all_results: list[dict[str, Any]] = []
        seen_place_ids: set[str] = set()

        # Search at each point
        for i, point in enumerate(cfg.search_points, 1):
            self._report_progress(
                f"Searching at: {point.name}", i, len(cfg.search_points)
            )

            location = point.location
            point_results: list[dict[str, Any]] = []

            # Text search if query provided
            if cfg.query:
                text_results = self.client.text_search(
                    query=cfg.query,
                    location=location,
                    radius=cfg.radius,
                )
                point_results.extend(text_results)

            # Nearby search for each place type
            for place_type in cfg.place_types:
                nearby_results = self.client.nearby_search(
                    location=location,
                    place_type=place_type,
                    radius=cfg.radius,
                )
                point_results.extend(nearby_results)

            # Deduplicate and add new results
            new_count = 0
            for place in point_results:
                place_id = place.get("place_id", "")
                if place_id and place_id not in seen_place_ids:
                    seen_place_ids.add(place_id)
                    all_results.append(place)
                    new_count += 1

            print(f"    Found {new_count} new places (total: {len(all_results)})")

            # Check if we've hit the limit
            if len(all_results) >= cfg.max_places:
                print(f"    Reached limit of {cfg.max_places} places")
                all_results = all_results[: cfg.max_places]
                break

            # Rate limiting
            time.sleep(self.config.rate_limits.delay_between_searches)

        print(f"Total unique places found: {len(all_results)}")

        # Fetch details if requested
        places: list[Place] = []

        if fetch_details:
            print("Fetching place details...")

            for i, raw_place in enumerate(all_results, 1):
                place_id = raw_place.get("place_id", "")
                name = raw_place.get("name", "Unknown")

                self._report_progress(f"Getting details: {name}", i, len(all_results))

                details = self.client.get_place_details(place_id)

                place = Place.from_api_response(
                    data=raw_place,
                    details=details,
                    search_location=cfg.search_location,
                    place_type_searched=", ".join(cfg.place_types),
                )
                places.append(place)

                # Rate limiting
                time.sleep(self.config.rate_limits.delay_between_details)

                # Progress update every 10 places
                if i % 10 == 0:
                    print(
                        f"    Progress: {i}/{len(all_results)} ({i / len(all_results) * 100:.1f}%)"
                    )
        else:
            # Just convert without fetching details
            for raw_place in all_results:
                place = Place.from_api_response(
                    data=raw_place,
                    search_location=cfg.search_location,
                    place_type_searched=", ".join(cfg.place_types),
                )
                places.append(place)

        print(f"Scraping complete: {len(places)} places processed")
        return places

    def search_text(
        self,
        query: str,
        location: Location | None = None,
        radius: int = 10000,
    ) -> list[dict[str, Any]]:
        """
        Simple text search for places.

        Args:
            query: Search query
            location: Optional center point for the search
            radius: Search radius in meters

        Returns:
            List of raw place data dictionaries
        """
        return self.client.text_search(query, location, radius)

    def search_nearby(
        self,
        location: Location,
        place_type: str,
        radius: int = 5000,
    ) -> list[dict[str, Any]]:
        """
        Search for nearby places by type.

        Args:
            location: Center point for the search
            place_type: Type of place (e.g., "cafe", "restaurant")
            radius: Search radius in meters

        Returns:
            List of raw place data dictionaries
        """
        return self.client.nearby_search(location, place_type, radius)

    def get_place_details(self, place_id: str) -> dict[str, Any] | None:
        """
        Get detailed information about a place.

        Args:
            place_id: Google Place ID

        Returns:
            Place details dictionary or None if not found
        """
        return self.client.get_place_details(place_id)

    def extract_reviews(self, places: list[Place]) -> list[Review]:
        """
        Extract all reviews from a list of places.

        Args:
            places: List of Place objects with reviews

        Returns:
            List of all Review objects
        """
        reviews: list[Review] = []
        for place in places:
            reviews.extend(place.reviews)
        return reviews

    def close(self):
        """Close the API client."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
