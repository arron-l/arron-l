from __future__ import annotations
import json
from typing import List
from .models import Vendor, VendorCatalog


def load_vendors_from_json(path: str) -> VendorCatalog:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    vendors: List[Vendor] = [Vendor(**item) for item in data]
    return VendorCatalog(vendors=vendors)
