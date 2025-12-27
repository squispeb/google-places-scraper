#!/usr/bin/env python3
"""
Basic usage example for Google Places Scraper.

This example demonstrates how to use the scraper programmatically
to search for places and export results.
"""

import os
from pathlib import Path

from places_scraper import GooglePlacesScraper, Config
from places_scraper.config import ScrapeConfig
from places_scraper.core.models import SearchPoint
from places_scraper.exporters import CSVExporter, JSONExporter


def main():
    # Get API key from environment
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        print("Error: GOOGLE_MAPS_API_KEY environment variable not set")
        print("Set it with: export GOOGLE_MAPS_API_KEY=your_key_here")
        return

    # Create configuration
    config = Config()

    # Define search points (geographic coordinates to search around)
    search_points = [
        SearchPoint(name="Miraflores Center", lat=-12.1211, lng=-77.0290),
        SearchPoint(name="Barranco", lat=-12.1433, lng=-77.0228),
    ]

    # Create scrape configuration
    scrape_config = ScrapeConfig(
        search_points=search_points,
        query="cafetería cafe",
        place_types=["cafe"],
        radius=1500,
        max_places=50,  # Limit for demo
        search_location="Lima, Peru",
    )

    # Initialize scraper
    print("Initializing scraper...")
    with GooglePlacesScraper(api_key, config) as scraper:
        # Run the scrape
        print("\nStarting scrape...")
        places = scraper.scrape(scrape_config=scrape_config)

        if not places:
            print("No places found!")
            return

        print(f"\nFound {len(places)} places")

        # Create output directory
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)

        # Export to CSV
        csv_path = output_dir / "places.csv"
        CSVExporter(csv_path).export_places(places)

        # Export to JSON
        json_path = output_dir / "places.json"
        JSONExporter(json_path).export_places(places)

        # Extract and export reviews
        reviews = scraper.extract_reviews(places)
        if reviews:
            print(f"\nExtracted {len(reviews)} reviews")
            reviews_csv = output_dir / "reviews.csv"
            CSVExporter(reviews_csv).export_reviews(reviews)

        # Print summary
        print("\n" + "=" * 50)
        print("SUMMARY")
        print("=" * 50)
        print(f"Places found: {len(places)}")
        print(f"Reviews extracted: {len(reviews)}")
        print(f"Output directory: {output_dir.absolute()}")

        # Show first few places
        print("\nFirst 5 places:")
        for i, place in enumerate(places[:5], 1):
            rating = f" ({place.rating}★)" if place.rating else ""
            print(f"  {i}. {place.name}{rating}")


if __name__ == "__main__":
    main()
