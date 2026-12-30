"""
Wire marketplace sources for lead generation.

Platforms:
- IndiaMART (indiamart.com) — B2B suppliers, phone via supplier profiles
- Back Market Italy (backmarket.it) — refurbished phones, tablets, laptops
- Swappie (swappie.com/it-en) — refurbished iPhones, trade-in pricing
- Recommerce (tradein.recommerce.com) — Amazon Italy trade-in programme
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

MAX_SUPPLIER_PROFILES = int(os.getenv("WIRE_MAX_SUPPLIER_PROFILES", "12"))
MAX_SEARCH_QUERIES = int(os.getenv("WIRE_MAX_SEARCH_QUERIES", "4"))
MAX_RECOMMERCE_PRODUCT_DETAILS = int(os.getenv("WIRE_MAX_RECOMMERCE_PRODUCTS", "5"))


@dataclass(frozen=True)
class MarketplaceInfo:
    key: str
    name: str
    url: str
    description: str
    wire_catalog: str


INDIAMART = MarketplaceInfo(
    key="indiamart",
    name="IndiaMART",
    url="https://www.indiamart.com",
    description="India's largest B2B marketplace — suppliers with phone numbers",
    wire_catalog="indiamart",
)

BACK_MARKET = MarketplaceInfo(
    key="backmarket",
    name="Back Market Italy",
    url="https://www.backmarket.it",
    description="Refurbished smartphones, tablets, and laptops (EU)",
    wire_catalog="backmarket",
)

SWAPPIE = MarketplaceInfo(
    key="swappie",
    name="Swappie",
    url="https://swappie.com/it-en",
    description="Buy & sell refurbished iPhones (Italy)",
    wire_catalog="swappie",
)

RECOMMERCE = MarketplaceInfo(
    key="recommerce",
    name="Recommerce",
    url="https://tradein.recommerce.com",
    description="Amazon Italy trade-in for phones, tablets, laptops, consoles",
    wire_catalog="recommerce",
)

ALL_MARKETPLACES: list[MarketplaceInfo] = [
    INDIAMART,
    BACK_MARKET,
    SWAPPIE,
    RECOMMERCE,
]

# IndiaMART search
INDIAMART_CITIES = ["Mumbai", "Delhi", "Bengaluru", "Chennai", "Hyderabad"]

INDIAMART_DEFAULT_QUERIES = [
    "refurbished smartphone",
    "used iphone",
    "refurbished laptop",
    "refurbished tablet",
    "wholesale mobile phone",
]

# Back Market Italy — kebab-case slugs
BACKMARKET_SLUGS = [
    "iphone-16",
    "iphone-15",
    "iphone-14",
    "iphone-13",
    "ipad-air",
    "ipad-pro",
    "macbook-air",
    "macbook-pro",
    "samsung-galaxy-s24",
    "samsung-galaxy-s23",
]

# Swappie — exact model names
SWAPPIE_MODELS = [
    "iPhone 16",
    "iPhone 15",
    "iPhone 14",
    "iPhone 13",
    "iPhone 12",
    "iPhone SE",
]

SWAPPIE_LOCALE = "it-en"
SWAPPIE_COUNTRY = "IT"

# Recommerce / Amazon Italy trade-in
RECOMMERCE_SEARCHES: list[dict[str, str]] = [
    {"search": "iPhone 15", "device_type": "mobile"},
    {"search": "iPhone 14", "device_type": "mobile"},
    {"search": "Samsung Galaxy S24", "device_type": "mobile"},
    {"search": "iPad", "device_type": "tablet"},
    {"search": "MacBook", "device_type": "macbook"},
]

RECOMMERCE_DEVICE_TYPES = ["mobile", "tablet", "macbook"]


def search_queries_for_business(business: str) -> list[str]:
    """Map user business input to IndiaMART search queries."""
    b = business.lower().strip()
    electronics_keys = (
        "phone",
        "iphone",
        "electronics",
        "refurb",
        "laptop",
        "tablet",
        "marketplace",
        "swappie",
        "back market",
        "backmarket",
        "indiamart",
        "recommerce",
        "trade-in",
        "trade in",
        "smartphone",
        "mobile",
    )
    if any(k in b for k in electronics_keys):
        return INDIAMART_DEFAULT_QUERIES[:MAX_SEARCH_QUERIES]
    return [business, f"{business} supplier", f"{business} wholesale"][:MAX_SEARCH_QUERIES]
