# Google Places Scraper

A general-purpose toolkit for extracting data from Google Places API.

## Features

- **Multi-point Search**: Search across multiple geographic coordinates for comprehensive coverage
- **Dual API Support**: Works with both Google Places API classic and v1
- **Configurable via YAML**: Define search configurations in easy-to-read YAML files
- **Data Cleaning**: Built-in deduplication with multiple strategies
- **Review Extraction**: Extract and export reviews from place data
- **Multiple Export Formats**: Export to CSV and JSON
- **CLI Interface**: Full-featured command-line interface

## Installation

### Using uv (recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/google-places-scraper.git
cd google-places-scraper

# Create virtual environment and install
uv venv
uv pip install -e .

# Or install with development dependencies
uv pip install -e ".[dev]"
```

### Using pip

```bash
pip install -e .
```

## Quick Start

### 1. Set up your API key

```bash
cp .env.example .env
# Edit .env and add your Google Maps API key
```

### 2. Create a configuration file

```yaml
# config.yaml
name: "Coffee Shops in Lima"

api:
  version: "classic"

search:
  query: "cafetería cafe"
  types: ["cafe"]
  radius: 1500
  max_places: 100

locations:
  - name: "Miraflores Center"
    lat: -12.1211
    lng: -77.0290
  - name: "Barranco"
    lat: -12.1433
    lng: -77.0228

rate_limits:
  delay_between_searches: 0.5
  delay_between_details: 0.2

export:
  formats: ["csv", "json"]
  directory: "./output"
  deduplicate: true
```

### 3. Run the scraper

```bash
# Using config file
places-scraper scrape --config config.yaml

# Or with inline options
places-scraper scrape --query "restaurants" --type restaurant --max 50
```

## CLI Commands

### Scrape places

```bash
# With config file
places-scraper scrape --config config.yaml

# With options
places-scraper scrape \
  --query "coffee shops" \
  --type cafe \
  --radius 2000 \
  --max 100 \
  --output ./data
```

### Analyze data

```bash
# Analyze duplicates in a CSV file
places-scraper analyze places.csv --top 20
```

### Clean data

```bash
# Remove duplicates
places-scraper clean places.csv --strategy keep-highest-rating

# Preview cleaning without changes
places-scraper preview places.csv --strategy keep-most-complete
```

### Extract reviews

```bash
# Extract reviews from JSON file
places-scraper extract-reviews places.json --output reviews.csv
```

### Clean reviews

```bash
# Clean duplicate reviews
places-scraper clean-reviews reviews.csv --places-csv places_cleaned.csv
```

## Python API

```python
from places_scraper import GooglePlacesScraper, Config
from places_scraper.core.models import SearchPoint
from places_scraper.config import ScrapeConfig
from places_scraper.exporters import CSVExporter, JSONExporter

# Initialize scraper
config = Config()
scraper = GooglePlacesScraper(api_key="your-api-key", config=config)

# Define search points
search_points = [
    SearchPoint(name="Downtown", lat=40.7128, lng=-74.0060),
    SearchPoint(name="Midtown", lat=40.7549, lng=-73.9840),
]

# Create scrape configuration
scrape_config = ScrapeConfig(
    search_points=search_points,
    query="coffee shops",
    place_types=["cafe"],
    radius=1500,
    max_places=100,
    search_location="New York, NY",
)

# Run scraping
places = scraper.scrape(scrape_config=scrape_config)

# Export results
CSVExporter("places.csv").export_places(places)
JSONExporter("places.json").export_places(places)

# Extract reviews
reviews = scraper.extract_reviews(places)
CSVExporter("reviews.csv").export_reviews(reviews)
```

## Configuration Options

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_MAPS_API_KEY` | Your Google Maps API key | (required) |
| `USE_NEW_API` | Use v1 API instead of classic | `false` |
| `SEARCH_RADIUS` | Default search radius in meters | `1500` |
| `MAX_PLACES_PER_TYPE` | Max places to retrieve | `200` |
| `DELAY_BETWEEN_SEARCHES` | Rate limit delay (seconds) | `0.5` |
| `DELAY_BETWEEN_DETAILS` | Rate limit delay (seconds) | `0.2` |
| `EXPORT_DIRECTORY` | Default output directory | `output` |
| `SKIP_DUPLICATES` | Deduplicate on export | `true` |

### YAML Configuration

```yaml
name: "Configuration name"

api:
  version: "classic"  # or "v1"

search:
  query: "search query"
  types: ["cafe", "restaurant"]
  radius: 1500
  max_places: 200

locations:
  - name: "Location 1"
    lat: 0.0
    lng: 0.0

rate_limits:
  delay_between_searches: 0.5
  delay_between_details: 0.2

export:
  formats: ["csv", "json"]
  directory: "./output"
  deduplicate: true
  include_timestamp: true
```

## Cleaning Strategies

When deduplicating places, you can choose from these strategies:

| Strategy | Description |
|----------|-------------|
| `keep-first` | Keep the first occurrence of each place |
| `keep-last` | Keep the last occurrence of each place |
| `keep-highest-rating` | Keep the record with the highest rating |
| `keep-most-complete` | Keep the record with the most non-null fields |

## Development

```bash
# Install with dev dependencies
uv pip install -e ".[dev]"

# Run tests
uv run pytest

# Run linting
uv run ruff check src/

# Run type checking
uv run mypy src/
```

## License

MIT License - see [LICENSE](LICENSE) for details.
