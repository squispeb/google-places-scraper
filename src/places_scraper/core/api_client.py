"""Google Places API client abstraction supporting both classic and v1 APIs."""

from __future__ import annotations

import time
from typing import Any, Literal

import requests

from places_scraper.core.models import Location


class GooglePlacesClient:
    """Low-level client for Google Places API (both classic and v1)."""

    OLD_BASE_URL = "https://maps.googleapis.com/maps/api/place"
    NEW_BASE_URL = "https://places.googleapis.com/v1/places"

    def __init__(
        self,
        api_key: str,
        api_version: Literal["classic", "v1"] = "classic",
        timeout: int = 30,
    ):
        self.api_key = api_key
        self.api_version = api_version
        self.timeout = timeout
        self._session = requests.Session()

    @property
    def use_new_api(self) -> bool:
        return self.api_version == "v1"

    def text_search(
        self,
        query: str,
        location: Location | None = None,
        radius: int = 10000,
    ) -> list[dict[str, Any]]:
        """Search places by text query."""
        if self.use_new_api:
            return self._text_search_v1(query, location, radius)
        return self._text_search_classic(query, location, radius)

    def _text_search_classic(
        self,
        query: str,
        location: Location | None = None,
        radius: int = 10000,
    ) -> list[dict[str, Any]]:
        """Text search using classic API."""
        params: dict[str, Any] = {
            "query": query,
            "key": self.api_key,
        }

        if location:
            params["location"] = f"{location.lat},{location.lng}"
            params["radius"] = radius

        try:
            response = self._session.get(
                f"{self.OLD_BASE_URL}/textsearch/json",
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json().get("results", [])
        except Exception as e:
            print(f"Error in text search (classic API): {e}")
            return []

    def _text_search_v1(
        self,
        query: str,
        location: Location | None = None,
        radius: int = 5000,
    ) -> list[dict[str, Any]]:
        """Text search using v1 API."""
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "places.id,places.displayName,places.formattedAddress,"
                "places.location,places.rating,places.types,places.priceLevel,"
                "places.businessStatus,places.userRatingCount"
            ),
        }

        data: dict[str, Any] = {
            "textQuery": query,
            "maxResultCount": 20,
        }

        if location:
            data["locationRestriction"] = {
                "circle": {
                    "center": {"latitude": location.lat, "longitude": location.lng},
                    "radius": radius,
                }
            }

        try:
            response = self._session.post(
                f"{self.NEW_BASE_URL}:searchText",
                headers=headers,
                json=data,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                places = response.json().get("places", [])
                return self._convert_v1_to_classic_format(places)
            else:
                print(f"Error in v1 API: {response.status_code} - {response.text}")
                return []
        except Exception as e:
            print(f"Error in text search (v1 API): {e}")
            return []

    def nearby_search(
        self,
        location: Location,
        place_type: str,
        radius: int = 5000,
    ) -> list[dict[str, Any]]:
        """Search for nearby places by type."""
        if self.use_new_api:
            return self._nearby_search_v1(location, [place_type], radius)
        return self._nearby_search_classic(location, place_type, radius)

    def _nearby_search_classic(
        self,
        location: Location,
        place_type: str,
        radius: int = 5000,
    ) -> list[dict[str, Any]]:
        """Nearby search using classic API."""
        params = {
            "location": f"{location.lat},{location.lng}",
            "radius": radius,
            "type": place_type,
            "key": self.api_key,
        }

        try:
            response = self._session.get(
                f"{self.OLD_BASE_URL}/nearbysearch/json",
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json().get("results", [])
        except Exception as e:
            print(f"Error in nearby search (classic API): {e}")
            return []

    def _nearby_search_v1(
        self,
        location: Location,
        included_types: list[str],
        radius: int = 5000,
    ) -> list[dict[str, Any]]:
        """Nearby search using v1 API."""
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "places.id,places.displayName,places.formattedAddress,"
                "places.location,places.rating,places.types,places.priceLevel,"
                "places.userRatingCount"
            ),
        }

        data = {
            "includedTypes": included_types,
            "maxResultCount": 20,
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": location.lat, "longitude": location.lng},
                    "radius": radius,
                }
            },
        }

        try:
            response = self._session.post(
                f"{self.NEW_BASE_URL}:searchNearby",
                headers=headers,
                json=data,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                places = response.json().get("places", [])
                return self._convert_v1_to_classic_format(places)
            else:
                print(
                    f"Error in v1 nearby API: {response.status_code} - {response.text}"
                )
                return []
        except Exception as e:
            print(f"Error in nearby search (v1 API): {e}")
            return []

    def get_place_details(self, place_id: str) -> dict[str, Any] | None:
        """Get detailed information about a place."""
        if self.use_new_api:
            return self._get_place_details_v1(place_id)
        return self._get_place_details_classic(place_id)

    def _get_place_details_classic(self, place_id: str) -> dict[str, Any] | None:
        """Get place details using classic API."""
        params = {
            "place_id": place_id,
            "fields": (
                "name,formatted_address,formatted_phone_number,website,"
                "rating,user_ratings_total,reviews,opening_hours,photos,price_level"
            ),
            "key": self.api_key,
        }

        try:
            response = self._session.get(
                f"{self.OLD_BASE_URL}/details/json",
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json().get("result")
        except Exception as e:
            print(f"Error getting details (classic API): {e}")
            return None

    def _get_place_details_v1(self, place_id: str) -> dict[str, Any] | None:
        """Get place details using v1 API."""
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "id,displayName,formattedAddress,nationalPhoneNumber,"
                "websiteUri,rating,userRatingCount,reviews,regularOpeningHours,photos,priceLevel"
            ),
        }

        try:
            response = self._session.get(
                f"{self.NEW_BASE_URL}/{place_id}",
                headers=headers,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                place = response.json()
                return self._convert_details_v1_to_classic(place)
            else:
                print(
                    f"Error in v1 details API: {response.status_code} - {response.text}"
                )
                return None
        except Exception as e:
            print(f"Error getting details (v1 API): {e}")
            return None

    def _convert_v1_to_classic_format(self, places: list[dict]) -> list[dict[str, Any]]:
        """Convert v1 API response format to classic format for compatibility."""
        converted = []

        for place in places:
            converted.append(
                {
                    "place_id": place.get("id", ""),
                    "name": place.get("displayName", {}).get("text", ""),
                    "formatted_address": place.get("formattedAddress", ""),
                    "rating": place.get("rating", 0),
                    "user_ratings_total": place.get("userRatingCount", 0),
                    "types": place.get("types", []),
                    "price_level": place.get("priceLevel", ""),
                    "business_status": place.get("businessStatus", ""),
                    "geometry": {
                        "location": {
                            "lat": place.get("location", {}).get("latitude", 0),
                            "lng": place.get("location", {}).get("longitude", 0),
                        }
                    },
                }
            )

        return converted

    def _convert_details_v1_to_classic(self, place: dict) -> dict[str, Any]:
        """Convert v1 place details to classic format."""
        return {
            "name": place.get("displayName", {}).get("text", ""),
            "formatted_address": place.get("formattedAddress", ""),
            "formatted_phone_number": place.get("nationalPhoneNumber", ""),
            "website": place.get("websiteUri", ""),
            "rating": place.get("rating", 0),
            "user_ratings_total": place.get("userRatingCount", 0),
            "reviews": place.get("reviews", []),
            "opening_hours": place.get("regularOpeningHours", {}),
            "photos": place.get("photos", []),
            "price_level": place.get("priceLevel"),
        }

    def close(self):
        """Close the HTTP session."""
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
