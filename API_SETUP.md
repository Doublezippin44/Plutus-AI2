# Plutus-AI2 — Fix AI API authentication

## Critical: rotate leaked secrets

This repository previously committed `config/.env` publicly. Removing it from
the latest commit does NOT erase old commit history. Treat every credential in
that file as compromised and immediately revoke/rotate all of them:
`GROQ_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_API_KEY`, and Django
`SECRET_KEY`. Audit usage and unexpected charges in each provider.

An earlier revision tracked `db.sqlite3`. Check locally whether it contains real
account or chat data; if it does, treat it as exposed. Untracking the file does
not purge Git history. Coordinate any history cleanup separately.

**Before deploying this change over an existing service:** securely back up the
*running* database, restore that backup onto persistent storage, set
`SQLITE_DATABASE_PATH` to the restored database's absolute path, and run
`python manage.py migrate` before serving traffic. Verify existing accounts and
data after deployment. Do not use the public Git copy as a backup. For a fresh
development install, `python manage.py migrate` creates a clean local database.

## Fix the running site on Render

1. Create a **new** Groq key at https://console.groq.com/keys.
2. In the Render dashboard open the **Web Service** running this app,
   then **Environment**.
3. Set `GROQ_API_KEY` to the **new** key. Do not add the key to GitHub.
   If the service already defines this variable, replace its value.
4. Rotate `SECRET_KEY` and update its Render environment value.
   Rotating it may log users out. Update `ALLOWED_HOSTS` for your actual domain.
5. Save the environment changes and deploy/redeploy the latest commit.
6. Log in and send a short test chat prompt. A 401 indicates a rejected key;
   429 indicates rate limiting/quota; a missing-key message means the environment
   variable was not supplied to the running process.
7. Revoke the old key(s). Do not paste API keys into an issue, chat, or commit.

Local development: copy `.env.example` to `.env` and replace placeholders.
The Django settings also supports a legacy local `config/.env`, but that file
must never be committed.

The Groq model is set by `GROQ_MODEL`, default
`openai/gpt-oss-120b`. If the model is unavailable for the specific
provider account, pick a model shown in the Groq console.

## Check the fix locally

```sh
SECRET_KEY=test-only-django-key python manage.py test assistant
```

With no `GROQ_API_KEY`, the endpoint returns a clean 503 and
`missing_api_key`. With an invalid key, it returns 503 and
`invalid_api_key`. Provider rate limits return 429 rather than a misleading
200 response.

**Important:** Updating GitHub cannot create a new Groq credential or change
a Render environment variable by itself.

## Prepare the private PostgreSQL account restore

1. Have the database owner provision a dedicated, non-public schema such as
   `plutus_app`, owned by a least-privilege Django role. Do not expose this schema
   to a database API or use a database administrator credential for the app.
   Use a direct connection or session-mode pooler, not a transaction-mode pooler.
2. Configure `PLUTUS_DATABASE_URL` and `PLUTUS_DB_SCHEMA` as private deployment
   environment variables. Do not put a connection URL with a password in Git.
3. From a trusted workstation with appropriate access, run Django migrations
   against the empty, dedicated target. Keep the service on the old database
   until the target is verified. Run:
   `python manage.py restore_snapshot_accounts /private/path/snapshot.sqlite3`
   for a count-only dry run. With the target verified, pass `--apply` once.
4. The restore retains usernames and active status only (and an original join
   date if timezone-aware). It does not import passwords, sessions, chats,
   email addresses, or staff permissions. Manually verify owners before
   assigning a fresh password through a secure channel. Create a new
   administrator separately if needed.
5. Before pointing Render to the new target, verify migration state, restored
   account counts, a recovered sign-in, and backups. Rotate exposed credentials.
   On Render, set `GROQ_MODEL=openai/gpt-oss-120b` or another supported model.
