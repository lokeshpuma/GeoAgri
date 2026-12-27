-- GeoAgri PRD v4.0 §8 — Initial Supabase Schema (Postgres + PostGIS + pgvector + RLS)

create extension if not exists vector;
create extension if not exists postgis;

create table if not exists plots (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users on delete cascade,
  name text,
  geom geography(polygon, 4326) not null,
  area_ha numeric,
  district text,
  created_at timestamptz default now()
);

create table if not exists reports (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users on delete cascade,
  plot_id uuid references plots on delete cascade,
  inputs jsonb,
  result jsonb,
  sources jsonb,
  engine_version text,
  created_at timestamptz default now()
);

create table if not exists chat_messages (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users on delete cascade,
  report_id uuid references reports on delete set null,
  role text check (role in ('user', 'assistant', 'system')),
  content text,
  citations jsonb,
  rating smallint,
  created_at timestamptz default now()
);

create table if not exists issue_log (
  id bigint generated always as identity primary key,
  user_id uuid references auth.users on delete set null,
  report_id uuid references reports on delete set null,
  kind text,
  message text,
  context jsonb,
  status text default 'open',
  created_at timestamptz default now()
);

create table if not exists doc_chunks (
  id bigint generated always as identity primary key,
  title text,
  source_url text,
  lang text default 'en',
  content text,
  embedding vector(768),
  tsv tsvector generated always as (to_tsvector('simple', coalesce(content, ''))) stored
);

create index if not exists doc_chunks_embedding_idx on doc_chunks using hnsw (embedding vector_cosine_ops);
create index if not exists doc_chunks_tsv_idx on doc_chunks using gin (tsv);

alter table plots enable row level security;
alter table reports enable row level security;
alter table chat_messages enable row level security;
alter table issue_log enable row level security;
alter table doc_chunks enable row level security;

drop policy if exists own_plots on plots;
create policy own_plots on plots for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists own_reports on reports;
create policy own_reports on reports for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists own_chats on chat_messages;
create policy own_chats on chat_messages for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists add_issue on issue_log;
create policy add_issue on issue_log for insert
  with check (auth.uid() = user_id);

-- doc_chunks has no public policy: backend service-role access only.
