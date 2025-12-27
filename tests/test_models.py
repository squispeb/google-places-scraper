"""Tests for core models."""

import pytest
from datetime import datetime

from places_scraper.core.models import Location, SearchPoint, Place, Review


class TestLocation:
    """Tests for Location model."""

    def test_create_location(self):
        loc = Location(lat=-12.1211, lng=-77.0290)
        assert loc.lat == -12.1211
        assert loc.lng == -77.0290

    def test_to_dict(self):
        loc = Location(lat=40.7128, lng=-74.0060)
        result = loc.to_dict()
        assert result == {"lat": 40.7128, "lng": -74.0060}


class TestSearchPoint:
    """Tests for SearchPoint model."""

    def test_create_search_point(self):
        point = SearchPoint(name="Test Point", lat=40.7128, lng=-74.0060)
        assert point.name == "Test Point"
        assert point.lat == 40.7128
        assert point.lng == -74.0060

    def test_location_property(self):
        point = SearchPoint(name="Test", lat=40.7128, lng=-74.0060)
        loc = point.location
        assert isinstance(loc, Location)
        assert loc.lat == 40.7128


class TestReview:
    """Tests for Review model."""

    def test_create_review(self):
        review = Review(
            place_id="test123",
            place_name="Test Place",
            author_name="John Doe",
            rating=5,
            text="Great place!",
            time=1609459200,  # 2021-01-01
        )
        assert review.place_id == "test123"
        assert review.rating == 5
        assert review.author_name == "John Doe"

    def test_review_date_property(self):
        review = Review(
            place_id="test123",
            rating=4,
            time=1609459200,
        )
        assert isinstance(review.review_date, datetime)

    def test_to_csv_dict(self):
        review = Review(
            place_id="test123",
            place_name="Test Place",
            author_name="Jane",
            rating=4,
            text="Nice!",
            time=1609459200,
        )
        csv_dict = review.to_csv_dict()
        assert csv_dict["place_id"] == "test123"
        assert csv_dict["rating"] == 4
        assert "review_date" in csv_dict


class TestPlace:
    """Tests for Place model."""

    def test_create_place(self):
        place = Place(
            place_id="ChIJtest123",
            name="Test Cafe",
            formatted_address="123 Test St",
        )
        assert place.place_id == "ChIJtest123"
        assert place.name == "Test Cafe"

    def test_place_with_location(self):
        place = Place(
            place_id="test123",
            name="Test",
            location=Location(lat=40.7128, lng=-74.0060),
        )
        assert place.location is not None
        assert place.location.lat == 40.7128

    def test_to_csv_dict(self):
        place = Place(
            place_id="test123",
            name="Test Cafe",
            formatted_address="123 Test St",
            rating=4.5,
            types=["cafe", "food"],
            location=Location(lat=40.7128, lng=-74.0060),
        )
        csv_dict = place.to_csv_dict()
        assert csv_dict["place_id"] == "test123"
        assert csv_dict["name"] == "Test Cafe"
        assert csv_dict["rating"] == 4.5
        assert csv_dict["latitude"] == 40.7128
        assert "cafe; food" in csv_dict["types"]

    def test_from_api_response(self):
        api_data = {
            "place_id": "ChIJtest",
            "name": "API Cafe",
            "formatted_address": "456 API St",
            "rating": 4.2,
            "types": ["cafe"],
            "geometry": {
                "location": {
                    "lat": 40.7128,
                    "lng": -74.0060,
                }
            },
        }

        place = Place.from_api_response(
            data=api_data,
            search_location="New York",
            place_type_searched="cafe",
        )

        assert place.place_id == "ChIJtest"
        assert place.name == "API Cafe"
        assert place.rating == 4.2
        assert place.search_location == "New York"
        assert place.location is not None
        assert place.location.lat == 40.7128
