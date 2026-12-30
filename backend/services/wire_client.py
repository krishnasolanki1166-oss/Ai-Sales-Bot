import os
import time
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("WIRE_API_KEY")
BASE_URL = "https://api.anakin.io"
POLL_INTERVAL_SEC = 2
MAX_POLL_ATTEMPTS = 90

if not API_KEY:
    raise RuntimeError("WIRE_API_KEY not found in .env")

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}


class WireJobError(Exception):
    def __init__(self, message: str, *, code: str | None = None, payload: dict | None = None):
        super().__init__(message)
        self.code = code
        self.payload = payload or {}


class WireClient:
    def run_action(self, action_id: str, params: dict) -> dict[str, Any]:
        response = requests.post(
            f"{BASE_URL}/v1/wire/task",
            headers=HEADERS,
            json={"action_id": action_id, "params": params},
            timeout=30,
        )

        if response.status_code not in (200, 202):
            raise WireJobError(
                f"Wire task submission failed ({response.status_code})",
                payload=_safe_json(response),
            )

        data = response.json()
        job_id = data.get("job_id")
        if not job_id:
            raise WireJobError("Wire response missing job_id", payload=data)

        return self.poll_job(job_id)

    def run_action_safe(self, action_id: str, params: dict) -> dict[str, Any] | None:
        try:
            result = self.run_action(action_id, params)
            if result.get("status") == "completed":
                return result
            return None
        except (WireJobError, requests.RequestException):
            return None

    def poll_job(self, job_id: str) -> dict[str, Any]:
        for _ in range(MAX_POLL_ATTEMPTS):
            response = requests.get(
                f"{BASE_URL}/v1/wire/jobs/{job_id}",
                headers=HEADERS,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            status = data.get("status")

            if status == "completed":
                return data

            if status == "failed":
                error = data.get("error") or {}
                raise WireJobError(
                    error.get("message", "Wire job failed"),
                    code=error.get("code"),
                    payload=data,
                )

            time.sleep(POLL_INTERVAL_SEC)

        raise WireJobError("Wire job timed out while polling", code="TIMEOUT")

    def reddit_search(
        self,
        query: str,
        *,
        limit: int = 25,
        sort: str = "relevance",
        time_filter: str = "month",
    ) -> dict[str, Any] | None:
        return self.run_action_safe(
            "rt_search",
            {
                "query": query,
                "limit": limit,
                "sort": sort,
                "time": time_filter,
            },
        )

    def reddit_subreddit_posts(
        self,
        subreddit: str,
        *,
        limit: int = 25,
        sort: str = "hot",
    ) -> dict[str, Any] | None:
        return self.run_action_safe(
            "rt_subreddit_posts",
            {
                "subreddit": subreddit,
                "limit": limit,
                "sort": sort,
            },
        )

    def zillow_location_search(self, query: str) -> dict[str, Any] | None:
        return self.run_action_safe("zl_location_search", {"query": query})

    def zillow_search_listings(
        self,
        region_id: str | int,
        *,
        min_price: int | None = None,
        max_price: int | None = None,
        beds: int | None = None,
    ) -> dict[str, Any] | None:
        params: dict[str, Any] = {"region_id": str(region_id)}
        if min_price is not None:
            params["min_price"] = min_price
        if max_price is not None:
            params["max_price"] = max_price
        if beds is not None:
            params["beds"] = beds
        return self.run_action_safe("zl_search_listings", params)

    def indiamart_search(
        self,
        query: str,
        *,
        city: str | None = None,
        page: int = 1,
    ) -> dict[str, Any] | None:
        params: dict[str, Any] = {"query": query, "page": page}
        if city:
            params["city"] = city
        return self.run_action_safe("idm_search", params)

    def indiamart_supplier_profile(self, company_alias: str) -> dict[str, Any] | None:
        return self.run_action_safe(
            "idm_supplier_profile",
            {"company_alias": company_alias},
        )

    def backmarket_resale_prices(self, slug: str) -> dict[str, Any] | None:
        return self.run_action_safe("backmarket_resale_prices", {"slug": slug})

    def swappie_resale_prices(
        self, model_name: str, *, locale: str = "it-en"
    ) -> dict[str, Any] | None:
        return self.run_action_safe(
            "swappie_resale_prices",
            {"model_name": model_name, "locale": locale},
        )

    def recommerce_trade_in_search(
        self, search: str, *, device_type: str = "mobile", page: int = 1
    ) -> dict[str, Any] | None:
        return self.run_action_safe(
            "recommerce_trade_in_search",
            {"search": search, "device_type": device_type, "page": page},
        )

    def swappie_trade_in_prices(
        self,
        model_name: str,
        *,
        country: str = "IT",
        storages: str | None = None,
    ) -> dict[str, Any] | None:
        params: dict[str, Any] = {"model_name": model_name, "country": country}
        if storages:
            params["storages"] = storages
        return self.run_action_safe("swappie_trade_in_prices", params)

    def recommerce_trade_in_prices(self, product_id: int | str) -> dict[str, Any] | None:
        return self.run_action_safe(
            "recommerce_trade_in_prices",
            {"product_id": int(product_id)},
        )


def _safe_json(response: requests.Response) -> dict:
    try:
        return response.json()
    except ValueError:
        return {"raw": response.text}
