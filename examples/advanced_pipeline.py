#!/usr/bin/env python3
"""
Advanced usage example demonstrating a complete data pipeline.

This example shows:
1. Loading configuration from YAML
2. Running the scraper
3. Cleaning/deduplicating data
4. Extracting reviews
5. Exporting to multiple formats
"""

import os
from datetime import datetime
from pathlib import Path

from places_scraper import GooglePlacesScraper
from places_scraper.config import load_config_from_yaml
from places_scraper.cleaners import PlaceCleaner, ReviewCleaner
from places_scraper.exporters import CSVExporter, JSONExporter


def run_pipeline(config_path: str):
    """Run the complete data extraction pipeline."""

    # Check API key
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_MAPS_API_KEY environment variable not set")

    # Load configuration from YAML
    print(f"Loading configuration from: {config_path}")
    config, scrape_config = load_config_from_yaml(config_path)

    print(f"\nConfiguration: {config.name}")
    print(f"  API Version: {config.api.version}")
    print(f"  Search Points: {len(scrape_config.search_points)}")
    print(f"  Max Places: {scrape_config.max_places}")

    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(config.export.directory) / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Scrape places
    print("\n" + "=" * 60)
    print("STEP 1: Scraping Places")
    print("=" * 60)

    with GooglePlacesScraper(api_key, config) as scraper:
        places = scraper.scrape(scrape_config=scrape_config)

    if not places:
        print("No places found. Exiting.")
        return

    print(f"\nScraped {len(places)} places")

    # Step 2: Export raw data
    print("\n" + "=" * 60)
    print("STEP 2: Exporting Raw Data")
    print("=" * 60)

    raw_csv = output_dir / "places_raw.csv"
    raw_json = output_dir / "places_raw.json"

    CSVExporter(raw_csv).export_places(places)
    JSONExporter(raw_json).export_places(places)

    # Step 3: Clean/deduplicate
    print("\n" + "=" * 60)
    print("STEP 3: Cleaning Data")
    print("=" * 60)

    # Use the cleaner on the CSV
    cleaner = PlaceCleaner(raw_csv)
    cleaner.analyze(top_n=5)

    cleaned_csv = output_dir / "places_cleaned.csv"
    cleaner.save_cleaned_data(
        output_path=cleaned_csv,
        strategy="keep-highest-rating",
        backup=False,
    )

    # Step 4: Extract reviews
    print("\n" + "=" * 60)
    print("STEP 4: Extracting Reviews")
    print("=" * 60)

    # Extract reviews from places
    all_reviews = []
    for place in places:
        all_reviews.extend(place.reviews)

    if all_reviews:
        print(f"Found {len(all_reviews)} reviews")

        reviews_csv = output_dir / "reviews.csv"
        reviews_json = output_dir / "reviews.json"

        CSVExporter(reviews_csv).export_reviews(all_reviews)
        JSONExporter(reviews_json).export_reviews(all_reviews)

        # Analyze review distribution
        rating_counts = {}
        for review in all_reviews:
            rating_counts[review.rating] = rating_counts.get(review.rating, 0) + 1

        print("\nRating distribution:")
        for rating in sorted(rating_counts.keys()):
            count = rating_counts[rating]
            pct = count / len(all_reviews) * 100
            print(f"  {rating} stars: {count} ({pct:.1f}%)")
    else:
        print("No reviews found")

    # Step 5: Summary
    print("\n" + "=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print(f"\nOutput directory: {output_dir.absolute()}")
    print(f"\nFiles created:")
    for file in sorted(output_dir.iterdir()):
        size_kb = file.stat().st_size / 1024
        print(f"  - {file.name} ({size_kb:.1f} KB)")

    return {
        "places_count": len(places),
        "reviews_count": len(all_reviews),
        "output_dir": str(output_dir),
    }


def main():
    """Main entry point."""
    import sys

    if len(sys.argv) > 1:
        config_path = sys.argv[1]
    else:
        # Default to Lima coffee shops config
        config_path = Path(__file__).parent / "configs" / "coffee_shops_lima.yaml"

    if not Path(config_path).exists():
        print(f"Error: Config file not found: {config_path}")
        print("\nUsage: python advanced_pipeline.py [config.yaml]")
        return

    try:
        result = run_pipeline(str(config_path))
        if result:
            print(f"\nPipeline finished successfully!")
            print(f"  Places: {result['places_count']}")
            print(f"  Reviews: {result['reviews_count']}")
    except Exception as e:
        print(f"\nError: {e}")
        raise


if __name__ == "__main__":
    main()
