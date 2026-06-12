"""DB 행 ↔ 표준 DataFrame 변환."""

from __future__ import annotations

from typing import Any

import pandas as pd

from config import DISPLAY_COLUMNS, STANDARD_COLUMNS


def row_to_standard(row: dict[str, Any]) -> dict[str, Any]:
    """Supabase public_jobs 한 행 → AI·표시용 한글 열."""
    return {
        "기관명": row.get("inst_nm") or "",
        "직무": row.get("ncs_cd_nm_lst") or "",
        "근무지": row.get("work_rgn_nm_lst") or "",
        "우대사항": row.get("pref_cond_cn") or "",
        "필요역량": row.get("aply_qlfc_cn") or "",
        "채용설명": row.get("description") or row.get("recrut_pbanc_ttl") or "",
    }


def rows_to_standard_df(rows: list[dict[str, Any]]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame(columns=STANDARD_COLUMNS)
    return pd.DataFrame([row_to_standard(r) for r in rows])


def rows_to_display_df(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Streamlit 표용."""
    if not rows:
        return pd.DataFrame(columns=DISPLAY_COLUMNS)
    data = [
        {
            "기관명": r.get("inst_nm"),
            "직무": r.get("ncs_cd_nm_lst"),
            "근무지": r.get("work_rgn_nm_lst"),
            "기관유형": r.get("inst_type"),
            "채용형태": r.get("hire_type_nm_lst"),
            "채용구분": r.get("recrut_se_nm"),
            "접수시작": r.get("pbanc_bgng_ymd"),
            "접수마감": r.get("pbanc_end_ymd"),
            "공고제목": r.get("recrut_pbanc_ttl"),
            "공고URL": r.get("src_url"),
        }
        for r in rows
    ]
    return pd.DataFrame(data)


def api_item_to_db_record(item: dict[str, Any]) -> dict[str, Any]:
    """공공데이터 API JSON 한 건 → Supabase insert/upsert 레코드."""
    bgng = _ymd_to_iso(item.get("pbancBgngYmd"))
    end = _ymd_to_iso(item.get("pbancEndYmd"))
    title = str(item.get("recrutPbancTtl") or "")
    scrn = str(item.get("scrnprcdrMthdExpln") or "")
    pref = item.get("prefCondCn") or item.get("prefCn") or ""
    parts = [p for p in [title, pref, scrn, item.get("aplyQlfcCn")] if p]
    description = "\n".join(str(p) for p in parts)

    pblnt = str(item.get("pblntInstCd") or "")

    return {
        "id": int(item["recrutPblntSn"]),
        "inst_nm": item.get("instNm"),
        "inst_type": _derive_inst_type(pblnt, item.get("instNm")),
        "pblnt_inst_cd": pblnt or None,
        "ncs_cd_nm_lst": item.get("ncsCdNmLst"),
        "work_rgn_nm_lst": item.get("workRgnNmLst"),
        "hire_type_nm_lst": item.get("hireTypeNmLst"),
        "recrut_se_nm": item.get("recrutSeNm"),
        "pref_cond_cn": pref,
        "aply_qlfc_cn": item.get("aplyQlfcCn"),
        "recrut_pbanc_ttl": title,
        "scrnprcdr_mthd_expln": scrn,
        "description": description,
        "pbanc_bgng_ymd": bgng,
        "pbanc_end_ymd": end,
        "src_url": item.get("srcUrl"),
    }


def _ymd_to_iso(value: Any) -> str | None:
    """YYYYMMDD → YYYY-MM-DD."""
    if not value:
        return None
    s = str(value).strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    return s if len(s) >= 10 else None


def _derive_inst_type(pblnt_inst_cd: str, inst_nm: Any) -> str:
    """기관 코드·이름으로 기관 유형 분류 (필터용)."""
    code = (pblnt_inst_cd or "").upper()
    name = str(inst_nm or "")
    if code.startswith("B") or "부" in name[:4]:
        return "중앙행정기관"
    if code.startswith("C") or "공단" in name or "공사" in name:
        return "공공기관"
    if code.startswith("D") or "진흥" in name or "재단" in name:
        return "준정부기관"
    return "기타"
