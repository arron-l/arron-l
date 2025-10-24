from __future__ import annotations
import os
from typing import List, Optional
from openai import OpenAI
from pydantic import BaseModel, Field
from .models import VendorCatalog, UserPreferences, Itinerary, ItineraryItem


class StructuredItineraryItem(BaseModel):
    start_hour: int = Field(ge=0, le=23)
    duration_hours: int = Field(ge=1, le=8)
    vendor_id: str
    notes: Optional[str] = None


class StructuredItinerary(BaseModel):
    items: List[StructuredItineraryItem]


SYSTEM_PROMPT = (
    "You are a travel concierge. Build a day itinerary from provided vendors.\n"
    "Rules:\n"
    "- Use only vendor IDs provided.\n"
    "- Respect hours, budget, and avoid tags when mentioned.\n"
    "- Aim for breakfast, morning activity, lunch, afternoon activity, dinner, and evening.\n"
    "- Ensure total time fits between start and end hours.\n"
)


class GPTPlanner:
    def __init__(self, catalog: VendorCatalog, model: str = "gpt-4o-mini"):
        self.catalog = catalog
        self.model = model
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    def plan(self, prefs: UserPreferences) -> Itinerary:
        vendor_brief = [
            {
                "id": v.id,
                "name": v.name,
                "category": v.category,
                "price": v.price_level,
                "rating": v.rating,
                "open": v.open_hour,
                "close": v.close_hour,
                "tags": v.tags,
            }
            for v in self.catalog.vendors
            if v.city.lower() == prefs.city.lower()
        ]

        if not vendor_brief:
            return Itinerary(city=prefs.city, date=prefs.date, items=[], total_estimated_minutes=0)

        prefs_payload = prefs.model_dump()
        response = self.client.responses.parse(
            model=self.model,
            reasoning={"effort": "medium"},
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Here are the vendors and my preferences."},
                        {"type": "input_text", "text": str({
                            "vendors": vendor_brief,
                            "preferences": prefs_payload,
                        })},
                    ],
                },
            ],
            text_format=StructuredItinerary,
        )

        structured: Optional[StructuredItinerary] = response.output_parsed  # type: ignore[attr-defined]
        itinerary = Itinerary(city=prefs.city, date=prefs.date)

        if not structured:
            return itinerary

        # Build itinerary items from structured output
        for item in structured.items:
            vendor = next((v for v in self.catalog.vendors if v.id == item.vendor_id), None)
            if not vendor:
                continue
            itinerary.add_item(start_hour=item.start_hour, vendor=vendor, duration_hours=item.duration_hours, notes=item.notes)

        return itinerary
