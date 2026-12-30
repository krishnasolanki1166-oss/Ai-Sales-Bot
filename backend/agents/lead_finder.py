from __future__ import annotations

import json
import logging
import os
from typing import Any

from agents.marketplace_config import (
    ALL_MARKETPLACES,
    BACKMARKET_SLUGS,
    INDIAMART_CITIES,
    MAX_RECOMMERCE_PRODUCT_DETAILS,
    MAX_SUPPLIER_PROFILES,
    RECOMMERCE_SEARCHES,
    SWAPPIE_COUNTRY,
    SWAPPIE_LOCALE,
    SWAPPIE_MODELS,
    search_queries_for_business,
)
from services.wire_client import WireClient
from utils.email_parser import extract_email, extract_phone
from utils.wire_data import unwrap_wire_data

logger = logging.getLogger(__name__)

INCLUDE_LEGACY = os.getenv("WIRE_INCLUDE_LEGACY", "false").lower() == "true"
REDDIT_KEYWORDS = ["mortgage", "first home", "buying house", "real estate", "home loan"]
ZILLOW_MARKETS = ["Austin TX", "Phoenix AZ", "Denver CO"]
MAX_LISTINGS_PER_MARKET = 10


class LeadFinder:
    """Discover leads from all configured Wire marketplaces."""

    def __init__(self, wire: WireClient | None = None):
        self.wire = wire or WireClient()

    def find(self, business: str) -> list[dict[str, Any]]:
        leads: list[dict[str, Any]] = []
        seen: set[str] = set()

        logger.info("Searching IndiaMART…")
        self._find_indiamart(leads, seen, business)

        logger.info("Searching Back Market Italy…")
        self._find_backmarket(leads, seen)

        logger.info("Searching Swappie…")
        self._find_swappie(leads, seen)

        logger.info("Searching Recommerce…")
        self._find_recommerce(leads, seen)

        if INCLUDE_LEGACY:
            logger.info("Searching legacy sources (Reddit/Zillow)…")
            self._find_reddit(leads, seen)
            self._find_zillow(leads, seen)

        logger.info("Lead finder: %s unique leads across %s marketplaces", len(leads), 4)
        return leads

    @staticmethod
    def list_marketplaces() -> list[dict[str, str]]:
        return [
            {
                "key": m.key,
                "name": m.name,
                "url": m.url,
                "description": m.description,
                "wire_catalog": m.wire_catalog,
            }
            for m in ALL_MARKETPLACES
        ]

    # ── IndiaMART ─────────────────────────────────────────────────────────────

    def _find_indiamart(
        self, leads: list[dict[str, Any]], seen: set[str], business: str
    ) -> None:
        queries = search_queries_for_business(business)
        supplier_aliases: dict[str, dict[str, Any]] = {}

        for query in queries:
            for city in INDIAMART_CITIES:
                job = self.wire.indiamart_search(query, city=city)
                data = unwrap_wire_data(job)
                if not isinstance(data, dict):
                    continue
                for offer in data.get("offers") or []:
                    if not isinstance(offer, dict):
                        continue
                    supplier = offer.get("supplier") or {}
                    alias = supplier.get("alias")
                    if not alias or alias in supplier_aliases:
                        continue
                    supplier_aliases[alias] = {"offer": offer, "query": query, "city": city}
                    if len(supplier_aliases) >= MAX_SUPPLIER_PROFILES:
                        break
                if len(supplier_aliases) >= MAX_SUPPLIER_PROFILES:
                    break
            if len(supplier_aliases) >= MAX_SUPPLIER_PROFILES:
                break

        for alias, ctx in list(supplier_aliases.items())[:MAX_SUPPLIER_PROFILES]:
            profile_job = self.wire.indiamart_supplier_profile(alias)
            lead = _normalize_indiamart_supplier(
                unwrap_wire_data(profile_job), ctx, alias=alias
            )
            _add_unique(leads, seen, lead)

    # ── Back Market Italy ─────────────────────────────────────────────────────

    def _find_backmarket(self, leads: list[dict[str, Any]], seen: set[str]) -> None:
        for slug in BACKMARKET_SLUGS:
            job = self.wire.backmarket_resale_prices(slug)
            data = unwrap_wire_data(job)
            if not isinstance(data, dict):
                continue
            for lead in _normalize_backmarket_leads(data, slug=slug):
                _add_unique(leads, seen, lead)

    # ── Swappie ─────────────────────────────────────────────────────────────

    def _find_swappie(self, leads: list[dict[str, Any]], seen: set[str]) -> None:
        for model in SWAPPIE_MODELS:
            resale_job = self.wire.swappie_resale_prices(model, locale=SWAPPIE_LOCALE)
            resale_data = unwrap_wire_data(resale_job)
            if isinstance(resale_data, dict):
                lead = _normalize_swappie_resale(resale_data, model=model)
                _add_unique(leads, seen, lead)

            trade_job = self.wire.swappie_trade_in_prices(
                model, country=SWAPPIE_COUNTRY
            )
            trade_data = unwrap_wire_data(trade_job)
            if isinstance(trade_data, dict):
                for lead in _normalize_swappie_trade_in_leads(trade_data, model=model):
                    _add_unique(leads, seen, lead)

    # ── Recommerce ──────────────────────────────────────────────────────────

    def _find_recommerce(self, leads: list[dict[str, Any]], seen: set[str]) -> None:
        product_ids_seen: set[int] = set()

        for search_cfg in RECOMMERCE_SEARCHES:
            query = search_cfg["search"]
            device_type = search_cfg.get("device_type", "mobile")

            search_job = self.wire.recommerce_trade_in_search(
                query, device_type=device_type
            )
            search_data = unwrap_wire_data(search_job)
            if not isinstance(search_data, dict):
                continue

            products = search_data.get("products") or []
            for product in products:
                if not isinstance(product, dict):
                    continue
                lead = _normalize_recommerce_search_product(product, query=query)
                _add_unique(leads, seen, lead)

                pid = product.get("product_id")
                if pid is None or pid in product_ids_seen:
                    continue
                if len(product_ids_seen) >= MAX_RECOMMERCE_PRODUCT_DETAILS:
                    continue

                product_ids_seen.add(int(pid))
                detail_job = self.wire.recommerce_trade_in_prices(pid)
                detail_data = unwrap_wire_data(detail_job)
                if isinstance(detail_data, dict):
                    detail_lead = _normalize_recommerce_detail(detail_data, query=query)
                    _add_unique(leads, seen, detail_lead)

    # ── Legacy ──────────────────────────────────────────────────────────────

    def _find_reddit(self, leads: list[dict[str, Any]], seen: set[str]) -> None:
        for keyword in REDDIT_KEYWORDS[:3]:
            job = self.wire.reddit_search(keyword, limit=10, time_filter="month")
            if job:
                for raw in _extract_reddit_posts(job):
                    _add_unique(leads, seen, _normalize_reddit_post(raw, keyword=keyword))

    def _find_zillow(self, leads: list[dict[str, Any]], seen: set[str]) -> None:
        for market in ZILLOW_MARKETS[:2]:
            location_job = self.wire.zillow_location_search(market)
            if not location_job:
                continue
            region_id = _first_region_id(location_job)
            if not region_id:
                continue
            listings_job = self.wire.zillow_search_listings(region_id)
            if not listings_job:
                continue
            for listing in _extract_zillow_listings(listings_job)[:MAX_LISTINGS_PER_MARKET]:
                _add_unique(leads, seen, _normalize_zillow_listing(listing, market=market))


# ── Helpers ─────────────────────────────────────────────────────────────────


def _add_unique(
    leads: list[dict[str, Any]],
    seen: set[str],
    lead: dict[str, Any] | None,
) -> bool:
    if not lead:
        return False
    key = lead.get("wire_external_id") or f"{lead['source']}::{lead.get('title', '')}"
    if key in seen:
        return False
    seen.add(key)
    leads.append(lead)
    return True


def _contact_fields_from_text(*parts: str) -> tuple[str, str | None]:
    text = "\n".join(p for p in parts if p)
    return extract_email(text) or "", extract_phone(text)


# ── IndiaMART normalizers ───────────────────────────────────────────────────


def _normalize_indiamart_supplier(
    profile: Any,
    ctx: dict[str, Any],
    *,
    alias: str,
) -> dict[str, Any] | None:
    if not isinstance(profile, dict):
        offer = ctx.get("offer") or {}
        return _normalize_indiamart_offer_only(offer, ctx, alias=alias)

    company = profile.get("company") or {}
    name = company.get("name") or alias
    phone = company.get("telephone") or company.get("mobile")
    if phone:
        phone = str(phone).strip()

    text_blob = json.dumps(profile)
    email, phone_parsed = _contact_fields_from_text(text_blob)
    if not phone:
        phone = phone_parsed

    offer = ctx.get("offer") or {}
    city = company.get("city") or ctx.get("city") or ""

    return {
        "source": "IndiaMART",
        "wire_external_id": f"indiamart:{alias}",
        "title": f"{name} — {str(company.get('biz_title', 'B2B Supplier'))[:80]}",
        "content": (
            f"B2B supplier on IndiaMART ({city}). "
            f"Product: {offer.get('title', '')}. "
            f"{str(company.get('summary', ''))[:500]}"
        ),
        "email": email,
        "phone": phone,
        "company": name,
        "sender_name": name,
        "metadata": {
            "marketplace": "indiamart.com",
            "company_alias": alias,
            "profile_url": profile.get("url"),
            "city": city,
            "gst_verified": (profile.get("gst") or {}).get("verified"),
            "search_query": ctx.get("query"),
        },
    }


def _normalize_indiamart_offer_only(
    offer: dict[str, Any], ctx: dict[str, Any], *, alias: str
) -> dict[str, Any] | None:
    supplier = offer.get("supplier") or {}
    name = supplier.get("name") or "IndiaMART Supplier"
    text = json.dumps(offer)
    email, phone = _contact_fields_from_text(text)
    return {
        "source": "IndiaMART",
        "wire_external_id": f"indiamart:{alias}",
        "title": f"{name} — {offer.get('title', 'Listing')}",
        "content": f"Price: {offer.get('price_display', 'N/A')}. {offer.get('title', '')}",
        "email": email,
        "phone": phone,
        "company": name,
        "sender_name": name,
        "metadata": {"marketplace": "indiamart.com", "company_alias": alias},
    }


# ── Back Market normalizers ─────────────────────────────────────────────────


def _normalize_backmarket_leads(data: dict[str, Any], *, slug: str) -> list[dict[str, Any]]:
    leads: list[dict[str, Any]] = []
    product_id = data.get("product_id") or slug
    text = json.dumps(data)

    leads.append(
        {
            "source": "Back Market",
            "wire_external_id": f"backmarket:{slug}:summary",
            "title": f"Back Market Italy — {slug.replace('-', ' ').title()}",
            "content": f"Refurbished marketplace listing. {text[:1500]}",
            "email": extract_email(text) or "",
            "phone": extract_phone(text),
            "company": "Back Market Italy",
            "sender_name": "Back Market Italy",
            "metadata": {
                "marketplace": "backmarket.it",
                "slug": slug,
                "product_id": product_id,
            },
        }
    )

    for grade in data.get("grades") or []:
        if not isinstance(grade, dict):
            continue
        label = grade.get("label") or "Grade"
        price = grade.get("price")
        gid = f"backmarket:{slug}:grade:{label.lower().replace(' ', '_')}"
        leads.append(
            {
                "source": "Back Market",
                "wire_external_id": gid,
                "title": f"{slug.replace('-', ' ').title()} — {label} (€{price})",
                "content": (
                    f"Back Market Italy refurbished {slug}. "
                    f"Condition: {label}. Price: €{price} {grade.get('currency', 'EUR')}."
                ),
                "email": "",
                "phone": None,
                "company": "Back Market Italy",
                "sender_name": f"Back Market — {label}",
                "metadata": {
                    "marketplace": "backmarket.it",
                    "slug": slug,
                    "grade": label,
                    "price": price,
                },
            }
        )

    return leads


# ── Swappie normalizers ─────────────────────────────────────────────────────


def _normalize_swappie_resale(data: dict[str, Any], *, model: str) -> dict[str, Any]:
    text = json.dumps(data)
    email, phone = _contact_fields_from_text(text)
    return {
        "source": "Swappie",
        "wire_external_id": f"swappie:{model.replace(' ', '-').lower()}:resale",
        "title": f"Swappie — {model} resale prices (Italy)",
        "content": text[:2000],
        "email": email,
        "phone": phone,
        "company": "Swappie",
        "sender_name": "Swappie",
        "metadata": {"marketplace": "swappie.com", "model": model, "type": "resale"},
    }


def _normalize_swappie_trade_in_leads(
    data: dict[str, Any], *, model: str
) -> list[dict[str, Any]]:
    leads: list[dict[str, Any]] = []
    seen_conditions: set[str] = set()

    for entry in data.get("base_prices") or []:
        if not isinstance(entry, dict):
            continue
        model_name = entry.get("model_name") or model
        condition = entry.get("visual_condition") or "unknown"
        if condition in seen_conditions and len(seen_conditions) >= 5:
            continue
        seen_conditions.add(condition)

        price = entry.get("price")
        wid = f"swappie:{model_name.replace(' ', '-').lower()}:tradein:{condition.lower()}"
        leads.append(
            {
                "source": "Swappie",
                "wire_external_id": wid,
                "title": f"Swappie trade-in — {model_name} ({condition})",
                "content": (
                    f"Trade-in offer on Swappie Italy. Model: {model_name}. "
                    f"Condition: {condition}. Offer: €{price} {entry.get('currency', 'EUR')}."
                ),
                "email": "",
                "phone": None,
                "company": "Swappie",
                "sender_name": "Swappie Trade-in",
                "metadata": {
                    "marketplace": "swappie.com",
                    "model": model_name,
                    "visual_condition": condition,
                    "price": price,
                    "type": "trade_in",
                },
            }
        )

    if not leads:
        text = json.dumps(data)
        leads.append(_normalize_swappie_resale(data, model=model))

    return leads[:6]


# ── Recommerce normalizers ──────────────────────────────────────────────────


def _normalize_recommerce_search_product(
    product: dict[str, Any], *, query: str
) -> dict[str, Any]:
    pid = product.get("product_id")
    name = product.get("name") or query
    text = json.dumps(product)
    email, phone = _contact_fields_from_text(text)
    return {
        "source": "Recommerce",
        "wire_external_id": f"recommerce:search:{pid}",
        "title": f"Recommerce trade-in — {product.get('brand', '')} {name}".strip(),
        "content": (
            f"Amazon Italy trade-in via Recommerce. "
            f"Trade-in range: €{product.get('min_price')}-€{product.get('max_price')} "
            f"{product.get('currency', 'EUR')}."
        ),
        "email": email,
        "phone": phone,
        "company": "Recommerce",
        "sender_name": str(name)[:80],
        "metadata": {
            "marketplace": "tradein.recommerce.com",
            "product_id": pid,
            "search_query": query,
            "type": "search",
        },
    }


def _normalize_recommerce_detail(
    data: dict[str, Any], *, query: str
) -> dict[str, Any]:
    pid = data.get("product_id")
    name = data.get("name") or query
    text = json.dumps(data)
    email, phone = _contact_fields_from_text(text)
    return {
        "source": "Recommerce",
        "wire_external_id": f"recommerce:detail:{pid}",
        "title": f"Recommerce — {data.get('brand', '')} {name} (trade-in detail)".strip(),
        "content": (
            f"Amazon Italy / Recommerce trade-in programme. "
            f"Max trade-in value: €{data.get('max_price')} {data.get('currency', 'EUR')}. "
            f"Device type: {data.get('type', 'mobile')}."
        )[:2000],
        "email": email,
        "phone": phone,
        "company": "Recommerce / Amazon Italy",
        "sender_name": str(name)[:80],
        "metadata": {
            "marketplace": "tradein.recommerce.com",
            "product_id": pid,
            "search_query": query,
            "type": "trade_in_detail",
        },
    }


# ── Legacy normalizers ───────────────────────────────────────────────────────


def _extract_reddit_posts(job: dict[str, Any]) -> list[dict[str, Any]]:
    data = unwrap_wire_data(job)
    if isinstance(data, dict):
        for key in ("posts", "results", "children", "items"):
            value = data.get(key)
            if isinstance(value, list):
                return [p for p in value if isinstance(p, dict)]
    if isinstance(data, list):
        return [p for p in data if isinstance(p, dict)]
    return []


def _normalize_reddit_post(
    post: dict[str, Any], *, keyword: str | None = None
) -> dict[str, Any] | None:
    title = (post.get("title") or "").strip()
    if not title:
        return None
    content = (post.get("selftext") or post.get("body") or "").strip()
    text = f"{title}\n{content}"
    post_id = post.get("id") or title[:64]
    email, phone = _contact_fields_from_text(text)
    return {
        "source": "Reddit",
        "wire_external_id": f"reddit:{post_id}",
        "title": title,
        "content": content,
        "email": email,
        "phone": phone,
        "sender_name": post.get("author") or "Reddit user",
        "metadata": {"keyword": keyword},
    }


def _extract_zillow_listings(job: dict[str, Any]) -> list[dict[str, Any]]:
    data = unwrap_wire_data(job)
    if isinstance(data, dict):
        listings = data.get("listings")
        if isinstance(listings, list):
            return [item for item in listings if isinstance(item, dict)]
    return []


def _first_region_id(job: dict[str, Any]) -> str | None:
    data = unwrap_wire_data(job)
    if not isinstance(data, dict):
        return None
    for loc in data.get("locations") or []:
        if isinstance(loc, dict) and loc.get("region_id") is not None:
            return str(loc["region_id"])
    return None


def _normalize_zillow_listing(
    listing: dict[str, Any], *, market: str
) -> dict[str, Any] | None:
    address = (listing.get("address") or "").strip()
    if not address:
        return None
    price = listing.get("price")
    title = f"{address} — ${price:,}" if isinstance(price, (int, float)) else address
    text = json.dumps(listing)
    email, phone = _contact_fields_from_text(text)
    return {
        "source": "Zillow",
        "wire_external_id": f"zillow:{listing.get('zpid') or address[:64]}",
        "title": title,
        "content": f"Zillow listing in {market}.",
        "email": email,
        "phone": phone,
        "sender_name": listing.get("broker_name") or "Zillow",
        "metadata": {"market": market, "price": price},
    }
