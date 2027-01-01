# KnowledgeHQ setup and run

This guide gets the full KnowledgeHQ stack running locally on Windows with Docker Compose. It starts PostgreSQL with pgvector, applies database migrations, and runs the API, ingestion worker, and web app.

## Quick start (Windows)

### 1. Check prerequisites

- Install and start [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) using its **Linux containers / WSL 2** engine.
- Open PowerShell at the project root (the folder containing `compose.yaml`).
- Confirm Docker can reach its engine:

```powershell
docker info --format '{{.ServerVersion}}'
docker compose version
```

Both commands should print a version. If `docker info` cannot connect to the server, start or repair Docker Desktop before continuing.

### 2. Create your local environment file

Create `.env` from the checked-in template without overwriting an existing configuration:

```powershell
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
notepad .env
```

Generate two different secrets in PowerShell:

```powershell
function New-RandomHex([int]$ByteCount) {
    $bytes = New-Object byte[] $ByteCount
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return -join ($bytes | ForEach-Object { $_.ToString('x2') })
}
Write-Host "JWT_SECRET=$(New-RandomHex 48)"
Write-Host "POSTGRES_PASSWORD=$(New-RandomHex 24)"
```

Copy the generated values into the matching settings in `.env`. Keep `POSTGRES_DB=knowledge`, `POSTGRES_USER=knowledge`, and `STORAGE_BACKEND=local` for a default local setup. Save the file.

`OPENAI_API_KEY` may be left blank to start the site and verify the API. A valid API key with access to the configured models is required for document indexing and AI answers. API usage can incur charges. Keep `.env` private; never paste its contents into an issue or commit it.

> **Existing installation:** Keep the database name, user, and password already associated with its PostgreSQL volume. Changing `POSTGRES_PASSWORD` in `.env` does not change the password inside an initialized database.

### 3. Build and start

From the project root:

```powershell
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Compose configuration is invalid; correct the reported error.' }

docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw 'Startup failed; inspect the service logs below.' }
```

The first build downloads images and packages and may take several minutes. Compose waits for PostgreSQL, runs Alembic migrations, and then starts the API, worker, and frontend.

### 4. Confirm it is ready

```powershell
docker compose ps -a
Invoke-RestMethod -Uri 'http://localhost:8080/api/health' -TimeoutSec 10
docker compose exec backend alembic current
```

Expected:

- `db` is healthy; `backend` and `frontend` are running; `worker` is running.
- `migrate` is `Exited (0)` — this is the successful result for the one-shot migration service.
- The health response is `status: ok`.
- Alembic reports `0006_rate_limit_window_start (head)`.

If a service has failed or the health request does not return `ok`, see [Troubleshooting](#troubleshooting).

### 5. Open the app

| What | Address |
| --- | --- |
| KnowledgeHQ | <http://localhost:8080> |
| API health | <http://localhost:8080/api/health> |
| Interactive API docs | <http://localhost:8080/api/docs> |

Register the first account with **Create account → New organization**. Use fictional test data. There is no pre-created user.

To try AI features, upload the fictional policies in `demo/`, wait for each document to show **Indexed**, and ask a question such as “How many paid annual leave days do full-time employees receive?” Open the citation and check its supporting passage. Indexing and chat use external AI APIs and may incur charges; do not upload confidential documents.

## Everyday commands

Run these from the project root:

```powershell
# Check service state
docker compose ps -a

# Follow worker logs while documents are being indexed (Ctrl+C stops following)
docker compose logs -f worker

# Inspect recent errors
docker compose logs --tail 100 backend worker migrate

# Stop containers but keep database and document data
docker compose stop

# Start them again later
docker compose up -d
```

Use `docker compose down` only when you want to remove the containers and network; named database and document volumes are retained. **Do not use `docker compose down -v` as a troubleshooting step**: it permanently deletes the local database and stored documents.

## Run tests

### Offline backend unit tests

These tests do not call an AI provider or require a running PostgreSQL service:

```powershell
$project = (Get-Location).Path
docker compose run --rm --no-deps `
  --volume "${project}:/workspace:ro" `
  --workdir /workspace/backend backend `
  python -m unittest discover -s tests -p test_unit.py -v
```

The read-only mount gives tests access to the repository's demo and documentation fixtures.

### PostgreSQL integration tests

The integration suite creates test users and documents. Run it against a separate Compose project/database, **not the database containing your local app data**:

```powershell
$testProject = "knowledgehq-test-$([guid]::NewGuid().ToString('N').Substring(0,8))"
docker compose -p $testProject up -d db
if ($LASTEXITCODE -ne 0) { throw 'Could not start the isolated test database.' }

docker compose -p $testProject run --rm migrate
if ($LASTEXITCODE -ne 0) { throw 'Test database migration failed.' }

docker compose -p $testProject run --rm --no-deps `
  --volume "${project}:/workspace:ro" `
  --workdir /workspace/backend `
  -e RUN_INTEGRATION=1 backend `
  python -m pytest -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { throw 'Integration tests failed.' }

docker compose -p $testProject down
```

The tests replace AI calls with a mock provider. The read-only repository mount supplies the documentation and demo fixtures used by some tests. The final `down` removes test containers but intentionally leaves the isolated test volume intact. If you want to remove that disposable test database, run this only while `$testProject` still contains the generated test project name:

```powershell
docker compose -p $testProject down --volumes
```

Do not point either command at the default Compose project.

### Frontend production build

The frontend TypeScript check and production build run as part of `docker compose up --build -d`. To rebuild it explicitly:

```powershell
docker compose build frontend
```

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `docker info` cannot connect | Start Docker Desktop, wait for the Linux engine to finish starting, then retry. |
| Compose reports missing `POSTGRES_PASSWORD` or invalid `JWT_SECRET` | Check that `.env` exists at the project root and replace the template values. Do not print or share secret values. |
| Port 8080 is already in use | Identify the existing listener before stopping it, or change the published port in `compose.yaml` and use the new port in the browser URL. |
| `migrate` exits with an error | Run `docker compose logs --tail 100 db migrate`. Resolve the first database, credential, or migration error before restarting dependent services. |
| Database password authentication fails | `.env` may not match the password used when the existing database volume was initialized. Restore the original working credential or plan a deliberate credential rotation; do not delete the volume to bypass the error. |
| API health is unavailable | Run `docker compose ps -a` and `docker compose logs --tail 100 backend db migrate`. The API health endpoint also checks database connectivity. |
| Uploads stay queued or fail | Check `docker compose ps -a` and `docker compose logs --tail 100 worker`. Confirm the provider key, model access, network, and quota before retrying. |
| AI requests fail but the site opens | Confirm `OPENAI_API_KEY` and configured model access in `.env`, then recreate the API and worker: `docker compose up -d --force-recreate backend worker`. |

After fixing configuration or source code, rebuild and restart with:

```powershell
docker compose up --build -d
```

For database backups and recovery, follow [Backup and recovery](docs/backup-recovery.md). For system design and API details, see [Architecture](docs/architecture.md) and [API reference](docs/api.md).
