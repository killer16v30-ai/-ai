"""사이드바 필터 UI → JobFilters (카드형·로고)."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from config import (
    DATE_PRESET_OPTIONS,
    DEFAULT_PAGE_SIZE,
    HIRE_TYPE_OPTIONS,
    INST_TYPE_OPTIONS,
    PAGE_SIZE_OPTIONS,
    RECOMMEND_QUERY_LIMIT,
    REGION_OPTIONS,
)
from models.filters import JobFilters
from ui.components import render_sidebar_logo


def _sidebar_filter_block():
    """사이드바 필터 카드 (Streamlit border container)."""
    return st.sidebar.container(border=True)


def render_sidebar_filters(db_total: int, latest_date: str | None = None) -> JobFilters:
    """사이드바: 로고 → DB 지표 → 필터 카드 → 페이지."""
    render_sidebar_logo()

    st.sidebar.markdown("##### 서비스 현황")
    st.sidebar.metric(
        "DB 적재 건수",
        f"{db_total:,}건" if db_total else "0건",
    )
    if latest_date:
        st.sidebar.caption(f"최신 공고일: {latest_date}")
        # 데이터가 오래되면 기간 필터(최근 1주일 등) 결과가 0건이 될 수 있음을 안내
        try:
            stale_days = (date.today() - date.fromisoformat(latest_date)).days
            if stale_days > 7:
                st.sidebar.warning(
                    f"데이터가 {stale_days}일 전 기준입니다. "
                    "`sync_public_jobs.py`를 다시 실행해 최신 공고를 적재하세요.",
                    icon="⚠️",
                )
        except ValueError:
            pass
    if db_total == 0:
        st.sidebar.warning(
            "SQL 실행 후 `sync_public_jobs.py`로 데이터를 적재하세요.",
            icon="⚠️",
        )

    st.sidebar.divider()
    st.sidebar.markdown("##### 검색 조건")

    with _sidebar_filter_block():
        st.caption("공고 기간")
        date_preset = st.selectbox(
            "기간 선택",
            options=list(DATE_PRESET_OPTIONS.keys()),
            index=0,
            label_visibility="collapsed",
        )
        date_from: date | None = None
        date_to: date | None = None
        if date_preset == "직접 선택":
            col_a, col_b = st.columns(2)
            with col_a:
                date_from = st.date_input("시작", value=date.today() - timedelta(days=30))
            with col_b:
                date_to = st.date_input("종료", value=date.today())
        exclude_closed = st.checkbox(
            "마감된 공고 제외",
            value=False,
            key="filter_exclude_closed",
            help="접수 마감일이 오늘 이전인 공고를 제외합니다.",
        )

    with _sidebar_filter_block():
        st.caption("지역")
        regions = st.multiselect(
            "근무지",
            options=REGION_OPTIONS,
            default=[],
            label_visibility="collapsed",
        )

    with _sidebar_filter_block():
        st.caption("기관 유형")
        inst_types = st.multiselect(
            "기관",
            options=INST_TYPE_OPTIONS,
            default=[],
            label_visibility="collapsed",
        )

    with _sidebar_filter_block():
        st.caption("채용 형태")
        hire_types = st.multiselect(
            "형태",
            options=HIRE_TYPE_OPTIONS,
            default=[],
            label_visibility="collapsed",
        )

    with _sidebar_filter_block():
        st.caption("목록 페이지")
        if "list_page" not in st.session_state:
            st.session_state.list_page = 1

        page_size = st.selectbox(
            "페이지당 건수",
            options=PAGE_SIZE_OPTIONS,
            index=PAGE_SIZE_OPTIONS.index(DEFAULT_PAGE_SIZE)
            if DEFAULT_PAGE_SIZE in PAGE_SIZE_OPTIONS
            else 2,
            label_visibility="collapsed",
        )

        nav1, nav2, nav3 = st.columns([1, 2, 1])
        with nav1:
            if st.button("◀", use_container_width=True, key="sidebar_prev"):
                st.session_state.list_page = max(1, st.session_state.list_page - 1)
        with nav2:
            list_page = st.number_input(
                "page",
                min_value=1,
                value=st.session_state.list_page,
                step=1,
                label_visibility="collapsed",
                key="sidebar_page_no",
            )
            st.session_state.list_page = int(list_page)
        with nav3:
            if st.button("▶", use_container_width=True, key="sidebar_next"):
                st.session_state.list_page = st.session_state.list_page + 1

    st.sidebar.caption(f"AI 추천: 동일 필터 · 최대 {RECOMMEND_QUERY_LIMIT:,}건")

    return JobFilters(
        date_preset=date_preset,
        date_from=date_from,
        date_to=date_to,
        exclude_closed=exclude_closed,
        regions=regions,
        inst_types=inst_types,
        hire_types=hire_types,
        keyword="",
        page=st.session_state.list_page,
        page_size=int(page_size),
        recommend_limit=RECOMMEND_QUERY_LIMIT,
    )
