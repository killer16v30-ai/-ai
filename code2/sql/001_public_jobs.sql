-- 공공기관 채용공고 (공공데이터 API → Supabase 적재용)
-- Supabase SQL Editor에서 실행하거나: psql / supabase db query

create table if not exists public.public_jobs (
    id bigint primary key,
    inst_nm text,
    inst_type text,
    pblnt_inst_cd text,
    ncs_cd_nm_lst text,
    work_rgn_nm_lst text,
    hire_type_nm_lst text,
    recrut_se_nm text,
    pref_cond_cn text,
    aply_qlfc_cn text,
    recrut_pbanc_ttl text,
    scrnprcdr_mthd_expln text,
    description text,
    pbanc_bgng_ymd date,
    pbanc_end_ymd date,
    src_url text,
    synced_at timestamptz default now()
);

comment on table public.public_jobs is '재정경제부 공공기관 채용정보 (필터·페이지 조회용)';

-- 필터·정렬 성능용 인덱스
create index if not exists idx_public_jobs_pbanc_bgng
    on public.public_jobs (pbanc_bgng_ymd desc nulls last);

create index if not exists idx_public_jobs_pbanc_end
    on public.public_jobs (pbanc_end_ymd desc nulls last);

create index if not exists idx_public_jobs_work_rgn
    on public.public_jobs (work_rgn_nm_lst);

create index if not exists idx_public_jobs_hire_type
    on public.public_jobs (hire_type_nm_lst);

create index if not exists idx_public_jobs_inst_type
    on public.public_jobs (inst_type);

-- 키워드 검색 (제목·설명) — pg_trgm 확장 필요
create extension if not exists pg_trgm;

create index if not exists idx_public_jobs_title_trgm
    on public.public_jobs using gin (recrut_pbanc_ttl gin_trgm_ops);

create index if not exists idx_public_jobs_desc_trgm
    on public.public_jobs using gin (description gin_trgm_ops);

-- RLS: 읽기는 anon 허용 (Streamlit), 쓰기는 service_role 또는 대시보드에서 sync
alter table public.public_jobs enable row level security;

drop policy if exists "public_jobs_select_anon" on public.public_jobs;
create policy "public_jobs_select_anon"
    on public.public_jobs
    for select
    to anon, authenticated
    using (true);
