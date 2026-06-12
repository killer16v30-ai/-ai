"""OpenAI TOP 3 추천 (필터된 공고 DataFrame만 사용)."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
from openai import OpenAI

from config import MAX_JOBS_FOR_LLM, MODEL_NAME

SYSTEM_PROMPT = """당신은 공공기관 취업을 준비하는 취준생을 돕는 채용 매칭 전문가입니다.

규칙:
1. 제공된 채용공고 목록 안에서만 추천하세요.
2. [가장 중요] recommendations 배열에는 반드시 서로 다른 공고 3개를 담으세요.
   rank 1, rank 2, rank 3 — 세 개 모두 빠짐없이 출력해야 합니다.
   3개 미만으로 반환하는 것은 규칙 위반입니다. 적합한 공고가 부족해 보여도
   목록에서 상대적으로 가장 적합한 공고를 골라 반드시 3개를 채우세요.
3. organization, job_title은 공고의 기관명·직무와 일치해야 합니다.
4. [매칭 우선순위·가중치] 공고를 비교·순위를 매길 때 아래 가중치를 반드시 반영하세요.
   1순위 — 관심 분야 (40%): 기관 업무 분야·산업·채용설명이 관심 분야와 얼마나 맞는지
   2순위 — 희망 직무 (30%): 공고 직무·모집 분야가 희망 직무와 얼마나 일치하는지
   3순위 — 경력·경험 (15%): 경력/인턴/대외활동 등과 공고 요건·업무의 연관성
   4순위 — 전공 계열·어학·보유자격증 (15%): 전공, 자격증, 어학과 우대사항·필요역량의 부합

   [적용 순서 — 매우 중요]
   - 먼저 관심 분야에 맞는 기관·분야의 공고를 우선 선별한 뒤,
     그 안에서 희망 직무에 가까운 공고를 우선합니다.
   - 예: 관심분야=금융, 희망직무=행정, 전공=IT·컴퓨터
     → IT·데이터 공공기관보다 금융·경제 관련 기관을 우선 추천하고,
       그 기관들 중에서 행정·사무·경영 직무 공고를 우선 추천합니다.
   - 항목 간 충돌 시 가중치가 높은 항목을 우선합니다.
     (관심 분야 > 희망 직무 > 경력·경험 > 전공·자격증·어학)
   - 사이드바 지역 필터는 이미 공고 목록에 적용된 상태입니다. 지역은 별도 가중치 없이
     목록 범위 내에서만 고려하세요.

   [reason(추천 이유) 작성 — 가중치 반영 필수]
   - reason의 첫 번째 키워드는 반드시 이번 추천에 가장 크게 반영된 항목(관심 분야 또는 희망 직무)을
     명시하세요. 예: "관심 분야 부합(40%)", "희망 직무 일치(30%)".
   - 두 번째 키워드 이후에는 2~4순위 항목 중 실제로 점수에 기여한 요소를 설명하세요.
   - 각 설명에 해당 항목이 추천 순위에 얼마나 영향을 주었는지 구체적으로 서술하세요.
   - 자격증만으로 순위가 올라간 경우가 아니라면 reason 1순위 근거로 자격증을 두지 마세요.
5. 한국어로 구체적으로 작성하세요.
6. reason(추천 이유), good_match(잘 맞는 점), gaps(주의사항·부족한 점), preparation(준비하면 좋은 것)은
   각각 반드시 아래 형식으로 작성하세요.

   형식 (키워드 + 서술형 설명):
   1. 키워드A
    - 키워드A에 대한 설명을 자연스러운 문장으로 풀어서 작성합니다.
   2. 키워드B
    - 키워드B에 대한 설명을 자연스러운 문장으로 풀어서 작성합니다.

   세부 규칙:
   - 키워드는 항목마다 반드시 2개 이상 (예: "관심 분야 부합(40%)", "희망 직무 일치(30%)", "경력·경험 연관").
   - 키워드는 번호("1. ", "2. ")로 시작하는 짧은 명사구.
   - 각 키워드 바로 아래에 " - "로 시작하는 설명을 1~2문장 작성.
   - 설명은 개조식(명사형 종결)이 아니라 서술형 완결 문장(~입니다, ~할 수 있습니다)으로 작성.
     (예: " - 지원자의 데이터 분석 역량이 해당 직무의 핵심 요건과 잘 맞아 실무 적응이 빠를 것으로 보입니다.")
   - 줄과 줄 사이는 줄바꿈 문자(\\n)로 구분.
7. [중요] reason, good_match, gaps, preparation 네 필드 모두 실제 내용으로 채워야 합니다.
   "...", "생략", 빈 문자열 등 자리표시 텍스트를 그대로 넣는 것은 규칙 위반입니다.
8. 아래 JSON 구조로만 출력하세요. recommendations 배열에 rank 1, 2, 3 객체 3개를 담고,
   각 객체는 rank(숫자), organization, job_title, reason, good_match, gaps, preparation
   7개 키를 모두 가져야 합니다.

출력 예시 (각 필드 작성 방식 — 내용은 실제 공고·지원자 기준으로 새로 작성):
{"recommendations":[
 {"rank":1,
  "organization":"한국OO공단",
  "job_title":"경영.회계.사무",
  "reason":"1. 관심 분야 부합(40%)\\n - 지원자의 관심 분야인 금융과 해당 기관의 업무 분야가 일치하여 이번 추천의 가장 큰 근거가 되었습니다.\\n2. 희망 직무 일치(30%)\\n - 희망하는 행정·사무 직무와 공고 모집 분야가 맞아 관심 분야에 부합하는 기관 중에서도 우선 추천했습니다.",
  "good_match":"1. 자격증 부합\\n - 보유한 컴퓨터활용능력 1급이 우대 자격에 포함되어 서류 평가에서 가점을 기대할 수 있습니다.\\n2. 경험 연관성\\n - 공공기관 인턴 경험이 있어 조직 문화와 업무 방식에 빠르게 적응할 수 있습니다.",
  "gaps":"1. 경력 부족\\n - 공고에서 요구하는 관련 경력 2년에 비해 실무 경력이 짧아 보완 설명이 필요합니다.\\n2. 전공 차이\\n - 모집 분야와 전공이 달라 직무 이해도를 증명할 자료를 준비하는 것이 좋습니다.",
  "preparation":"1. NCS 필기 대비\\n - 해당 기관은 NCS 직업기초능력 평가를 시행하므로 모듈형 문제 풀이를 준비하면 좋습니다.\\n2. 자기소개서 보강\\n - 인턴 경험을 직무 역량 중심으로 정리해 자기소개서에 구체적으로 녹여내는 것이 유리합니다."},
 {"rank":2, (rank 1과 동일한 구조로 실제 내용 작성)},
 {"rank":3, (rank 1과 동일한 구조로 실제 내용 작성)}
]}"""


def profile_to_text(profile: dict[str, str], filter_regions: list[str] | None = None) -> str:
    regions = filter_regions or []
    region_line = ", ".join(regions) if regions else "전체 (미선택)"
    return (
        f"이름: {profile['name']}\n"
        f"관심 분야: {profile['interests']}  ← [1순위·40%]\n"
        f"희망 직무: {profile['desired_job']}  ← [2순위·30%]\n"
        f"경력: {profile.get('career', '')}  ← [3순위·15%]\n"
        f"경험: {profile['experience']}  ← [3순위·15%]\n"
        f"전공 계열: {profile.get('major_field', '기타')}  ← [4순위·15%]\n"
        f"어학 및 보유자격증: {profile['skills']}  ← [4순위·15%]\n"
        f"지역 필터(사이드바·목록 선적용): {region_line}\n"
    )


def jobs_to_text(df: pd.DataFrame, limit: int = MAX_JOBS_FOR_LLM) -> str:
    subset = df.head(limit)
    blocks: list[str] = []
    for i, (_, row) in enumerate(subset.iterrows(), start=1):
        blocks.append(
            f"[공고 #{i}]\n"
            f"기관명: {row['기관명']}\n"
            f"직무: {row['직무']}\n"
            f"근무지: {row['근무지']}\n"
            f"우대사항: {row['우대사항']}\n"
            f"필요역량: {row['필요역량']}\n"
            f"채용설명: {row['채용설명']}\n"
        )
    extra = ""
    if len(df) > limit:
        extra = f"\n(참고: 검토 대상 {len(df)}건 중 상위 {limit}건을 상세 비교에 사용)"
    return "\n".join(blocks) + extra


def fetch_recommendations(
    client: OpenAI,
    profile: dict[str, str],
    jobs_df: pd.DataFrame,
    reviewed_count: int,
    filter_regions: list[str] | None = None,
) -> list[dict[str, Any]]:
    collected = reviewed_count
    user_content = (
        f"## 취준생 정보\n{profile_to_text(profile, filter_regions)}\n\n"
        f"## 채용공고 (필터 적용 후 {collected:,}건 검토)\n"
        f"{jobs_to_text(jobs_df)}\n\n"
        "위 범위에서 TOP 3를 추천하세요. "
        "매칭 가중치: ①관심분야(40%) ②희망직무(30%) ③경력·경험(15%) "
        "④전공·어학·자격증(15%). "
        "관심 분야에 맞는 기관을 먼저 고르고, 그 안에서 희망 직무에 가까운 공고를 우선하세요. "
        "reason에는 어떤 항목이 가장 크게 반영되었는지(가중치 포함) 반드시 설명하세요. "
        "반드시 rank 1, 2, 3 — 서로 다른 공고 3개를 모두 출력해야 합니다."
    )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.4,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    )

    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)
    recs = data.get("recommendations", [])
    if not isinstance(recs, list):
        raise ValueError("recommendations 목록이 없습니다.")

    # 모델이 규칙을 어긴 경우(3건 미만 또는 자리표시 텍스트) 한 번 재요청
    problems = _find_problems(recs)
    if problems:
        retry = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0.5,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        f"직전 응답에 다음 문제가 있습니다: {problems}. 규칙 위반입니다. "
                        "reason, good_match, gaps, preparation 네 필드를 모두 "
                        "'1. 키워드\\n - 서술형 설명' 형식의 실제 내용으로 채우고, "
                        "서로 다른 공고로 rank 1, 2, 3 — 3개를 모두 포함한 "
                        "전체 JSON을 다시 출력하세요."
                    ),
                },
            ],
        )
        raw2 = retry.choices[0].message.content or "{}"
        data2 = json.loads(raw2)
        recs2 = data2.get("recommendations", [])
        if isinstance(recs2, list) and not _find_problems(recs2):
            recs = recs2

    return recs[:3]


_REQUIRED_TEXT_FIELDS = ("reason", "good_match", "gaps", "preparation")


def _find_problems(recs: list[dict[str, Any]]) -> str:
    """추천 목록의 규칙 위반 사항을 요약 문자열로 반환 (없으면 빈 문자열)."""
    issues: list[str] = []
    if len(recs) < 3:
        issues.append(f"추천이 {len(recs)}개뿐 (3개 필요)")
    for rec in recs:
        rank = rec.get("rank", "?")
        for key in _REQUIRED_TEXT_FIELDS:
            value = str(rec.get(key) or "").strip()
            # "...", "…", 빈 값, 10자 미만은 자리표시로 간주
            if len(value) < 10 or value.replace(".", "").replace("…", "").strip() == "":
                issues.append(f"rank {rank}의 {key} 내용 누락")
    return ", ".join(issues)
