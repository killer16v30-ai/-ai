"""공공데이터 API (DB sync 스크립트 전용 — 앱 런타임에서는 사용 안 함)."""

from __future__ import annotations

import json
from typing import Any

import requests

from config import API_BASE_URL, API_LIST_PATH


class PublicDataApiError(Exception):
    pass


def fetch_recruitment_page(
    service_key: str,
    page_no: int,
    num_of_rows: int,
) -> tuple[list[dict[str, Any]], int]:
    """한 페이지 JSON → (items, totalCount)."""
    params = {
        "serviceKey": service_key,
        "pageNo": page_no,
        "numOfRows": num_of_rows,
        "resultType": "json",
    }
    url = f"{API_BASE_URL}{API_LIST_PATH}"
    response = requests.get(url, params=params, timeout=30)
    if response.status_code != 200:
        raise PublicDataApiError(f"HTTP {response.status_code}: {response.text[:200]}")

    data = response.json()
    if data.get("resultCode") != 200:
        raise PublicDataApiError(data.get("resultMsg", "API 오류"))

    items = data.get("result") or []
    total = int(data.get("totalCount", len(items)))
    return items, total
