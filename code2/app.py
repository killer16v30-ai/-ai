"""
공공기관 취업 매칭 AI — Supabase 필터 조회 + OpenAI TOP 3

실행:
  uv run streamlit run 11.Hackerton/code2/app.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

_CODE_DIR = Path(__file__).resolve().parent
if str(_CODE_DIR) not in sys.path:
    sys.path.insert(0, str(_CODE_DIR))

import streamlit as st
from openai import OpenAI

from config import ENV_PATH, OPENAI_API_KEY, RECOMMEND_QUERY_LIMIT
from models.filters import JobFilters
from services.job_repository import (
    JobRepositoryError,
    get_latest_job_date,
    get_table_row_count,
    query_jobs,
)
from services.pdf_report import PdfFontError, build_recommendation_pdf
from services.recommendation import fetch_recommendations
from services.supabase_client import SupabaseConfigError, get_client
from services.transform import rows_to_standard_df
from ui.components import (
    attach_urls_to_recommendations,
    render_job_cards,
    render_page_hero,
    render_profile_section,
    render_recommendation_card,
    render_section_title,
)
from ui.sidebar_filters import render_sidebar_filters
from ui.styles import inject_global_css


# ---------------------------------------------------------------------------
# 캐시 — rerun마다 반복되는 작업을 줄여 화면 깜빡임·지연 완화
# ---------------------------------------------------------------------------
@st.cache_resource
def cached_client():
    """Supabase 클라이언트는 세션 동안 1회만 생성."""
    return get_client()


@st.cache_data(ttl=300, show_spinner=False)
def cached_db_meta() -> tuple[int, str | None]:
    """DB 적재 건수·최신 공고일은 5분 캐시 (rerun마다 재조회하지 않음)."""
    sb = cached_client()
    return get_table_row_count(sb), get_latest_job_date(sb)


def get_or_build_pdf(profile: dict, recommendations: list, reviewed: int) -> bytes:
    """추천 결과가 바뀐 경우에만 PDF 재생성 (rerun마다 재생성 방지)."""
    fingerprint = json.dumps(recommendations, ensure_ascii=False, sort_keys=True)
    if st.session_state.get("pdf_fingerprint") != fingerprint:
        st.session_state["pdf_bytes"] = build_recommendation_pdf(
            profile=profile,
            recommendations=recommendations,
            reviewed_count=reviewed,
        )
        st.session_state["pdf_fingerprint"] = fingerprint
    return st.session_state["pdf_bytes"]


def main() -> None:
    st.set_page_config(
        page_title="공공기관 채용 매칭 AI",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_global_css()

    if not OPENAI_API_KEY:
        st.error(f"`{ENV_PATH}`에 `OPENAI_API_KEY`를 설정해 주세요.")
        st.stop()

    try:
        sb = cached_client()
        db_total, latest_date = cached_db_meta()
    except SupabaseConfigError as e:
        st.error(str(e))
        st.stop()

    filters = render_sidebar_filters(db_total, latest_date)

    render_page_hero()

    # 입력 위젯은 모두 key를 갖고 있어 rerun(추천 실행) 후에도 값이 유지됩니다.
    profile = render_profile_section()

    # --- 2. AI 추천 ---
    st.caption("\\* 기입한 정보는 채용공고 매칭을 위해서만 사용되며, 사용 후 즉시 파기됩니다.")
    render_section_title("2. AI 맞춤 추천")
    st.caption(
        f"사이드바와 **동일한 필터**로 최대 **{RECOMMEND_QUERY_LIMIT:,}건**만 검토 후 TOP 3를 추천합니다."
    )
    recommend_clicked = st.button(
        "AI 추천받기",
        type="primary",
        use_container_width=True,
        key="btn_recommend",
    )

    if recommend_clicked:
        if not profile["name"] or not profile["desired_job"]:
            st.warning("이름과 희망 직무를 입력해 주세요.")
            st.stop()

        rec_filters = JobFilters(
            date_preset=filters.date_preset,
            date_from=filters.date_from,
            date_to=filters.date_to,
            exclude_closed=filters.exclude_closed,
            regions=filters.regions,
            inst_types=filters.inst_types,
            hire_types=filters.hire_types,
            keyword=filters.keyword,
            page=1,
            page_size=filters.recommend_limit,
            recommend_limit=filters.recommend_limit,
        )

        # 진행 단계를 st.status 하나로 보여줘 깜빡임 체감을 줄임
        with st.status("AI 추천을 진행하고 있습니다...", expanded=True) as status:
            st.write("1단계 · 필터 조건으로 추천용 공고 조회 중...")
            try:
                rec_result = query_jobs(sb, rec_filters, for_recommendation=True)
            except JobRepositoryError as e:
                status.update(label="공고 조회 실패", state="error")
                st.error(str(e))
                st.stop()

            for w in rec_result.warnings:
                st.write(f"⚠️ {w}")

            jobs_df = rows_to_standard_df(rec_result.rows)
            reviewed_count = rec_result.total_count
            used_count = len(jobs_df)

            if used_count == 0:
                status.update(label="조건에 맞는 공고 없음", state="error")
                st.error("조건에 맞는 공고가 없습니다. 필터를 완화해 보세요.")
                st.stop()

            st.write(f"2단계 · 공고 {used_count:,}건 AI 분석 중... (수십 초 걸릴 수 있어요)")
            try:
                client = OpenAI(api_key=OPENAI_API_KEY)
                recommendations = fetch_recommendations(
                    client,
                    profile,
                    jobs_df,
                    reviewed_count=reviewed_count,
                    filter_regions=filters.regions,
                )
                recommendations = attach_urls_to_recommendations(
                    recommendations, rec_result.rows
                )
            except json.JSONDecodeError:
                status.update(label="AI 응답 해석 실패", state="error")
                st.error("AI 응답 해석에 실패했습니다. 다시 시도해 주세요.")
                st.stop()
            except Exception as e:
                status.update(label="추천 생성 오류", state="error")
                st.error(f"추천 생성 오류: {e}")
                st.stop()

            status.update(label="추천 완료! 아래에서 결과를 확인하세요.", state="complete", expanded=False)

        st.session_state["last_recommendations"] = recommendations
        st.session_state["last_profile"] = profile
        st.session_state["last_filter_regions"] = filters.regions
        st.session_state["last_profile_name"] = profile["name"]
        st.session_state["last_reviewed_count"] = reviewed_count
        st.session_state["last_used_count"] = used_count

    # --- 3. TOP 3 결과 (session_state에 저장되어 rerun에도 유지) ---
    if st.session_state.get("last_recommendations"):
        render_section_title("3. TOP 3 추천 결과")
        reviewed = st.session_state.get("last_reviewed_count", 0)
        used = st.session_state.get("last_used_count", 0)
        who = st.session_state.get("last_profile_name", "")

        r1, r2, r3 = st.columns(3)
        r1.metric("검토 대상", f"{reviewed:,}건")
        r2.metric("AI 분석", f"{used:,}건")
        r3.metric("대상자", who or "—")

        if who:
            st.success(f"**{who}** 님을 위한 맞춤 추천 결과입니다.")

        for rec in st.session_state["last_recommendations"]:
            render_recommendation_card(rec)

        # --- PDF 다운로드 (결과가 바뀔 때만 재생성) ---
        try:
            pdf_profile = {
                **st.session_state.get("last_profile", {}),
                "filter_regions": st.session_state.get("last_filter_regions", []),
            }
            pdf_bytes = get_or_build_pdf(
                profile=pdf_profile,
                recommendations=st.session_state["last_recommendations"],
                reviewed=reviewed,
            )
            file_stamp = datetime.now().strftime("%Y%m%d_%H%M")
            file_who = who or "추천결과"
            st.download_button(
                label="📄 추천 결과 PDF 다운로드",
                data=pdf_bytes,
                file_name=f"채용추천_{file_who}_{file_stamp}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="btn_pdf_download",
            )
        except PdfFontError as e:
            st.warning(f"PDF 생성 불가: {e}")
        except Exception as e:
            st.warning(f"PDF 생성 중 오류가 발생했습니다: {e}")

    # --- 4. 채용공고 목록 (페이지 하단) ---
    render_section_title("4. 채용공고 목록")
    search_clicked = st.button(
        "조건으로 조회",
        type="secondary",
        use_container_width=True,
        key="btn_search",
    )
    job_compare_toolbar = st.container()

    if search_clicked:
        with st.spinner("조건에 맞는 공고를 조회하는 중..."):
            try:
                result = query_jobs(sb, filters, for_recommendation=False)
                st.session_state["list_result"] = result
            except JobRepositoryError as e:
                st.error(str(e))
                st.stop()

    list_result = st.session_state.get("list_result")

    m_db, m_match, m_page, m_rows = st.columns(4)
    m_db.metric("DB 적재 건수", f"{db_total:,}건" if db_total else "0건")
    if list_result:
        total = list_result.total_count
        total_pages = list_result.total_pages
        page = list_result.page

        if total_pages > 0 and page > total_pages:
            st.session_state.list_page = total_pages
            st.rerun()

        m_match.metric("조건 일치 건수", f"{total:,}건")
        m_page.metric("현재 페이지", f"{page} / {total_pages}")
        m_rows.metric("이번 페이지", f"{len(list_result.rows)}건")

        st.markdown("---")
        job_compare_results = st.container()
        if total == 0:
            st.warning(
                "조건에 맞는 공고가 없습니다. 기간 필터를 넓히거나(예: 최근 1주일 → 1개월), "
                "「마감된 공고 제외」 해제 등 조건을 완화해 보세요. "
                f"(DB 최신 공고일: {latest_date or '확인 불가'})"
            )
        render_job_cards(
            list_result.rows,
            toolbar_slot=job_compare_toolbar,
            results_slot=job_compare_results,
        )
    else:
        m_match.metric("조건 일치 건수", "—")
        m_page.metric("현재 페이지", "—")
        m_rows.metric("이번 페이지", "—")
        st.info("사이드바에서 조건을 설정한 뒤 **조건으로 조회**를 눌러 주세요.")


if __name__ == "__main__":
    main()
