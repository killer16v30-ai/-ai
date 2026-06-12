"""Supabase 클라이언트 생성."""

from __future__ import annotations

from supabase import Client, create_client

from config import SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL


class SupabaseConfigError(Exception):
    """URL/키 미설정."""


def get_client(*, use_service_role: bool = False) -> Client:
    """
    Streamlit 앱: anon 키 (RLS select 허용)
    sync 스크립트: service_role 키 (upsert) — 없으면 anon 시도
    """
    if not SUPABASE_URL:
        raise SupabaseConfigError(
            "`.env`에 `SUPABASE_URL`을 설정해 주세요."
        )

    key = SUPABASE_SERVICE_ROLE_KEY if use_service_role else SUPABASE_ANON_KEY
    if use_service_role and not key:
        key = SUPABASE_ANON_KEY

    if not key:
        raise SupabaseConfigError(
            "`.env`에 `SUPABASE_ANON_KEY`(또는 sync용 `SUPABASE_SERVICE_ROLE_KEY`)를 설정해 주세요."
        )

    return create_client(SUPABASE_URL, key)
