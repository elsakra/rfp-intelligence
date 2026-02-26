-- ============================================================================
-- RFP-DB Initial Schema
-- ============================================================================

-- Enable pgvector for embedding similarity search
create extension if not exists vector;

-- ── Enums ────────────────────────────────────────────────────────────────────

create type procurement_status as enum (
    'unknown',
    'no_signal',
    'registration_only',
    'portal_detected',
    'public_opportunities'
);

create type procurement_platform as enum (
    'coupa', 'oracle', 'sap_ariba', 'jaggaer', 'ivalua',
    'workday', 'other', 'none'
);

create type page_type as enum (
    'procurement_hub',
    'supplier_registration',
    'portal_login',
    'opportunity_listing',
    'rfp_detail',
    'irrelevant'
);

create type event_type as enum (
    'rfi', 'rfp', 'rfq', 'auction', 'renewal', 'other'
);

create type access_mode as enum (
    'public', 'login_required', 'invite_only'
);

create type opportunity_status as enum (
    'active', 'closed', 'cancelled'
);

create type crawl_job_type as enum (
    'discovery', 'monitor', 'extract'
);

create type crawl_job_status as enum (
    'pending', 'running', 'completed', 'failed'
);

create type user_plan as enum (
    'free', 'pro', 'enterprise'
);

create type alert_channel as enum (
    'email', 'slack'
);

-- ── Companies ────────────────────────────────────────────────────────────────

create table companies (
    id              bigint generated always as identity primary key,
    domain          text not null unique,
    name            text not null default '',
    employee_count  int,
    industry        text default '',
    hq_country      text default '',
    parent_company_id bigint references companies(id),

    procurement_status   procurement_status not null default 'unknown',
    procurement_platform procurement_platform not null default 'none',
    procurement_url      text,
    supplier_registration_url text,
    portal_url           text,

    last_crawled_at timestamptz,
    next_crawl_at   timestamptz,
    crawl_priority  int not null default 0,

    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index idx_companies_domain on companies (domain);
create index idx_companies_procurement_status on companies (procurement_status);
create index idx_companies_next_crawl on companies (next_crawl_at) where next_crawl_at is not null;

-- ── Page Snapshots ───────────────────────────────────────────────────────────

create table page_snapshots (
    id              bigint generated always as identity primary key,
    company_id      bigint not null references companies(id) on delete cascade,
    url             text not null,
    content_hash    text not null,
    text_content    text,
    fetched_at      timestamptz not null default now(),

    page_type       page_type,
    ai_classification jsonb,
    ai_confidence   real
);

create index idx_snapshots_company on page_snapshots (company_id);
create index idx_snapshots_url_hash on page_snapshots (url, content_hash);

-- ── Opportunities ────────────────────────────────────────────────────────────

create table opportunities (
    id                  bigint generated always as identity primary key,
    company_id          bigint not null references companies(id) on delete cascade,
    source_snapshot_id  bigint references page_snapshots(id),

    title       text not null,
    summary     text,
    event_type  event_type not null default 'other',

    categories  text[] default '{}',
    unspsc_codes text[] default '{}',
    geography   text default '',

    due_date          date,
    question_deadline date,
    posted_date       date,

    source_url   text,
    access_mode  access_mode not null default 'public',
    status       opportunity_status not null default 'active',

    ai_confidence       real,
    embedding           vector(1536),
    raw_extracted_fields jsonb,
    documents           jsonb default '[]',

    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index idx_opp_company on opportunities (company_id);
create index idx_opp_status on opportunities (status);
create index idx_opp_due_date on opportunities (due_date) where due_date is not null;
create index idx_opp_embedding on opportunities using ivfflat (embedding vector_cosine_ops) with (lists = 100);

-- ── Users ────────────────────────────────────────────────────────────────────

create table users (
    id                  uuid primary key default gen_random_uuid(),
    email               text not null unique,
    company_name        text default '',
    stripe_customer_id  text,
    plan                user_plan not null default 'free',
    alert_preferences   jsonb default '{"frequency": "instant", "channels": ["email"]}',
    created_at          timestamptz not null default now()
);

-- ── Subscriber Profiles ──────────────────────────────────────────────────────

create table subscriber_profiles (
    id                  bigint generated always as identity primary key,
    user_id             uuid not null references users(id) on delete cascade,
    description         text not null default '',
    categories          text[] default '{}',
    geographies         text[] default '{}',
    keywords            text[] default '{}',
    exclude_keywords    text[] default '{}',
    profile_embedding   vector(1536),
    min_employee_count  int,
    max_employee_count  int,
    target_industries   text[] default '{}',
    created_at          timestamptz not null default now(),
    updated_at          timestamptz not null default now()
);

create index idx_profiles_user on subscriber_profiles (user_id);
create index idx_profiles_embedding on subscriber_profiles using ivfflat (profile_embedding vector_cosine_ops) with (lists = 50);

-- ── Alerts ───────────────────────────────────────────────────────────────────

create table alerts (
    id              bigint generated always as identity primary key,
    user_id         uuid not null references users(id) on delete cascade,
    opportunity_id  bigint not null references opportunities(id) on delete cascade,
    relevance_score real not null,
    sent_at         timestamptz not null default now(),
    channel         alert_channel not null default 'email',
    opened_at       timestamptz,
    clicked_at      timestamptz,
    saved           boolean not null default false,
    dismissed       boolean not null default false
);

create index idx_alerts_user on alerts (user_id);
create index idx_alerts_opportunity on alerts (opportunity_id);

-- ── Crawl Jobs ───────────────────────────────────────────────────────────────

create table crawl_jobs (
    id          bigint generated always as identity primary key,
    company_id  bigint references companies(id) on delete set null,
    job_type    crawl_job_type not null,
    status      crawl_job_status not null default 'pending',
    started_at  timestamptz,
    completed_at timestamptz,
    error       text,
    metadata    jsonb default '{}',
    created_at  timestamptz not null default now()
);

create index idx_jobs_status on crawl_jobs (status);

-- ── Helper: updated_at trigger ───────────────────────────────────────────────

create or replace function update_updated_at()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

create trigger trg_companies_updated
    before update on companies
    for each row execute function update_updated_at();

create trigger trg_opportunities_updated
    before update on opportunities
    for each row execute function update_updated_at();

create trigger trg_profiles_updated
    before update on subscriber_profiles
    for each row execute function update_updated_at();
