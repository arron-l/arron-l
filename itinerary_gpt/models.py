from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel, Field


class Vendor(BaseModel):
    id: str
    name: str
    category: str  # e.g., breakfast, museum, lunch, activity, dinner, bar
    city: str
    neighborhood: Optional[str] = None
    price_level: Optional[int] = Field(default=None, ge=1, le=4)  # 1-4
    rating: Optional[float] = Field(default=None, ge=0, le=5)
    duration_minutes: Optional[int] = Field(default=None, gt=0)
    open_hour: Optional[int] = Field(default=None, ge=0, le=23)  # 24h clock
    close_hour: Optional[int] = Field(default=None, ge=0, le=23)
    tags: List[str] = Field(default_factory=list)


class VendorCatalog(BaseModel):
    vendors: List[Vendor]

    def by_city(self, city: str) -> "VendorCatalog":
        return VendorCatalog(vendors=[v for v in self.vendors if v.city.lower() == city.lower()])

    def by_category(self, category: str) -> List[Vendor]:
        return [v for v in self.vendors if v.category.lower() == category.lower()]

    def filter(self, *, categories: Optional[List[str]] = None, price_max: Optional[int] = None) -> List[Vendor]:
        result = self.vendors
        if categories:
            categories_lower = {c.lower() for c in categories}
            result = [v for v in result if v.category.lower() in categories_lower]
        if price_max is not None:
            result = [v for v in result if v.price_level is None or v.price_level <= price_max]
        return result


class UserPreferences(BaseModel):
    city: str
    date: Optional[str] = None  # ISO date
    start_hour: int = 9
    end_hour: int = 21
    budget_level: Optional[int] = Field(default=None, ge=1, le=4)
    interests: List[str] = Field(default_factory=list)  # categories
    must_include_tags: List[str] = Field(default_factory=list)
    avoid_tags: List[str] = Field(default_factory=list)


class ItineraryItem(BaseModel):
    time_slot: str  # e.g., 09:00-10:30
    vendor_id: str
    vendor_name: str
    category: str
    notes: Optional[str] = None


class Itinerary(BaseModel):
    city: str
    date: Optional[str] = None
    items: List[ItineraryItem] = Field(default_factory=list)
    total_estimated_minutes: int = 0

    @staticmethod
    def format_slot(start: int, duration: int) -> str:
        end = start + duration
        return f"{start:02d}:00-{end:02d}:00"

    def add_item(self, *, start_hour: int, vendor: Vendor, duration_hours: int = 1, notes: Optional[str] = None):
        slot = self.format_slot(start_hour, duration_hours)
        self.items.append(
            ItineraryItem(
                time_slot=slot,
                vendor_id=vendor.id,
                vendor_name=vendor.name,
                category=vendor.category,
                notes=notes,
            )
        )
        self.total_estimated_minutes += duration_hours * 60
