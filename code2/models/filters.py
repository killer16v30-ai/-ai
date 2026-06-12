"""사이드바 필터 → Supabase 쿼리에 쓰는 조건 객체."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass
class JobFilters:
    """
    사용자가 사이드바에서 고른 조건.

    date_preset: DATE_PRESET_OPTIONS 키 (예: '최근 1개월', '직접 선택')
    date_from / date_to: 공고 시작일(pbanc_bgng_ymd) 기준 범위
    exclude_closed: 접수 마감일(pbanc_end_ymd)이 지난 공고 제외
    regions: 근무지 문자열에 포함 검색 (OR)
    inst_types: inst_type 컬럼 in (...)
    hire_types: hire_type_nm_lst ilike (OR)
    keyword: 제목·설명·자격 요건 통합 검색
    page / page_size: 목록 페이지네이션
    recommend_limit: AI 추천 시 최대 조회 건수 (필터 동일, page 무시)
    """

    date_preset: str = "전체"
    date_from: date | None = None
    date_to: date | None = None
    exclude_closed: bool = False
    regions: list[str] = field(default_factory=list)
    inst_types: list[str] = field(default_factory=list)
    hire_types: list[str] = field(default_factory=list)
    keyword: str = ""
    page: int = 1
    page_size: int = 30
    recommend_limit: int = 500

    def has_any_filter(self) -> bool:
        """날짜·지역·기관·채용·키워드 중 하나라도 설정됐는지."""
        return bool(
            self.date_from
            or self.date_to
            or self.date_preset not in ("전체", "")
            or self.exclude_closed
            or self.regions
            or self.inst_types
            or self.hire_types
            or self.keyword.strip()
        )
