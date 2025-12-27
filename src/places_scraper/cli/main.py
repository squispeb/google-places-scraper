"""Main CLI application using Typer."""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="places-scraper",
    help="Google Places Scraper - Extract data from Google Places API",
    add_completion=False,
)
console = Console()


@app.command()
def scrape(
    config_file: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to YAML configuration file",
    ),
    query: Optional[str] = typer.Option(
        None,
        "--query",
        "-q",
        help="Text search query",
    ),
    place_type: Optional[str] = typer.Option(
        "cafe",
        "--type",
        "-t",
        help="Place type to search for",
    ),
    radius: int = typer.Option(
        1500,
        "--radius",
        "-r",
        help="Search radius in meters",
    ),
    max_places: int = typer.Option(
        200,
        "--max",
        "-m",
        help="Maximum number of places to retrieve",
    ),
    output_dir: Path = typer.Option(
        Path("output"),
        "--output",
        "-o",
        help="Output directory for results",
    ),
    no_details: bool = typer.Option(
        False,
        "--no-details",
        help="Skip fetching detailed place information",
    ),
    api_version: str = typer.Option(
        "classic",
        "--api-version",
        help="API version: 'classic' or 'v1'",
    ),
):
    """
    Scrape places from Google Places API.

    Requires GOOGLE_MAPS_API_KEY environment variable to be set.
    """
    from places_scraper import GooglePlacesScraper
    from places_scraper.config import Config, ScrapeConfig, load_config_from_yaml
    from places_scraper.core.models import SearchPoint
    from places_scraper.exporters import CSVExporter, JSONExporter

    # Check for API key
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        console.print(
            "[red]Error: GOOGLE_MAPS_API_KEY environment variable not set[/red]"
        )
        raise typer.Exit(1)

    # Load config from file or build from arguments
    if config_file:
        if not config_file.exists():
            console.print(f"[red]Error: Config file not found: {config_file}[/red]")
            raise typer.Exit(1)

        config, scrape_config = load_config_from_yaml(config_file)
        console.print(f"[green]Loaded config from: {config_file}[/green]")
    else:
        if not query:
            console.print("[red]Error: Either --config or --query is required[/red]")
            raise typer.Exit(1)

        # Need at least one search point
        console.print(
            "[yellow]Warning: No search points provided. Use --config for multi-point search.[/yellow]"
        )
        console.print("[yellow]Using a single default search point.[/yellow]")

        config = Config()
        config.api.version = api_version  # type: ignore

        scrape_config = ScrapeConfig(
            search_points=[
                SearchPoint(name="Default", lat=0, lng=0),
            ],
            query=query,
            place_types=[place_type] if place_type else ["cafe"],
            radius=radius,
            max_places=max_places,
        )

    # Create scraper
    console.print(f"\n[bold]Starting scrape...[/bold]")
    console.print(f"  API Version: {config.api.version}")
    console.print(f"  Query: {scrape_config.query or 'N/A'}")
    console.print(f"  Place types: {', '.join(scrape_config.place_types)}")
    console.print(f"  Search points: {len(scrape_config.search_points)}")
    console.print(f"  Max places: {scrape_config.max_places}")

    try:
        with GooglePlacesScraper(api_key, config) as scraper:
            places = scraper.scrape(
                scrape_config=scrape_config,
                fetch_details=not no_details,
            )

        if not places:
            console.print("[yellow]No places found.[/yellow]")
            raise typer.Exit(0)

        # Export results
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        csv_path = output_dir / f"places_{timestamp}.csv"
        json_path = output_dir / f"places_{timestamp}.json"

        csv_exporter = CSVExporter(csv_path)
        csv_exporter.export_places(places)

        json_exporter = JSONExporter(json_path)
        json_exporter.export_places(places)

        # Export reviews if available
        all_reviews = []
        for place in places:
            all_reviews.extend(place.reviews)

        if all_reviews:
            reviews_csv_path = output_dir / f"reviews_{timestamp}.csv"
            reviews_json_path = output_dir / f"reviews_{timestamp}.json"

            CSVExporter(reviews_csv_path).export_reviews(all_reviews)
            JSONExporter(reviews_json_path).export_reviews(all_reviews)
            console.print(f"[green]Exported {len(all_reviews)} reviews[/green]")

        console.print(f"\n[bold green]Scraping complete![/bold green]")
        console.print(f"  Places: {len(places)}")
        console.print(f"  Reviews: {len(all_reviews)}")
        console.print(f"  Output: {output_dir}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def clean(
    csv_file: Path = typer.Argument(..., help="Path to CSV file to clean"),
    strategy: str = typer.Option(
        "keep-first",
        "--strategy",
        "-s",
        help="Deduplication strategy: keep-first, keep-last, keep-highest-rating, keep-most-complete",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path (default: auto-generated)",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Overwrite original file",
    ),
    no_backup: bool = typer.Option(
        False,
        "--no-backup",
        help="Skip creating backup",
    ),
):
    """
    Clean duplicates from a places CSV file.
    """
    from places_scraper.cleaners import PlaceCleaner

    if not csv_file.exists():
        console.print(f"[red]Error: File not found: {csv_file}[/red]")
        raise typer.Exit(1)

    try:
        cleaner = PlaceCleaner(csv_file)
        output_path = cleaner.save_cleaned_data(
            output_path=output,
            strategy=strategy,  # type: ignore
            backup=not no_backup,
            overwrite_original=overwrite,
        )
        console.print(f"[green]Cleaned data saved to: {output_path}[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def analyze(
    csv_file: Path = typer.Argument(..., help="Path to CSV file to analyze"),
    top: int = typer.Option(
        10,
        "--top",
        "-n",
        help="Number of top duplicates to show",
    ),
):
    """
    Analyze duplicates in a places CSV file.
    """
    from places_scraper.cleaners import PlaceCleaner

    if not csv_file.exists():
        console.print(f"[red]Error: File not found: {csv_file}[/red]")
        raise typer.Exit(1)

    try:
        cleaner = PlaceCleaner(csv_file)
        cleaner.analyze(top_n=top)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def preview(
    csv_file: Path = typer.Argument(..., help="Path to CSV file"),
    strategy: str = typer.Option(
        "keep-first",
        "--strategy",
        "-s",
        help="Strategy to preview",
    ),
    sample: int = typer.Option(
        5,
        "--sample",
        "-n",
        help="Number of examples to show",
    ),
):
    """
    Preview cleaning operation without making changes.
    """
    from places_scraper.cleaners import PlaceCleaner

    if not csv_file.exists():
        console.print(f"[red]Error: File not found: {csv_file}[/red]")
        raise typer.Exit(1)

    try:
        cleaner = PlaceCleaner(csv_file)
        cleaner.preview_cleaning(strategy=strategy, sample_size=sample)  # type: ignore
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("extract-reviews")
def extract_reviews(
    json_file: Path = typer.Argument(..., help="Path to JSON file with places data"),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path",
    ),
    format: str = typer.Option(
        "csv",
        "--format",
        "-f",
        help="Output format: csv or json",
    ),
):
    """
    Extract reviews from a JSON places file.
    """
    from places_scraper.extractors import ReviewsExtractor
    from places_scraper.exporters import CSVExporter, JSONExporter

    if not json_file.exists():
        console.print(f"[red]Error: File not found: {json_file}[/red]")
        raise typer.Exit(1)

    try:
        extractor = ReviewsExtractor()
        reviews = extractor.extract_from_file(json_file)

        if not reviews:
            console.print("[yellow]No reviews found in file.[/yellow]")
            raise typer.Exit(0)

        # Generate output path if not provided
        if not output:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            suffix = ".csv" if format == "csv" else ".json"
            output = json_file.parent / f"reviews_{timestamp}{suffix}"

        if format == "csv":
            CSVExporter(output).export_reviews(reviews)
        else:
            JSONExporter(output).export_reviews(reviews)

        # Print stats
        stats = extractor.get_stats(reviews)
        console.print(f"\n[bold]Review Statistics:[/bold]")
        console.print(f"  Total reviews: {stats['total_reviews']}")
        console.print(f"  Unique places: {stats['unique_places']}")
        console.print(f"  Avg rating: {stats['avg_rating']:.2f}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("clean-reviews")
def clean_reviews(
    reviews_csv: Path = typer.Argument(..., help="Path to reviews CSV file"),
    places_csv: Path = typer.Option(
        ...,
        "--places-csv",
        help="Path to cleaned places CSV file",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path",
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Overwrite original file",
    ),
    keep_orphans: bool = typer.Option(
        False,
        "--keep-orphans",
        help="Keep reviews for places not in cleaned dataset",
    ),
):
    """
    Clean duplicate reviews.
    """
    from places_scraper.cleaners import ReviewCleaner

    if not reviews_csv.exists():
        console.print(f"[red]Error: Reviews file not found: {reviews_csv}[/red]")
        raise typer.Exit(1)

    if not places_csv.exists():
        console.print(f"[red]Error: Places file not found: {places_csv}[/red]")
        raise typer.Exit(1)

    try:
        cleaner = ReviewCleaner(reviews_csv, places_csv)
        output_path = cleaner.save_cleaned_reviews(
            output_path=output,
            remove_orphans=not keep_orphans,
            overwrite_original=overwrite,
        )
        console.print(f"[green]Cleaned reviews saved to: {output_path}[/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def version():
    """Show version information."""
    from places_scraper import __version__

    console.print(f"places-scraper version {__version__}")


def main():
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
