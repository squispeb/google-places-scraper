"""Tests for cleaner modules."""

import pytest
import tempfile
from pathlib import Path

import pandas as pd

from places_scraper.cleaners import PlaceCleaner, deduplicate_places


class TestPlaceCleaner:
    """Tests for PlaceCleaner class."""

    @pytest.fixture
    def sample_csv(self):
        """Create a sample CSV file with duplicates."""
        data = {
            "place_id": ["p1", "p2", "p1", "p3", "p2"],
            "name": ["Place A", "Place B", "Place A", "Place C", "Place B"],
            "rating": [4.5, 3.8, 4.2, 4.0, 4.1],
            "formatted_address": ["Addr 1", "Addr 2", "Addr 1", "Addr 3", "Addr 2"],
            "search_location": ["Loc 1", "Loc 1", "Loc 2", "Loc 2", "Loc 2"],
            "place_type_searched": ["cafe", "cafe", "cafe", "cafe", "cafe"],
        }
        df = pd.DataFrame(data)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            df.to_csv(f.name, index=False)
            yield f.name
            Path(f.name).unlink(missing_ok=True)

    def test_find_duplicates(self, sample_csv):
        cleaner = PlaceCleaner(sample_csv)
        duplicates = cleaner.find_duplicates()

        # Should find duplicates for p1 and p2
        assert len(duplicates) == 4  # 2 for p1, 2 for p2

    def test_get_duplicate_count(self, sample_csv):
        cleaner = PlaceCleaner(sample_csv)
        count = cleaner.get_duplicate_count()

        assert count == 2  # 2 duplicate rows

    def test_remove_duplicates_keep_first(self, sample_csv):
        cleaner = PlaceCleaner(sample_csv)
        cleaned = cleaner.remove_duplicates(strategy="keep-first", backup=False)

        assert len(cleaned) == 3  # 3 unique places
        assert cleaned[cleaned["place_id"] == "p1"]["rating"].iloc[0] == 4.5

    def test_remove_duplicates_keep_last(self, sample_csv):
        cleaner = PlaceCleaner(sample_csv)
        cleaned = cleaner.remove_duplicates(strategy="keep-last", backup=False)

        assert len(cleaned) == 3
        assert cleaned[cleaned["place_id"] == "p1"]["rating"].iloc[0] == 4.2

    def test_remove_duplicates_keep_highest_rating(self, sample_csv):
        cleaner = PlaceCleaner(sample_csv)
        cleaned = cleaner.remove_duplicates(strategy="keep-highest-rating", backup=False)

        assert len(cleaned) == 3
        # p1 should have rating 4.5 (highest)
        assert cleaned[cleaned["place_id"] == "p1"]["rating"].iloc[0] == 4.5
        # p2 should have rating 4.1 (highest)
        assert cleaned[cleaned["place_id"] == "p2"]["rating"].iloc[0] == 4.1

    def test_save_cleaned_data(self, sample_csv):
        cleaner = PlaceCleaner(sample_csv)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            output_path = cleaner.save_cleaned_data(
                output_path=f.name,
                strategy="keep-first",
                backup=False,
            )

            # Verify output file exists and has correct data
            result_df = pd.read_csv(output_path)
            assert len(result_df) == 3

            Path(f.name).unlink(missing_ok=True)


class TestDeduplicatePlaces:
    """Tests for deduplicate_places function."""

    def test_deduplicate_empty_list(self):
        result = deduplicate_places([])
        assert result == []

    def test_deduplicate_no_duplicates(self):
        places = [
            {"place_id": "p1", "name": "Place 1"},
            {"place_id": "p2", "name": "Place 2"},
        ]
        result = deduplicate_places(places)
        assert len(result) == 2

    def test_deduplicate_with_duplicates(self):
        places = [
            {"place_id": "p1", "name": "Place 1", "rating": 4.0},
            {"place_id": "p2", "name": "Place 2", "rating": 3.5},
            {"place_id": "p1", "name": "Place 1 Updated", "rating": 4.5},
        ]

        result = deduplicate_places(places, strategy="keep-first")
        assert len(result) == 2

        # With keep-first, should keep the first occurrence
        p1 = next(p for p in result if p["place_id"] == "p1")
        assert p1["rating"] == 4.0

    def test_deduplicate_keep_highest_rating(self):
        places = [
            {"place_id": "p1", "name": "Place 1", "rating": 4.0},
            {"place_id": "p1", "name": "Place 1", "rating": 4.8},
            {"place_id": "p1", "name": "Place 1", "rating": 4.2},
        ]

        result = deduplicate_places(places, strategy="keep-highest-rating")
        assert len(result) == 1
        assert result[0]["rating"] == 4.8
