"""공통 Streamlit UI — 히어로, 채용 카드, 추천 카드."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from config import MAJOR_FIELD_OPTIONS

CODE_DIR = Path(__file__).resolve().parents[1]
LOGO_PATH = CODE_DIR / "assets" / "logo.png"


def render_sidebar_logo() -> None:
    """사이드바 최상단 — 「서비스 현황」 바로 위에 로고 배치."""
    st.sidebar.markdown('<div class="sidebar-logo-wrap">', unsafe_allow_html=True)
    if LOGO_PATH.is_file():
        st.sidebar.image(str(LOGO_PATH), width=118)
    else:
        st.sidebar.markdown("##### 재정경제부")
    st.sidebar.markdown(
        '<p class="sidebar-brand">공공기관 채용정보 매칭</p></div>',
        unsafe_allow_html=True,
    )


def render_page_hero() -> None:
    """메인 영역 상단 제목·설명."""
    st.markdown(
        """
<div class="portal-hero">
  <h1>공공기관 채용 매칭 AI</h1>
  <p>필터 조건에 맞는 채용공고만 조회하고, AI가 프로필에 가장 적합한 공고 TOP 3를 추천합니다.</p>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(text: str) -> None:
    st.markdown(f'<p class="section-title">{html.escape(text)}</p>', unsafe_allow_html=True)


def _esc(value: Any) -> str:
    return html.escape(str(value or ""))


def _strip_weight_percent(value: Any) -> str:
    """추천 이유 UI — 키워드 뒤 내부 가중치 (40%) 등은 표시하지 않음."""
    return re.sub(r"\(\d+%\)", "", str(value or ""))


def _normalize_match_text(value: Any) -> str:
    return str(value or "").strip().replace(".", "·").replace(" ", "")


def _rec_job_url(rec: dict[str, Any]) -> Any:
    """추천 결과 dict에서 공고 URL 필드 추출."""
    for key in ("src_url", "job_url", "공고URL", "url", "announcement_url", "link"):
        val = rec.get(key)
        if val:
            return val
    return None


def _job_posting_link_html(url: Any) -> str:
    """채용공고 목록·추천 카드 공통 — 공고 바로가기 링크."""
    if url:
        return (
            f'<a href="{html.escape(str(url))}" target="_blank" '
            f'style="color:#6eb0ff;font-size:0.8rem;">공고 보기 ↗</a>'
        )
    return '<span style="color:#6a7a8a;font-size:0.8rem;">공고 링크 없음</span>'


def attach_urls_to_recommendations(
    recommendations: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """AI 추천 결과에 조회된 공고 행의 src_url을 매칭해 UI용 URL만 붙임."""
    by_org_job: dict[tuple[str, str], str] = {}
    by_org: dict[str, list[str]] = {}
    for row in rows:
        url = row.get("src_url")
        if not url:
            continue
        org = _normalize_match_text(row.get("inst_nm"))
        job = _normalize_match_text(row.get("ncs_cd_nm_lst"))
        by_org_job[(org, job)] = str(url)
        by_org.setdefault(org, []).append(str(url))

    for rec in recommendations:
        if _rec_job_url(rec):
            continue
        org = _normalize_match_text(rec.get("organization"))
        job = _normalize_match_text(rec.get("job_title"))
        url = by_org_job.get((org, job))
        if not url and org in by_org and len(by_org[org]) == 1:
            url = by_org[org][0]
        if url:
            rec["src_url"] = url
    return recommendations


def _esc_multiline(value: Any) -> str:
    """
    개조식 텍스트를 HTML로 변환.
    - 줄바꿈(\\n) → <br>
    - 설명 줄(- 로 시작)은 들여쓰기, 키워드 줄(1. 2. ...)은 강조
    """
    lines = str(value or "").split("\n")
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        escaped = html.escape(stripped)
        if stripped.startswith("-"):
            out.append(f'&nbsp;&nbsp;<span style="color:#aebfd4;">{escaped}</span>')
        else:
            out.append(f'<span style="color:#dce6f2;font-weight:600;">{escaped}</span>')
    return "<br>".join(out)


def _format_deadline(value: Any) -> str:
    s = str(value or "").strip()
    if not s:
        return "미정"
    if len(s) == 10 and s[4] == "-":
        return s.replace("-", ".")
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}.{s[4:6]}.{s[6:8]}"
    return s


def _job_compare_key(row: dict[str, Any]) -> str:
    """비교 선택 체크박스·session_state용 고유 키."""
    if row.get("id") is not None:
        return str(row["id"])
    url = str(row.get("src_url") or "").strip()
    if url:
        return re.sub(r"[^\w\-]", "_", url)[:120]
    org = str(row.get("inst_nm") or "")
    title = str(row.get("recrut_pbanc_ttl") or "")
    return re.sub(r"[^\w\-]", "_", f"{org}_{title}")[:120]


def _sample_salary(index: int) -> str:
    samples = ["3,400만원", "3,700만원", "4,000만원"]
    return samples[index % len(samples)]


_HAS_ST_DIALOG = hasattr(st, "dialog")


def _render_job_compare_table(selected_rows: list[dict[str, Any]]) -> None:
    """선택 공고 비교표 본문."""
    st.caption("※ 연봉은 공고 데이터에 없어 아래는 예시 연봉입니다.")

    records: list[dict[str, str]] = []
    for i, row in enumerate(selected_rows):
        pref = str(row.get("pref_cond_cn") or "").strip()
        records.append(
            {
                "기관명": str(row.get("inst_nm") or ""),
                "모집분야": str(row.get("ncs_cd_nm_lst") or ""),
                "우대사항": pref if pref else "공고문 확인 필요",
                "예시 연봉": _sample_salary(i),
                "공고마감일": _format_deadline(row.get("pbanc_end_ymd")),
                "공고 보기": str(row.get("src_url") or ""),
            }
        )

    df = pd.DataFrame(records)
    st.dataframe(
        df,
        column_config={
            "공고 보기": st.column_config.LinkColumn(
                "공고 보기",
                display_text="공고 보기 ↗",
            ),
        },
        hide_index=True,
        use_container_width=True,
    )


if _HAS_ST_DIALOG:

    @st.dialog("선택 공고 비교 결과", width="large")
    def _open_job_compare_dialog() -> None:
        rows = st.session_state.get("job_compare_dialog_rows", [])
        _render_job_compare_table(rows)
        if st.button("닫기", key="btn_close_job_compare"):
            st.session_state.job_compare_show = False
            st.rerun()


def _init_job_compare_state() -> dict[str, dict[str, Any]]:
    if "job_compare_selected" not in st.session_state:
        st.session_state.job_compare_selected = {}
    if "job_compare_show" not in st.session_state:
        st.session_state.job_compare_show = False
    return st.session_state.job_compare_selected


def _finalize_job_compare_ui(
    selected_jobs: dict[str, dict[str, Any]],
    toolbar_slot: Any | None = None,
    results_slot: Any | None = None,
) -> None:
    """비교 버튼(상단 고정) · 비교 결과(카드 목록 상단) 렌더."""
    selected_list = list(selected_jobs.values())
    selected_count = len(selected_list)

    if selected_count < 2:
        st.session_state.job_compare_show = False

    compare_clicked = False
    if toolbar_slot is not None and selected_count >= 2:
        with toolbar_slot:
            st.markdown(
                f"<p style='color:#9ec5ff;font-size:0.9rem;margin:0.25rem 0 0.5rem;'>"
                f"비교 선택 {selected_count}건</p>",
                unsafe_allow_html=True,
            )
            compare_clicked = st.button(
                "선택한 공고 비교하기",
                key="btn_job_compare",
                type="primary",
                use_container_width=True,
            )

    if compare_clicked:
        st.session_state.job_compare_show = True
        st.session_state.job_compare_dialog_rows = selected_list
        if _HAS_ST_DIALOG:
            _open_job_compare_dialog()

    show = st.session_state.get("job_compare_show") and selected_count >= 2
    if not show or results_slot is None:
        return

    with results_slot:
        with st.expander("선택 공고 비교 결과", expanded=True):
            _render_job_compare_table(selected_list)


def render_job_cards(
    rows: list[dict[str, Any]],
    *,
    toolbar_slot: Any | None = None,
    results_slot: Any | None = None,
) -> None:
    """채용공고 목록 — 기관명·직무·근무지·채용형태·접수마감 중심 카드 + 비교 선택."""
    selected_jobs = _init_job_compare_state()

    if not rows:
        st.info("표시할 공고가 없습니다.")
        _finalize_job_compare_ui(selected_jobs, toolbar_slot, results_slot)
        return

    for row in rows:
        row_key = _job_compare_key(row)
        checked = st.checkbox(
            "비교 선택",
            key=f"job_compare_cb_{row_key}",
        )
        if checked:
            selected_jobs[row_key] = row
        else:
            selected_jobs.pop(row_key, None)

        org = _esc(row.get("inst_nm"))
        job = _esc(row.get("ncs_cd_nm_lst"))
        region = _esc(row.get("work_rgn_nm_lst"))
        hire = _esc(row.get("hire_type_nm_lst"))
        deadline = _format_deadline(row.get("pbanc_end_ymd"))
        title = _esc(row.get("recrut_pbanc_ttl"))
        url = row.get("src_url")
        link_html = ""
        if url:
            link_html = f' {_job_posting_link_html(url)}'

        st.markdown(
            f"""
<div class="job-card">
  <div class="job-card-org">{org}</div>
  <div style="color:#9ec5ff;font-size:0.92rem;font-weight:600;">{job}</div>
  <div class="job-card-meta">
    <span>📍 {region or "근무지 미정"}</span>
    <span>💼 {hire or "채용형태 미정"}</span>
    <span class="job-card-deadline">📅 마감 {deadline}</span>
  </div>
  <div class="job-card-title">{title}{link_html}</div>
</div>
            """,
            unsafe_allow_html=True,
        )

    st.session_state.job_compare_selected = selected_jobs
    _finalize_job_compare_ui(selected_jobs, toolbar_slot, results_slot)


def _score_from_rank(rank: Any) -> int:
    """추천 순위 → 표시용 적합도 점수 (기능 변경 없이 UI용)."""
    try:
        r = int(rank)
    except (TypeError, ValueError):
        return 75
    return max(60, 98 - (r - 1) * 8)


def render_recommendation_card(rec: dict[str, Any]) -> None:
    """
    AI 추천 결과 카드.
    추천 기관 · 모집 직무 · 적합도 · 추천 이유 · 잘 맞는 점 · 주의사항
    """
    rank = rec.get("rank", "-")
    try:
        rank_num = int(rank)
    except (TypeError, ValueError):
        rank_num = 0
    medals = {1: "1위", 2: "2위", 3: "3위"}
    rank_label = medals.get(rank_num, f"{rank}위")

    org = _esc(rec.get("organization", "(기관명 없음)"))
    job = _esc(rec.get("job_title", "(직무 없음)"))
    posting_link = _job_posting_link_html(_rec_job_url(rec))
    score = rec.get("match_score")
    if score is None:
        score = _score_from_rank(rank)

    reason = _esc_multiline(_strip_weight_percent(rec.get("reason", "")))
    good = _esc_multiline(rec.get("good_match", ""))
    gaps = _esc_multiline(rec.get("gaps", ""))
    prep = _esc_multiline(rec.get("preparation", ""))

    st.markdown(
        f"""
<div class="rec-card">
  <div class="rec-card-header">
    <span class="rec-card-rank">추천 {rank_label}</span>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">추천 기관</div>
    <div class="rec-block-body rec-org-row">
      <span class="rec-org-name">{org}</span>
      <span class="rec-org-link">{posting_link}</span>
    </div>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">모집 직무</div>
    <div class="rec-block-body">{job}</div>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">적합도</div>
    <div class="rec-block-body rec-score-value">{score}점</div>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">추천 이유</div>
    <div class="rec-block-body">{reason or "—"}</div>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">잘 맞는 점</div>
    <div class="rec-block-body">{good or "—"}</div>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">주의사항 (부족한 점)</div>
    <div class="rec-block-body caution">{gaps or "특별한 주의사항 없음"}</div>
  </div>
  <div class="rec-block">
    <div class="rec-block-label">준비하면 좋은 것</div>
    <div class="rec-block-body">{prep or "—"}</div>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def render_profile_section() -> dict[str, str]:
    """취준생 정보 입력 (카드형 레이아웃)."""
    render_section_title("1. 취준생 프로필")
    c1, c2 = st.columns(2)
    with c1:
        name = st.text_input("이름", placeholder="홍길동", key="profile_name")
        desired_job = st.text_input("희망 직무", placeholder="데이터 분석, 행정", key="profile_job")
        major_field = st.selectbox(
            "전공 계열",
            options=MAJOR_FIELD_OPTIONS,
            index=0,
            key="profile_major",
            help="추천 시 참고 요소로만 사용됩니다. 희망 직무와 다를 경우 희망 직무가 우선됩니다.",
        )
        interests = st.text_area("관심 분야", height=100, key="profile_interests")
    with c2:
        skills = st.text_area(
            "어학 및 보유자격증",
            height=100,
            key="profile_skills",
            placeholder="TOEIC 900, 정보처리기사, 컴활 1급 ...",
        )
        career = st.text_area(
            "경력",
            height=100,
            key="profile_career",
            placeholder="아르바이트, 인턴, 계약직 등",
        )
        experience = st.text_area(
            "경험",
            height=100,
            key="profile_exp",
            placeholder="대외활동, 공모전, 교육 등",
        )

    return {
        "name": name.strip(),
        "desired_job": desired_job.strip(),
        "major_field": major_field,
        "skills": skills.strip(),
        "career": career.strip(),
        "experience": experience.strip(),
        "interests": interests.strip(),
    }
