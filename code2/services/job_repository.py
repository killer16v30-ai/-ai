"""필터 조건 → Supabase PostgREST 쿼리."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from supabase import Client

from config import DATE_PRESET_OPTIONS, TABLE_PUBLIC_JOBS
from models.filters import JobFilters


class JobRepositoryError(Exception):
    """DB 조회 실패."""


@dataclass
class JobQueryResult:
    """필터 적용 후 조회 결과."""

    rows: list[dict[str, Any]]
    total_count: int
    page: int
    page_size: int
    warnings: list[str] = field(default_factory=list)

    @property
    def total_pages(self) -> int:
        if self.page_size <= 0:
            return 1
        return max(1, math.ceil(self.total_count / self.page_size))


def resolve_date_range(filters: JobFilters) -> tuple[date | None, date | None]:
    """
    공고 시작일(pbanc_bgng_ymd) 기준 조회 범위 계산.
    '최근 N일' = 오늘-N일 ~ 오늘
    """
    today = date.today()
    preset = filters.date_preset

    if preset == "직접 선택":
        return filters.date_from, filters.date_to

    days = DATE_PRESET_OPTIONS.get(preset)
    if days is None or preset == "전체":
        return None, None

    if isinstance(days, int):
        return today - timedelta(days=days), today

    return filters.date_from, filters.date_to


def _apply_filters(query: Any, filters: JobFilters) -> Any:
    """PostgREST 빌더에 필터 체인."""
    date_from, date_to = resolve_date_range(filters)

    if date_from:
        query = query.gte("pbanc_bgng_ymd", date_from.isoformat())
    if date_to:
        query = query.lte("pbanc_bgng_ymd", date_to.isoformat())

    # 마감된 공고 제외: 접수 마감일이 오늘 이후인 공고만
    if filters.exclude_closed:
        query = query.gte("pbanc_end_ymd", date.today().isoformat())

    if filters.inst_types:
        query = query.in_("inst_type", filters.inst_types)

    if filters.regions:
        # 근무지에 '서울' 또는 '부산' 포함 (OR)
        or_parts = [f"work_rgn_nm_lst.ilike.%{r}%" for r in filters.regions]
        query = query.or_(",".join(or_parts))

    if filters.hire_types:
        or_parts = [f"hire_type_nm_lst.ilike.%{h}%" for h in filters.hire_types]
        query = query.or_(",".join(or_parts))

    keyword = filters.keyword.strip()
    if keyword:
        safe = keyword.replace(",", " ")
        query = query.or_(
            f"recrut_pbanc_ttl.ilike.%{safe}%,"
            f"description.ilike.%{safe}%,"
            f"aply_qlfc_cn.ilike.%{safe}%"
        )

    return query


def query_jobs(
    client: Client,
    filters: JobFilters,
    *,
    for_recommendation: bool = False,
) -> JobQueryResult:
    """
    필터에 맞는 공고만 조회 (전체 10만 건 로드 없음).

    for_recommendation=True: page 무시, recommend_limit 건만 0번째부터
    for_recommendation=False: page/page_size 로 목록 페이지네이션
    """
    warnings: list[str] = []
    page = max(1, filters.page)
    page_size = max(1, filters.page_size)
    limit = filters.recommend_limit if for_recommendation else page_size
    offset = 0 if for_recommendation else (page - 1) * page_size

    try:
        query = (
            client.table(TABLE_PUBLIC_JOBS)
            .select("*", count="exact")
            .order("pbanc_bgng_ymd", desc=True)
        )
        query = _apply_filters(query, filters)

        end = offset + limit - 1
        response = query.range(offset, end).execute()
    except Exception as e:
        raise JobRepositoryError(
            f"Supabase 조회 실패: {e}. "
            f"`sql/001_public_jobs.sql` 적용 및 `scripts/sync_public_jobs.py` 실행 여부를 확인하세요."
        ) from e

    rows = response.data or []
    total = response.count if response.count is not None else len(rows)

    if for_recommendation and total > limit:
        warnings.append(
            f"조건에 맞는 공고 {total:,}건 중 상위 {limit:,}건만 AI 추천에 사용합니다."
        )

    return JobQueryResult(
        rows=rows,
        total_count=total or 0,
        page=page,
        page_size=page_size,
        warnings=warnings,
    )


def get_table_row_count(client: Client) -> int:
    """DB 전체 적재 건수 (필터 없음)."""
    try:
        resp = (
            client.table(TABLE_PUBLIC_JOBS)
            .select("id", count="exact")
            .limit(1)
            .execute()
        )
        return int(resp.count or 0)
    except Exception:
        return 0


def get_latest_job_date(client: Client) -> str | None:
    """DB에 적재된 가장 최신 공고 시작일 (데이터 신선도 확인용)."""
    try:
        resp = (
            client.table(TABLE_PUBLIC_JOBS)
            .select("pbanc_bgng_ymd")
            .order("pbanc_bgng_ymd", desc=True)
            .limit(1)
            .execute()
        )
        if resp.data:
            return resp.data[0].get("pbanc_bgng_ymd")
    except Exception:
        pass
    return None
