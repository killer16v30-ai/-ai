"""앱 전역 설정 (경로, 상수, 환경 변수)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# config.py 위치: .../AI-Education/11.Hackerton/code2/
CODE_DIR = Path(__file__).resolve().parent
# code2 → 11.Hackerton → AI-Education
REPO_ROOT = CODE_DIR.parents[1]

# .env 후보 (앞에서 뒤로 덮어씀 — code2/.env가 우선)
ENV_CANDIDATES = [
    REPO_ROOT / ".env",
    CODE_DIR / ".env",
]
ENV_PATH = REPO_ROOT / ".env"
for env_file in ENV_CANDIDATES:
    if env_file.is_file():
        load_dotenv(dotenv_path=env_file, override=True)
        ENV_PATH = env_file

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
DATA_GO_KR_API_KEY = os.getenv("DATA_GO_KR_API_KEY", "").strip()

# Supabase 테이블
TABLE_PUBLIC_JOBS = "public_jobs"

# 공공데이터 API (sync 스크립트 전용)
API_BASE_URL = "https://apis.data.go.kr/1051000/recruitment"
API_LIST_PATH = "/list"

# 조회·추천 상한 (전체 10만 건을 한 번에 불러오지 않음)
DEFAULT_PAGE_SIZE = 30
PAGE_SIZE_OPTIONS = [10, 20, 30, 50, 100]
RECOMMEND_QUERY_LIMIT = 500
MAX_JOBS_FOR_LLM = 80
MODEL_NAME = "gpt-4o-mini"

# 사이드바 필터 선택지 (DB distinct 대신 UI 기본값; sync 후 DB와 맞춤)
REGION_OPTIONS = [
    "서울",
    "부산",
    "대구",
    "인천",
    "광주",
    "대전",
    "울산",
    "세종",
    "경기",
    "강원",
    "충북",
    "충남",
    "전북",
    "전남",
    "경북",
    "경남",
    "제주",
]

INST_TYPE_OPTIONS = ["중앙행정기관", "준정부기관", "공공기관", "기타"]

HIRE_TYPE_OPTIONS = [
    "정규직",
    "무기계약직",
    "기간제",
    "계약직",
    "인턴",
    "청년인턴",
    "공무직",
]

DATE_PRESET_OPTIONS = {
    "전체": None,
    "최근 1주일": 7,
    "최근 1개월": 30,
    "최근 3개월": 90,
    "직접 선택": "custom",
}

# 취준생 프로필 — 전공 계열 (드롭다운)
MAJOR_FIELD_OPTIONS = [
    "경영·경제",
    "행정·법학",
    "IT·컴퓨터",
    "기계·전기",
    "건축·토목",
    "환경·에너지",
    "인문·사회",
    "자연과학",
    "기타",
]

STANDARD_COLUMNS = ["기관명", "직무", "근무지", "우대사항", "필요역량", "채용설명"]

DISPLAY_COLUMNS = [
    "기관명",
    "직무",
    "근무지",
    "기관유형",
    "채용형태",
    "채용구분",
    "접수시작",
    "접수마감",
    "공고제목",
    "공고URL",
]
