# Aether — Supabase setup

One-time setup for the Postgres + Auth layer. Takes ~5 minutes.

## 1. Create a Supabase project

https://supabase.com/dashboard → **New project**. Pick a region near your
backend host (Railway/Fly). Save the database password somewhere safe.

## 2. Apply the schema

1. Open **SQL Editor** in the Supabase dashboard.
2. Paste the entire contents of `schema.sql`.
3. Click **Run**.

Expected: `Success. No rows returned.`

### Verify

Run each of these in the SQL editor:

```sql
-- 2 extensions
select extname from pg_extension where extname in ('pgcrypto','pgsodium');

-- 3 tables
select tablename from pg_tables where schemaname = 'public';

-- RLS enabled on all 3
select relname, relrowsecurity
from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public' and relname in ('users','projects','agent_logs');

-- 6 policies
select count(*) from pg_policies where schemaname = 'public';   -- should be 6

-- 2 SECURITY DEFINER helpers for GitHub token
select proname, prosecdef
from pg_proc p join pg_namespace n on n.oid = p.pronamespace
where n.nspname = 'public' and proname in ('set_github_token','get_github_token');

-- pgsodium key exists
select name from pgsodium.valid_key where name = 'aether_github_tokens';
```

## 3. Enable auth providers

**Dashboard → Authentication → Providers**

### Google
1. Toggle **Google** on.
2. Create OAuth credentials at https://console.cloud.google.com/apis/credentials.
3. Authorized redirect URI: `https://<project-ref>.supabase.co/auth/v1/callback`
4. Paste Client ID + Secret into Supabase. Save.

### GitHub
1. Toggle **GitHub** on.
2. Create OAuth App at https://github.com/settings/developers → **New OAuth App**.
3. Authorization callback URL: `https://<project-ref>.supabase.co/auth/v1/callback`
4. **Scopes (critical): `repo workflow`** — set under the provider's "Scopes"
   field in the Supabase dashboard, not in the GitHub app itself.
   - `repo`     — full control of repos (create + push files)
   - `workflow` — write `.github/workflows/*.yml` so Aether can push CI
     configs with generated apps
5. Paste Client ID + Secret into Supabase. Save.

## 4. Grab the keys your app needs

**Dashboard → Project Settings → API**

| Where used        | Key name                   | Variable                        |
|-------------------|----------------------------|---------------------------------|
| frontend          | Project URL                | `NEXT_PUBLIC_SUPABASE_URL`      |
| frontend          | anon public                | `NEXT_PUBLIC_SUPABASE_ANON_KEY` |
| backend           | service_role (secret)      | `SUPABASE_SERVICE_ROLE_KEY`     |
| backend           | JWT Secret                 | `SUPABASE_JWT_SECRET`           |
| backend (CI only) | Pooler connection string   | `SUPABASE_DB_URL`               |

The pooler URL lives under **Settings → Database → Connection string → URI**
(pick the pooler option, session mode, port 6543).

## 5. Test the trigger

1. **Authentication → Users → Add user → Invite user** (or sign up via your app).
2. Back in **SQL Editor**: `select * from public.users;` — the new row should
   be there, populated by the `on_auth_user_created` trigger.

## Notes on the encryption model

- `users.github_access_token` stores base64 of an AEAD-deterministic ciphertext.
- The user's UUID is bound as additional authenticated data — a ciphertext
  from user A cannot be forged onto user B's row.
- Plaintext only exists inside `set_github_token` / `get_github_token`, both
  `security definer` and callable only by `service_role`.
- Key rotation: create a second key and migrate in place; pgsodium keeps the
  old key valid for decryption.

## Forward compatibility note

Supabase is steering new projects toward **Supabase Vault** (`vault.secrets`)
for secret storage. This schema uses `pgsodium` because it ships with column
encryption primitives. If you migrate: the helpers in section 7 of
`schema.sql` are the only functions you need to rewrite — the rest of the
app depends on the `set_github_token` / `get_github_token` interface, not
the storage mechanism.
