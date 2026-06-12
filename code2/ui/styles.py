"""공공서비스 포털 스타일 — 다크모드 + 블루 강조 (Streamlit markdown CSS)."""

from __future__ import annotations

import streamlit as st


def inject_global_css() -> None:
    """앱 전체에 다크 테마·카드·버튼 스타일 적용."""
    st.markdown(
        """
<style>
    /* 기본 배경·글꼴 */
    .stApp {
        background: linear-gradient(180deg, #0c1118 0%, #121a24 100%);
        color: #e8edf4;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a1018 0%, #111b28 100%);
        border-right: 1px solid #1e3a5f;
    }
    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p {
        color: #d4dce8;
    }
    h1, h2, h3 {
        color: #f0f4fa !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
    }
    .block-container {
        padding-top: 1.5rem;
        max-width: 1100px;
    }

    /* 상단 히어로 */
    .portal-hero {
        background: linear-gradient(135deg, #132238 0%, #1a3352 55%, #0f2744 100%);
        border: 1px solid #2a5080;
        border-radius: 12px;
        padding: 1.5rem 1.75rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 4px 24px rgba(0, 40, 90, 0.25);
    }
    .portal-hero h1 {
        font-size: 1.65rem !important;
        margin: 0 0 0.35rem 0 !important;
        color: #f5f8fc !important;
    }
    .portal-hero p {
        margin: 0;
        color: #a8bdd4;
        font-size: 0.95rem;
        line-height: 1.5;
    }

    /* 섹션 제목 — Streamlit 기본 p 스타일보다 우선 적용되도록 강제 */
    [data-testid="stMarkdownContainer"] p.section-title,
    .stMarkdown p.section-title,
    p.section-title {
        font-size: 2rem !important;
        font-weight: 700 !important;
        line-height: 1.3 !important;
        color: #7eb8ff !important;
        margin: 3.5rem 0 2rem 0 !important;
        padding-bottom: 0.5rem !important;
        border-bottom: 3px solid #2563eb88 !important;
    }

    /* 사이드바 로고 — 「서비스 현황」 위, 작은 크기 */
    [data-testid="stSidebar"] .sidebar-logo-wrap {
        padding: 0.25rem 0 0.6rem 0;
        margin-bottom: 0.25rem;
        border-bottom: 1px solid #1e3a5f;
    }
    [data-testid="stSidebar"] [data-testid="stImage"] img {
        max-width: 118px !important;
        width: 118px !important;
        height: auto !important;
    }
    [data-testid="stSidebar"] .sidebar-brand {
        font-size: 0.72rem;
        color: #8aa4c4;
        margin: 0.25rem 0 0 0;
        letter-spacing: 0.02em;
    }

    /* 사이드바 필터 border container */
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
        background: #151f2e;
        border-color: #243b57 !important;
        border-radius: 10px;
        padding: 0.25rem 0.5rem;
        margin-bottom: 0.5rem;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #6eb0ff !important;
        font-weight: 600;
        font-size: 0.78rem !important;
    }

    /* 채용공고 카드 */
    .job-card {
        background: #141c28;
        border: 1px solid #243650;
        border-left: 4px solid #2563eb;
        border-radius: 10px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.65rem;
        transition: border-color 0.15s ease;
    }
    .job-card:hover {
        border-left-color: #3b82f6;
        border-color: #2d4a6e;
    }
    .job-card-org {
        font-size: 1.05rem;
        font-weight: 700;
        color: #f0f5fc;
        margin-bottom: 0.25rem;
    }
    .job-card-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem 1rem;
        font-size: 0.82rem;
        color: #9eb0c8;
        margin-top: 0.5rem;
    }
    .job-card-meta span {
        background: #1a2638;
        padding: 0.2rem 0.55rem;
        border-radius: 6px;
        border: 1px solid #2a4058;
    }
    .job-card-deadline {
        color: #f0b86c;
        font-weight: 600;
    }
    .job-card-title {
        font-size: 0.88rem;
        color: #b8c8dc;
        margin-top: 0.4rem;
        line-height: 1.4;
    }

    /* AI 추천 카드 */
    .rec-card {
        background: linear-gradient(145deg, #152238 0%, #121c2c 100%);
        border: 1px solid #2a5080;
        border-radius: 12px;
        padding: 1.25rem 1.35rem;
        margin-bottom: 1rem;
        box-shadow: 0 6px 20px rgba(0, 30, 70, 0.2);
    }
    .rec-card-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 1rem;
        margin-bottom: 1rem;
        flex-wrap: wrap;
    }
    .rec-card-rank {
        font-size: 1.15rem;
        font-weight: 700;
        color: #7eb8ff;
    }
    .rec-score-badge {
        background: linear-gradient(135deg, #1d4ed8, #2563eb);
        color: #fff;
        font-size: 0.95rem;
        font-weight: 700;
        padding: 0.35rem 0.85rem;
        border-radius: 20px;
        white-space: nowrap;
    }
    .rec-block {
        margin-bottom: 0.85rem;
    }
    .rec-block-label {
        font-size: 0.72rem;
        font-weight: 600;
        color: #6eb0ff;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.3rem;
    }
    .rec-block-body {
        font-size: 0.9rem;
        color: #d0dae8;
        line-height: 1.55;
        background: #0f1620;
        border-radius: 8px;
        padding: 0.65rem 0.85rem;
        border: 1px solid #243650;
    }
    .rec-org-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
        flex-wrap: wrap;
    }
    .rec-org-name {
        flex: 1;
        min-width: 0;
    }
    .rec-org-link {
        flex-shrink: 0;
        white-space: nowrap;
    }
    .rec-block-body.caution {
        border-color: #5c4030;
        background: #1a1510;
        color: #e8d4c0;
    }
    .rec-block-body.rec-score-value {
        font-size: 1.15rem;
        font-weight: 700;
        color: #7eb8ff;
        letter-spacing: 0.02em;
    }

    /* metric 보조 */
    [data-testid="stMetric"] {
        background: #141c28;
        border: 1px solid #243650;
        border-radius: 10px;
        padding: 0.65rem 0.85rem;
    }
    [data-testid="stMetricLabel"] {
        color: #8aa4c4 !important;
        font-size: 0.78rem !important;
    }
    [data-testid="stMetricValue"] {
        color: #f0f5fc !important;
        font-size: 1.35rem !important;
    }

    /* 버튼 */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1d4ed8, #2563eb);
        border: none;
        font-weight: 600;
    }
    .stButton > button[kind="secondary"] {
        background: #1a2a40;
        border: 1px solid #2a5080;
        color: #c8d8ec;
    }

    /* 입력 필드 영역 */
    .stTextInput input, .stTextArea textarea, .stSelectbox > div > div {
        background-color: #141c28 !important;
        border-color: #2a4058 !important;
        color: #e8edf4 !important;
    }
</style>
        """,
        unsafe_allow_html=True,
    )
