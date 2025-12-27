"""Data models for Google Places data."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Location(BaseModel):
    """Geographic coordinates."""

    lat: float = Field(..., description="Latitude")
    lng: float = Field(..., description="Longitude")

    def to_dict(self) -> dict[str, float]:
        return {"lat": self.lat, "lng": self.lng}


class SearchPoint(BaseModel):
    """A named search point with coordinates."""

    name: str = Field(..., description="Human-readable name for this search point")
    lat: float = Field(..., description="Latitude")
    lng: float = Field(..., description="Longitude")

    @property
    def location(self) -> Location:
        return Location(lat=self.lat, lng=self.lng)


class OpeningHours(BaseModel):
    """Business opening hours."""

    weekday_text: list[str] = Field(default_factory=list)
    open_now: bool | None = None


class Review(BaseModel):
    """A place review."""

    place_id: str = Field(..., description="ID of the place this review belongs to")
    place_name: str = Field(default="", description="Name of the place")
    author_name: str = Field(default="Anonymous")
    author_url: str | None = None
    profile_photo_url: str | None = None
    rating: int = Field(ge=1, le=5)
    text: str = Field(default="")
    time: int = Field(..., description="Unix timestamp of the review")
    relative_time_description: str = Field(default="")
    language: str = Field(default="")

    @property
    def review_date(self) -> datetime:
        return datetime.fromtimestamp(self.time)

    def to_csv_dict(self) -> dict[str, Any]:
        """Convert to flat dictionary for CSV export."""
        return {
            "place_id": self.place_id,
            "place_name": self.place_name,
            "author_name": self.author_name,
            "author_url": self.author_url or "",
            "profile_photo_url": self.profile_photo_url or "",
            "rating": self.rating,
            "text": self.text,
            "time": self.time,
            "review_date": self.review_date.isoformat(),
            "relative_time_description": self.relative_time_description,
            "language": self.language,
        }


class PlaceDetails(BaseModel):
    """Detailed information about a place."""

    name: str = Field(default="")
    formatted_address: str = Field(default="")
    formatted_phone_number: str | None = None
    website: str | None = None
    rating: float | None = None
    user_ratings_total: int | None = None
    price_level: int | None = None
    opening_hours: OpeningHours | None = None
    reviews: list[dict[str, Any]] = Field(default_factory=list)
    photos: list[dict[str, Any]] = Field(default_factory=list)


class Place(BaseModel):
    """A Google Place with all extracted data."""

    place_id: str = Field(..., description="Unique Google Place ID")
    name: str = Field(default="")
    formatted_address: str = Field(default="")
    location: Location | None = None
    rating: float | None = None
    user_ratings_total: int | None = None
    price_level: int | None = None
    types: list[str] = Field(default_factory=list)
    business_status: str | None = None

    # Detailed info (populated when fetching details)
    phone_number: str | None = None
    website: str | None = None
    opening_hours: list[str] = Field(default_factory=list)
    reviews: list[Review] = Field(default_factory=list)
    photos: list[dict[str, Any]] = Field(default_factory=list)

    # Metadata
    search_location: str = Field(default="", description="Location name used in search")
    place_type_searched: str = Field(
        default="", description="Place type used in search"
    )
    extraction_date: datetime = Field(default_factory=datetime.now)

    def to_csv_dict(self) -> dict[str, Any]:
        """Convert to flat dictionary for CSV export."""
        return {
            "place_id": self.place_id,
            "name": self.name,
            "formatted_address": self.formatted_address,
            "rating": self.rating or "",
            "user_ratings_total": self.user_ratings_total or "",
            "price_level": self.price_level or "",
            "latitude": self.location.lat if self.location else "",
            "longitude": self.location.lng if self.location else "",
            "types": "; ".join(self.types),
            "phone_number": self.phone_number or "",
            "website": self.website or "",
            "opening_hours": "; ".join(self.opening_hours),
            "business_status": self.business_status or "",
            "search_location": self.search_location,
            "place_type_searched": self.place_type_searched,
            "extraction_date": self.extraction_date.strftime("%Y-%m-%d %H:%M:%S"),
        }

    @classmethod
    def from_api_response(
        cls,
        data: dict[str, Any],
        details: dict[str, Any] | None = None,
        search_location: str = "",
        place_type_searched: str = "",
    ) -> Place:
        """Create a Place from API response data."""
        # Extract location
        geometry = data.get("geometry", {})
        loc_data = geometry.get("location", {})
        location = (
            Location(lat=loc_data.get("lat", 0), lng=loc_data.get("lng", 0))
            if loc_data
            else None
        )

        # Build base place
        place = cls(
            place_id=data.get("place_id", ""),
            name=data.get("name", ""),
            formatted_address=data.get("formatted_address", ""),
            location=location,
            rating=data.get("rating"),
            user_ratings_total=data.get("user_ratings_total"),
            price_level=data.get("price_level"),
            types=data.get("types", []),
            business_status=data.get("business_status"),
            search_location=search_location,
            place_type_searched=place_type_searched,
        )

        # Add details if available
        if details:
            place.phone_number = details.get("formatted_phone_number")
            place.website = details.get("website")
            place.photos = details.get("photos", [])

            opening_hours = details.get("opening_hours", {})
            if opening_hours:
                place.opening_hours = opening_hours.get("weekday_text", [])

            # Convert reviews
            raw_reviews = details.get("reviews", [])
            place.reviews = [
                Review(
                    place_id=place.place_id,
                    place_name=place.name,
                    author_name=r.get("author_name", "Anonymous"),
                    author_url=r.get("author_url"),
                    profile_photo_url=r.get("profile_photo_url"),
                    rating=r.get("rating", 5),
                    text=r.get("text", ""),
                    time=r.get("time", 0),
                    relative_time_description=r.get("relative_time_description", ""),
                    language=r.get("language", ""),
                )
                for r in raw_reviews
            ]

        return place
