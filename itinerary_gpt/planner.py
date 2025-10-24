from __future__ import annotations
from typing import List
from .models import Vendor, VendorCatalog, UserPreferences, Itinerary


class HeuristicPlanner:
    """Simple rule-based planner as a fallback.

    Strategy:
    - Try to pick: breakfast/coffee, morning activity, lunch, afternoon activity, dinner, evening/bar
    - Respect start/end hours and vendor hours when available
    - Prefer vendors with higher ratings, then lower price, then arbitrary
    - Honor budget cap and avoid tags
    """

    canonical_slots = [
        ("breakfast", 1),
        ("activity", 2),
        ("lunch", 1),
        ("activity", 2),
        ("dinner", 2),
        ("bar", 2),
    ]

    category_mapping = {
        "breakfast": ["breakfast", "coffee", "brunch"],
        "lunch": ["lunch"],
        "dinner": ["dinner"],
        "bar": ["bar", "drinks", "nightlife"],
        "activity": ["museum", "park", "tour", "activity", "gallery", "landmark"],
    }

    def __init__(self, catalog: VendorCatalog):
        self.catalog = catalog

    def _is_open(self, vendor: Vendor, hour: int) -> bool:
        if vendor.open_hour is None or vendor.close_hour is None:
            return True
        if vendor.open_hour <= vendor.close_hour:
            return vendor.open_hour <= hour < vendor.close_hour
        # overnight
        return hour >= vendor.open_hour or hour < vendor.close_hour

    def _score(self, vendor: Vendor, budget: int | None) -> tuple:
        rating = vendor.rating or 0
        price = vendor.price_level or 1
        price_penalty = (price - (budget or price)) * 0.1
        return (rating - price_penalty, -price)

    def _select_for_category(self, categories: List[str], hour: int, prefs: UserPreferences) -> Vendor | None:
        pool = [
            v
            for v in self.catalog.vendors
            if v.city.lower() == prefs.city.lower() and v.category.lower() in categories
        ]
        if prefs.budget_level is not None:
            pool = [v for v in pool if v.price_level is None or v.price_level <= prefs.budget_level]
        if prefs.avoid_tags:
            avoid = set(t.lower() for t in prefs.avoid_tags)
            pool = [v for v in pool if not any(t.lower() in avoid for t in v.tags)]
        if prefs.must_include_tags:
            must = set(t.lower() for t in prefs.must_include_tags)
            pool = [v for v in pool if any(t.lower() in must for t in v.tags)]

        pool = [v for v in pool if self._is_open(v, hour)]
        if not pool:
            return None
        pool.sort(key=lambda v: self._score(v, prefs.budget_level), reverse=True)
        return pool[0]

    def plan(self, prefs: UserPreferences) -> Itinerary:
        day = Itinerary(city=prefs.city, date=prefs.date)
        current_hour = prefs.start_hour

        for slot_category, duration in self.canonical_slots:
            if current_hour + duration > prefs.end_hour:
                break
            allowed_categories = self.category_mapping[slot_category]
            if prefs.interests:
                # If user specified interests, intersect
                interests = set(c.lower() for c in prefs.interests)
                allowed_categories = [c for c in allowed_categories if c in interests]
                if not allowed_categories:
                    allowed_categories = self.category_mapping[slot_category]

            vendor = self._select_for_category(allowed_categories, current_hour, prefs)
            if vendor:
                day.add_item(start_hour=current_hour, vendor=vendor, duration_hours=duration)
            current_hour += duration

        return day
