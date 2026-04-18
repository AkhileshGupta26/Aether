-- =============================================================================
-- Aether — Supabase schema
-- Run this in a fresh Supabase project's SQL editor.
-- Safe to re-run: uses CREATE IF NOT EXISTS / CREATE OR REPLACE where possible.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Extensions
-- -----------------------------------------------------------------------------
-- pgcrypto: gen_random_uuid() and other crypto primitives
-- pgsodium: column-level authenticated encryption for GitHub tokens
create extension if not exists pgcrypto  with schema extensions;
create extension if not exists pgsodium;


-- -----------------------------------------------------------------------------
-- 2. Tables
-- -----------------------------------------------------------------------------

-- public.users — mirrors auth.users with app-specific fields.
-- Populated automatically via the trigger at the bottom of this file.
create table if not exists public.users (
  id                   uuid        primary key references auth.users(id) on delete cascade,
  email                text        not null,
  display_name         text,
  avatar_url           text,
  github_access_token  text,                       -- pgsodium ciphertext, base64
  github_username      text,
  created_at           timestamptz not null default now()
);

-- public.projects — one row per user-created app.
create table if not exists public.projects (
  id              uuid        primary key default gen_random_uuid(),
  user_id         uuid        not null references public.users(id) on delete cascade,
  name            text        not null,
  description     text,
  status          text        not null default 'idle'
                              check (status in ('idle','building','success','error')),
  last_prompt     text,
  preview_url     text,
  git_repo_url    text,
  source_files    jsonb,                           -- { "path/to/file": "contents" }
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now(),
  last_built_at   timestamptz
);

-- public.agent_logs — append-only event stream from the multi-agent pipeline.
create table if not exists public.agent_logs (
  id          bigserial   primary key,
  project_id  uuid        not null references public.projects(id) on delete cascade,
  session_id  uuid        not null,
  agent       text        not null check (agent in ('architect','developer','debugger','system')),
  type        text        not null check (type  in ('thinking','code','log','error','status')),
  content     jsonb       not null,
  created_at  timestamptz not null default now()
);


-- -----------------------------------------------------------------------------
-- 3. Indexes
-- -----------------------------------------------------------------------------
create index if not exists projects_user_updated_idx
  on public.projects (user_id, updated_at desc);

create index if not exists agent_logs_project_created_idx
  on public.agent_logs (project_id, created_at desc);


-- -----------------------------------------------------------------------------
-- 4. updated_at auto-touch trigger on projects
-- -----------------------------------------------------------------------------
create or replace function public.tg_set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

drop trigger if exists projects_updated_at on public.projects;
create trigger projects_updated_at
  before update on public.projects
  for each row
  execute function public.tg_set_updated_at();


-- -----------------------------------------------------------------------------
-- 5. auth.users → public.users replication trigger
--    Keeps public.users in sync with Supabase Auth.
-- -----------------------------------------------------------------------------
create or replace function public.tg_handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.users (id, email, display_name, avatar_url)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'name',      new.raw_user_meta_data ->> 'full_name'),
    coalesce(new.raw_user_meta_data ->> 'avatar_url')
  )
  on conflict (id) do update
    set email        = excluded.email,
        display_name = coalesce(excluded.display_name, public.users.display_name),
        avatar_url   = coalesce(excluded.avatar_url,   public.users.avatar_url);
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert or update on auth.users
  for each row
  execute function public.tg_handle_new_user();


-- -----------------------------------------------------------------------------
-- 6. Row-Level Security
-- -----------------------------------------------------------------------------
alter table public.users      enable row level security;
alter table public.projects   enable row level security;
alter table public.agent_logs enable row level security;

-- users: can read/update only self. No insert (handled by trigger). No delete.
drop policy if exists users_select_self on public.users;
create policy users_select_self on public.users
  for select using (id = auth.uid());

drop policy if exists users_update_self on public.users;
create policy users_update_self on public.users
  for update using (id = auth.uid()) with check (id = auth.uid());

-- projects: full CRUD scoped to owner.
drop policy if exists projects_select_own on public.projects;
create policy projects_select_own on public.projects
  for select using (user_id = auth.uid());

drop policy if exists projects_insert_own on public.projects;
create policy projects_insert_own on public.projects
  for insert with check (user_id = auth.uid());

drop policy if exists projects_update_own on public.projects;
create policy projects_update_own on public.projects
  for update using (user_id = auth.uid()) with check (user_id = auth.uid());

drop policy if exists projects_delete_own on public.projects;
create policy projects_delete_own on public.projects
  for delete using (user_id = auth.uid());

-- agent_logs: readable by owner of the parent project. Writes are service-role
-- only (enforced by absence of insert/update/delete policies — RLS denies by
-- default).
drop policy if exists agent_logs_select_own on public.agent_logs;
create policy agent_logs_select_own on public.agent_logs
  for select using (
    exists (
      select 1 from public.projects p
      where p.id = agent_logs.project_id and p.user_id = auth.uid()
    )
  );


-- -----------------------------------------------------------------------------
-- 7. pgsodium-backed encryption for users.github_access_token
--    Plaintext never leaves these helper functions; backend calls them
--    exclusively via the service_role JWT.
-- -----------------------------------------------------------------------------

-- Create a managed encryption key (idempotent: skips if name already exists).
do $$
begin
  if not exists (select 1 from pgsodium.valid_key where name = 'aether_github_tokens') then
    perform pgsodium.create_key(key_type := 'aead-det', name := 'aether_github_tokens');
  end if;
end
$$;

-- Setter: encrypts plaintext, binds ciphertext to user id via AEAD additional data.
create or replace function public.set_github_token(p_user_id uuid, p_plaintext text)
returns void
language plpgsql
security definer
set search_path = public, pgsodium
as $$
declare
  v_key_id uuid;
  v_cipher bytea;
begin
  select id into v_key_id
  from pgsodium.valid_key
  where name = 'aether_github_tokens'
  limit 1;

  if v_key_id is null then
    raise exception 'aether_github_tokens key not found';
  end if;

  v_cipher := pgsodium.crypto_aead_det_encrypt(
    message    := convert_to(p_plaintext, 'utf8'),
    additional := convert_to(p_user_id::text, 'utf8'),
    key_uuid   := v_key_id
  );

  update public.users
     set github_access_token = encode(v_cipher, 'base64')
   where id = p_user_id;
end;
$$;

-- Getter: decrypts. Returns null if no token stored.
create or replace function public.get_github_token(p_user_id uuid)
returns text
language plpgsql
security definer
set search_path = public, pgsodium
as $$
declare
  v_key_id uuid;
  v_cipher bytea;
  v_plain  bytea;
  v_b64    text;
begin
  select id into v_key_id
  from pgsodium.valid_key
  where name = 'aether_github_tokens'
  limit 1;

  select github_access_token into v_b64
  from public.users
  where id = p_user_id;

  if v_b64 is null or v_b64 = '' then
    return null;
  end if;

  v_cipher := decode(v_b64, 'base64');
  v_plain := pgsodium.crypto_aead_det_decrypt(
    ciphertext := v_cipher,
    additional := convert_to(p_user_id::text, 'utf8'),
    key_uuid   := v_key_id
  );

  return convert_from(v_plain, 'utf8');
end;
$$;

-- Lock the helpers down to service_role only.
revoke execute on function public.set_github_token(uuid, text) from public, anon, authenticated;
revoke execute on function public.get_github_token(uuid)       from public, anon, authenticated;
grant  execute on function public.set_github_token(uuid, text) to   service_role;
grant  execute on function public.get_github_token(uuid)       to   service_role;


-- -----------------------------------------------------------------------------
-- 8. Sanity sentinel
-- -----------------------------------------------------------------------------
-- After applying, this should return 6:
--   select count(*) from pg_policies where schemaname = 'public';
