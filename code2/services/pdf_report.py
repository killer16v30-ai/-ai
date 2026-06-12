"""AI 추천 결과 → PDF 리포트 생성 (fpdf2, 한글 폰트 지원)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fpdf import FPDF

# Windows 기본 한글 폰트 후보 (위에서부터 시도)
_FONT_CANDIDATES = [
    Path(r"C:\Windows\Fonts\malgun.ttf"),    # 맑은 고딕
    Path(r"C:\Windows\Fonts\malgunbd.ttf"),
    Path(r"C:\Windows\Fonts\gulim.ttc"),     # 굴림
]

_FONT_BOLD_CANDIDATES = [
    Path(r"C:\Windows\Fonts\malgunbd.ttf"),  # 맑은 고딕 Bold
    Path(r"C:\Windows\Fonts\malgun.ttf"),
]

ACCENT = (37, 99, 235)      # 블루 강조색
DARK = (30, 41, 59)
GRAY = (100, 116, 139)
LIGHT_BG = (241, 245, 249)
CAUTION_BG = (254, 249, 235)


class PdfFontError(Exception):
    """한글 폰트를 찾지 못한 경우."""


def _find_font(candidates: list[Path]) -> Path:
    for p in candidates:
        if p.is_file():
            return p
    raise PdfFontError(
        "한글 폰트(malgun.ttf)를 찾을 수 없습니다. "
        "C:\\Windows\\Fonts\\malgun.ttf 존재 여부를 확인해 주세요."
    )


def _score_from_rank(rank: Any) -> int:
    """UI와 동일한 적합도 점수 계산."""
    try:
        r = int(rank)
    except (TypeError, ValueError):
        return 75
    return max(60, 98 - (r - 1) * 8)


class _ReportPDF(FPDF):
    """페이지 하단에 생성 정보 푸터를 찍는 PDF."""

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("Korean", size=8)
        self.set_text_color(*GRAY)
        self.cell(
            0,
            8,
            f"공공기관 채용 매칭 AI · {self.page_no()} 페이지",
            align="C",
        )


def build_recommendation_pdf(
    profile: dict[str, str],
    recommendations: list[dict[str, Any]],
    reviewed_count: int,
) -> bytes:
    """추천 결과를 A4 PDF 바이트로 반환 (st.download_button용)."""
    font_path = _find_font(_FONT_CANDIDATES)
    bold_path = _find_font(_FONT_BOLD_CANDIDATES)

    pdf = _ReportPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_font("Korean", style="", fname=str(font_path))
    pdf.add_font("Korean", style="B", fname=str(bold_path))
    pdf.add_page()

    page_w = pdf.w - pdf.l_margin - pdf.r_margin

    # --- 제목 ---
    pdf.set_font("Korean", style="B", size=18)
    pdf.set_text_color(*DARK)
    pdf.cell(0, 10, "공공기관 채용 매칭 AI - TOP 3 추천 리포트", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Korean", size=9)
    pdf.set_text_color(*GRAY)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    pdf.cell(0, 6, f"생성일시: {now}  ·  검토 공고: {reviewed_count:,}건", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # 구분선
    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.6)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + page_w, pdf.get_y())
    pdf.ln(5)

    # --- 지원자 프로필 ---
    pdf.set_font("Korean", style="B", size=12)
    pdf.set_text_color(*ACCENT)
    pdf.cell(0, 8, "지원자 프로필", new_x="LMARGIN", new_y="NEXT")

    profile_rows = [
        ("이름", profile.get("name", "")),
        ("희망 직무", profile.get("desired_job", "")),
        ("전공 계열", profile.get("major_field", "")),
        ("지역 필터", ", ".join(profile.get("filter_regions") or []) or "전체"),
        ("어학 및 보유자격증", profile.get("skills", "")),
        ("경력", profile.get("career", "")),
        ("경험", profile.get("experience", "")),
        ("관심 분야", profile.get("interests", "")),
    ]
    pdf.set_font("Korean", size=9.5)
    for label, value in profile_rows:
        if not value:
            continue
        pdf.set_text_color(*GRAY)
        pdf.cell(38, 6, label, new_x="RIGHT")
        pdf.set_text_color(*DARK)
        pdf.multi_cell(page_w - 38, 6, value, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # --- 추천 카드 ---
    for rec in recommendations:
        rank = rec.get("rank", "-")
        org = str(rec.get("organization", "(기관명 없음)"))
        job = str(rec.get("job_title", "(직무 없음)"))
        score = rec.get("match_score") or _score_from_rank(rank)

        # 새 카드가 페이지 끝에 걸리면 페이지 추가
        if pdf.get_y() > pdf.h - 80:
            pdf.add_page()

        # 카드 헤더 (배경 박스)
        pdf.set_fill_color(*LIGHT_BG)
        pdf.set_draw_color(*ACCENT)
        pdf.set_line_width(0.4)
        y_start = pdf.get_y()
        pdf.set_font("Korean", style="B", size=12)
        pdf.set_text_color(*ACCENT)
        pdf.cell(page_w * 0.7, 9, f"추천 {rank}위  -  {org}", border=0, fill=True)
        pdf.set_text_color(*DARK)
        pdf.cell(page_w * 0.3, 9, f"적합도 {score}점", border=0, fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Korean", size=10)
        pdf.set_text_color(*DARK)
        pdf.set_fill_color(*LIGHT_BG)
        pdf.cell(page_w, 7, f"적합 직무: {job}", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.line(pdf.l_margin, y_start, pdf.l_margin, pdf.get_y())
        pdf.ln(2)

        sections = [
            ("추천 이유", rec.get("reason", ""), DARK),
            ("잘 맞는 점", rec.get("good_match", ""), DARK),
            ("주의사항 (부족한 점)", rec.get("gaps", ""), GRAY),
            ("준비하면 좋은 것", rec.get("preparation", ""), GRAY),
        ]
        for title, body, color in sections:
            if not body:
                continue
            pdf.set_font("Korean", style="B", size=9.5)
            pdf.set_text_color(*ACCENT)
            pdf.cell(0, 6, f"· {title}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Korean", size=9.5)
            pdf.set_text_color(*color)
            pdf.multi_cell(page_w, 5.5, str(body), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)

        pdf.ln(4)

    return bytes(pdf.output())
