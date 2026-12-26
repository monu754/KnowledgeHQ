# KnowledgeHQ — Complete Windows Setup and Run Guide

This is the step-by-step local installation, operation, testing, and troubleshooting runbook for the KnowledgeHQ Enterprise AI Knowledge Assistant. It assumes Windows, PowerShell, and the project located at `D:\Projects\RAG`.

**Recommended method:** Docker Compose. It sets up the React frontend, FastAPI backend, PostgreSQL 16 with pgvector, Alembic migrations, and background ingestion worker together. You do not need to manually install PostgreSQL, Node.js, or Python for the normal Docker setup.

**Important verification limitation:** The project has passed offline unit checks, but full Docker startup, real PostgreSQL integration, frontend compilation, and live AI evaluation have not been verified in the authoring environment. A running Docker engine, internet access, and a working API account are external prerequisites. Follow the checkpoints below rather than assuming that successful installation means the whole application works. Do not upload real company documents before the security and RAG tests pass.

## Contents

1. [Understand what will run](#1-understand-what-will-run)
2. [Prepare Windows and Docker](#2-prepare-windows-and-docker)
3. [Open and verify the project folder](#3-open-and-verify-the-project-folder)
4. [Create your OpenAI API key](#4-create-your-openai-api-key)
5. [Configure the environment file](#5-configure-the-environment-file)
6. [Check prerequisites before starting](#6-check-prerequisites-before-starting)
7. [Build and start the application](#7-build-and-start-the-application)
8. [Verify all services](#8-verify-all-services)
9. [Create your first organisation](#9-create-your-first-organisation)
10. [Upload and index sample documents](#10-upload-and-index-sample-documents)
11. [Test the AI assistant and citations](#11-test-the-ai-assistant-and-citations)
12. [Test roles and tenant isolation](#12-test-roles-and-tenant-isolation)
13. [Use the application day to day](#13-use-the-application-day-to-day)
14. [Run automated tests](#14-run-automated-tests)
15. [Run the full 50-question RAG evaluation](#15-run-the-full-50-question-rag-evaluation)
16. [Troubleshoot common problems](#16-troubleshoot-common-problems)
17. [Final verification checklist](#17-final-verification-checklist)

---

## 1. Understand what will run

| Component | Technology | Function |
|---|---|---|
| `frontend` | React, TypeScript, Nginx | Web interface, reverse proxy to API |
| `backend` | FastAPI, Python 3.12 | Authentication, document APIs, chat, analytics |
| `db` | PostgreSQL 16 + pgvector | Users, tenants, documents, embeddings, conversations and other records |
| `migrate` | Alembic | One-time schema upgrades before the application starts |
| `worker` | Python background process | Extracts documents, chunks text, generates embeddings, indexes and cleans up data |
| OpenAI API | External model provider | Embedding, answer generation and verification |

Docker connects the services on a private container network. By default, only Nginx is reachable from your Windows computer, at `http://localhost:8080`. Do not try to open port 8000 or 5432 directly: those ports are internal to the Compose network. The database and documents live in named Docker volumes; stopping containers does not delete them.

### What you need

- A supported Windows version with hardware virtualization enabled and WSL 2 available. Check Docker's [current Windows requirements](https://docs.docker.com/desktop/setup/install/windows-install/) before installing.
- Docker Desktop installed, opened, and running its Linux container engine.
- Reliable internet access for the initial image and package downloads and for AI API calls.
- Adequate RAM and free disk space for WSL, Docker images, build caches and PostgreSQL data. Keep several gigabytes of free disk space beyond the source code itself.
- A valid OpenAI API key with access to the configured chat and embedding models and sufficient API quota.
- A modern browser. VS Code or another text editor is optional.

You do **not** need an AWS account, an S3 bucket, a GitHub repository, a public domain, or a separate PostgreSQL installation for this local setup. AWS infrastructure is a separate, potentially billable deployment path.

## 2. Prepare Windows and Docker

### 2.1 Enable virtualization and check WSL

1. Press `Ctrl + Shift + Esc` to open Task Manager.
2. Open **Performance > CPU** and look for **Virtualization: Enabled**.
3. If disabled, enable the virtualization setting in your computer's BIOS/UEFI following the manufacturer's instructions. On a managed machine, ask the administrator rather than changing security settings yourself.
4. Search for **PowerShell** in the Start menu, right-click it and choose **Run as administrator**.
5. Check WSL:

```powershell
wsl --status
wsl --version
```

If WSL is not installed, run:

```powershell
wsl --install
```

Restart Windows when prompted. Finish any Ubuntu first-launch setup if Windows opens it. Docker does not require you to develop inside Ubuntu; the remaining project commands run in Windows PowerShell.

If WSL already exists, update it instead of reinstalling it:

```powershell
wsl --update
wsl --status
wsl --version
```

If updates ask for a restart, restart Windows. See Microsoft's [WSL installation guide](https://learn.microsoft.com/windows/wsl/install) if the command is unavailable or reports an operating-system compatibility error.

### 2.2 Install Docker Desktop

1. Visit the [official Docker Desktop installation page](https://docs.docker.com/desktop/setup/install/windows-install/).
2. Download the installer matching your Windows architecture.
3. Open the installer. Select the WSL 2 option when offered.
4. Complete installation and restart Windows if requested.
5. Open **Docker Desktop** from the Start menu. Accept the applicable terms.
6. Wait for the Docker engine to finish starting. In **Settings > General**, use the WSL 2 based engine if available. The application requires Linux containers, not Windows containers.
7. Open a fresh, ordinary Windows PowerShell window.

### 2.3 Verify Docker actually works

Run the following one command at a time:

```powershell
docker version
docker compose version
docker info --format '{{.ServerVersion}}'
```

**Expected:** `docker version` shows both `Client` and `Server`; the other commands report a Compose version and a server version. A Client section alone does not mean Docker is running.

Optional first container test (downloads a small image):

```powershell
docker run --rm hello-world
```

**Expected:** a successful hello-world message.

If Docker says it cannot connect to the daemon or engine, stop here and see [Section 16](#16-troubleshoot-common-problems). Installing Python or npm will not fix an unavailable Docker engine.

## 3. Open and verify the project folder

Your project is already located at `D:\Projects\RAG`. If using an archive on a different computer, extract the latest `KnowledgeHQ_Engineering_Audit.zip` into an empty folder first; do not overwrite newer source files. The correct root contains `compose.yaml`, not another nested project folder.

Open normal PowerShell. Run:

```powershell
Set-Location -LiteralPath 'D:\Projects\RAG'
Get-Location
Get-ChildItem -Force
```

If you extracted the project elsewhere, substitute the actual path in every root-directory command. You should see the following structure:

```text
RAG/
  backend/                  FastAPI, migrations, tests and worker
  frontend/                 React, TypeScript and Nginx
  demo/                     Fictional policy documents and evaluation tools
  docs/                     Architecture, API, audit and deployment documentation
  infra/                    Optional AWS infrastructure templates
  .github/                  CI/CD workflows
  .env.example              Copy to .env and configure secrets locally
  .gitignore
  compose.yaml              Docker service definitions
  README.md
  SETUP_AND_RUN.md          This guide
```

Check the required files explicitly:

```powershell
Test-Path .\compose.yaml
Test-Path .\.env.example
Test-Path .\backend\Dockerfile
Test-Path .\frontend\Dockerfile
Test-Path .\demo\evaluation.json
```

**Expected:** every command prints `True`. If any prints `False`, find the actual project root or obtain the missing source files before continuing. Do not run Compose from `backend` or `frontend` unless explicitly instructed.

Optional: open the folder in VS Code using **File > Open Folder > D:\Projects\RAG**. An integrated PowerShell terminal works as well.

## 4. Create your OpenAI API key

The app makes genuine external AI requests. A ChatGPT login or subscription is not an API key, and API billing is separate. A working key alone is not sufficient if its project has no usable quota or model permissions.

1. Open [OpenAI Platform](https://platform.openai.com/) and sign in.
2. Select or create a project dedicated to this local development app.
3. Open the account's [API billing settings](https://platform.openai.com/settings/organization/billing/overview). Check whether your API project has available credits or a payment method; configure billing only if you accept possible charges.
4. Check your project's model access and rate limits and configure spend alerts/limits as appropriate. A budget alert should not be assumed to enforce a guaranteed spending cap.
5. Open the [API keys page](https://platform.openai.com/api-keys).
6. Create a new secret key with permission to use the required API endpoints/models.
7. Copy the secret immediately. Store it privately. You will paste it into `.env` in the next section, not here, in the README, or in frontend source.

The default generation model is `gpt-4o-mini`, and the default embedding model is `text-embedding-3-small`. The provider needs to support the configured JSON answer contract and 1,536-dimensional embeddings. If you select a different provider or model, compatibility must be tested rather than assumed.

**Cost warning:** first-time document indexing uses embedding requests. Chat can use an embedding request, a generation request and a verification request. The optional complete evaluation makes many more requests. There is no guaranteed free API usage. If you leave the API key blank, the local app can be started for basic non-AI checks, but live indexing and AI chat will not work.

Official references: [API key help](https://help.openai.com/en/articles/4936850-where-do-i-find-my-openai-api-key), [API key security](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety), [separate API billing](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform), and [current API pricing](https://openai.com/api/pricing/).

## 5. Configure the environment file

### 5.1 Create `.env` safely

From the project root:

```powershell
Set-Location -LiteralPath 'D:\Projects\RAG'
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
Get-Item -LiteralPath '.env' | Select-Object Name, Length
```

**Expected:** a file named `.env` exists. The `if` prevents accidentally overwriting a previously configured file. In Windows File Explorer, enable **View > Show > File name extensions** if needed; `.env.txt` is not the right filename.

### 5.2 Generate a secure JWT secret and database password

Run this block in PowerShell **once for a new installation**. No Python installation is required.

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

**Expected:** two lines containing different random hexadecimal values. Keep these values private. Copy the value (the part after `=`) of each line to the corresponding setting inside `.env`. The hex database password avoids URL-reserved characters in the Compose-generated connection string.

Do not generate a different password every time you run the app. PostgreSQL initializes its user and password on the first creation of the database volume; editing `.env` alone does not change the password in an existing database. Changing the JWT secret invalidates existing login tokens. For an existing installation, preserve its original working values.

### 5.3 Edit the file

```powershell
notepad .env
```

Find and replace the relevant entries. This is a **template illustrating what to fill in**, not a set of real secrets to copy literally:

```dotenv
JWT_SECRET=YOUR_GENERATED_JWT_SECRET
POSTGRES_DB=knowledge
POSTGRES_USER=knowledge
POSTGRES_PASSWORD=YOUR_GENERATED_DATABASE_PASSWORD
OPENAI_API_KEY=YOUR_ACTUAL_OPENAI_API_KEY
CHAT_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small
MODEL_PRICING_JSON={}
STORAGE_BACKEND=local
S3_BUCKET=
AWS_REGION=ap-south-1
```

Keep the other lines already present in `.env.example`. Use one `KEY=value` per line, with no unnecessary spaces or duplicate keys. Replace all three relevant placeholders with your actual values. Keep `STORAGE_BACKEND=local` and leave `S3_BUCKET` empty for local development. Do not manually set `DATABASE_URL` to `localhost`; Compose constructs the internal database URL using `db:5432`.

Save in Notepad using `Ctrl + S`, then close it. Use the existing file, rather than Save As with a `.txt` extension.

### 5.4 Understand the default settings

| Variable | Default | Purpose |
|---|---|---|
| `JWT_SECRET` | Must be replaced | Token signing; minimum 32 characters |
| `POSTGRES_DB`, `POSTGRES_USER` | `knowledge` | Database and user |
| `POSTGRES_PASSWORD` | Must be replaced | Database authentication |
| `OPENAI_API_KEY` | Empty; fill for AI | Server-side API credential |
| `CHAT_MODEL` | `gpt-4o-mini` | Answer generation |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Vector generation |
| `VERIFIER_MODEL` | Optional; defaults to chat model | Independent claim verification |
| `OPENAI_BASE_URL` | Optional; unset | Compatible alternative endpoint |
| `MAX_UPLOAD_MB` | `10` | Maximum document upload size in MB |
| `MAX_DOCUMENT_CHARS` | `500000` (code default) | Extracted character limit |
| `CHUNK_SIZE` | `1400` | Maximum characters per chunk |
| `CHUNK_OVERLAP` | `200` | Context overlap |
| `TOP_K` | `6` | Selected evidence chunks |
| `RETRIEVAL_CANDIDATES` | `30` | Candidate retrieval count |
| `RETRIEVAL_THRESHOLD` | `0.35` | Minimum vector similarity |
| `RETRIEVAL_MODE` | `exact` | Recall-first tenant-filtered vector search |
| `RERANK_ENABLED` | `true` | Rerank retrieved evidence |
| `MAX_CONTEXT_CHARS` | `12000` | Maximum evidence context |
| `VERIFY_CLAIMS` | `true` | Verify generated claims against quoted evidence |
| `PROVIDER_TIMEOUT_SECONDS` | `25` | Provider call timeout |
| `PROVIDER_MAX_RETRIES` | `1` | Bounded retry count |
| `ORGANIZATION_CHAT_LIMIT` | `120` | Organisation chat quota per rate-limit window |
| `ORGANIZATION_UPLOAD_LIMIT` | `40` | Organisation upload quota per rate-limit window |
| `CORS_ORIGINS` | `http://localhost:8080,http://localhost:5173` | Local allowed origins |
| `MODEL_PRICING_JSON` | `{}` | Exact model-ID pricing map, USD per million tokens |

Leave retrieval and chunking settings unchanged for the first run. If you later change embeddings, the embedding dimensions must remain compatible, and existing documents need to be reindexed. Reindex after changing chunking too. Do not assume that lower retrieval thresholds or more context automatically improve answer quality; measure using the evaluation protocol.

Cost estimates use configured rates for the actual model IDs reported by the provider. `{}` is valid and reports unpriced usage rather than pretending all calls cost zero. Consult the README and current pricing before setting rates. API bills can exceed the estimate.

### 5.5 Validate the environment without printing secrets

Run this check from the root:

```powershell
$settings = @{}
Get-Content -LiteralPath '.env' | ForEach-Object {
    if ($_ -match '^([A-Z][A-Z0-9_]*)=(.*)$') {
        if ($settings.ContainsKey($Matches[1])) { throw "Duplicate setting: $($Matches[1])" }
        $settings[$Matches[1]] = $Matches[2]
    }
}
if ($settings.JWT_SECRET.Length -lt 32 -or $settings.JWT_SECRET -match '^(replace-this-|YOUR_)') {
    throw 'Set a strong generated JWT_SECRET in .env'
}
if ($settings.POSTGRES_PASSWORD.Length -lt 16 -or $settings.POSTGRES_PASSWORD -eq 'knowledge_dev_only' -or $settings.POSTGRES_PASSWORD -match '^(YOUR_|replace-this-)') {
    throw 'Set the generated POSTGRES_PASSWORD in .env'
}
if ($settings.STORAGE_BACKEND -ne 'local') { throw 'Set STORAGE_BACKEND=local for this runbook' }
if ([string]::IsNullOrWhiteSpace($settings.OPENAI_API_KEY) -or $settings.OPENAI_API_KEY -match '^YOUR_') {
    Write-Warning 'No real API key set. AI indexing and chat will not work.'
} else { Write-Host 'API key is present (not proof that it is valid).' }
Write-Host 'Local environment checks complete.'
Remove-Variable settings
```

This checks presence and basic configuration, not whether the provider has accepted the credential. Correct errors before building. Never share your `.env`, raw Compose configuration output, API keys or login tokens. `.gitignore` excludes `.env`, but verify secret exclusion yourself before any Git push.

## 6. Check prerequisites before starting

### 6.1 Verify internet connectivity

The first build needs Docker Hub, PyPI and npm. The live AI features also need access to the provider. Check DNS and HTTPS connectivity:

```powershell
foreach ($domain in @('registry-1.docker.io','pypi.org','registry.npmjs.org','api.openai.com')) {
    Resolve-DnsName $domain -ErrorAction Continue
    Test-NetConnection $domain -Port 443 -InformationLevel Quiet
}
```

Each `Test-NetConnection` should report `True`. These are host checks, not proof of container network access or valid API authorization. Docker image pulls and builds make the more meaningful network checks. Use approved corporate proxy/DNS settings if required; do not disable your firewall or certificate checks.

### 6.2 Check port 8080

```powershell
Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
```

No output normally means no listener. If your existing KnowledgeHQ frontend is already running there, you can reuse it. For an unrelated listener, identify it first using its `OwningProcess` value:

```powershell
Get-Process -Id PROCESS_ID
```

Replace `PROCESS_ID` with the displayed number. Do not terminate an unfamiliar process. Alternatively edit `compose.yaml` to change only the published frontend port from `127.0.0.1:8080:8080` to `127.0.0.1:8081:8080`. If using 8081, update `CORS_ORIGINS` in `.env` to `http://localhost:8081,http://localhost:5173` and substitute 8081 in every browser and health-check URL below. Keep the internal Nginx port at 8080.

### 6.3 Check Compose configuration (without exposing secrets)

```powershell
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Compose configuration failed. Fix the error before continuing.' }
docker compose config --services
```

**Expected services:** `db`, `migrate`, `backend`, `worker`, `frontend` (possibly in a different order). Do not run or share unredacted `docker compose config`; resolved values may include credentials.

## 7. Build and start the application

Run each command in the same PowerShell terminal from the project root. The first build is typically much slower than later starts; download time depends on the connection and Docker cache.

### 7.1 Pull the PostgreSQL image

```powershell
docker compose pull db
if ($LASTEXITCODE -ne 0) { throw 'Database image pull failed. Check Docker and network access.' }
```

This pulls the PostgreSQL 16 image with pgvector. A plain PostgreSQL image is not an interchangeable replacement unless the extension is separately installed.

### 7.2 Build application images

```powershell
docker compose build
if ($LASTEXITCODE -ne 0) { throw 'Build failed. Read the first actual error in the build log.' }
```

The backend installs `backend/requirements.txt`; the frontend's Dockerfile installs npm dependencies and runs the production TypeScript/React build. Docker automatically downloads base Python, Node and Nginx images. Wait until the command completes successfully. A download or TypeScript error must be resolved before proceeding.

### 7.3 Start everything

```powershell
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Startup failed. Inspect service status and logs in Section 8.' }
```

`-d` starts in the background. The startup order is:

1. PostgreSQL initializes and its health check passes.
2. The `migrate` service runs `alembic upgrade head`, creates the necessary extension/schema, and exits successfully.
3. The API and ingestion worker start.
4. The API health check passes.
5. Nginx starts and publishes the frontend on localhost.

Do not close Docker Desktop while the application is running. You can close your PowerShell terminal because containers are detached.

## 8. Verify all services

### 8.1 Inspect service status

```powershell
docker compose ps -a
```

Expected results (container names and uptime will vary):

| Service | Expected state |
|---|---|
| `db` | Running / healthy |
| `migrate` | Exited (0) — this is normal |
| `backend` | Running / healthy |
| `worker` | Running |
| `frontend` | Running; published `127.0.0.1:8080->8080/tcp` |

If anything is restarting, exited with a nonzero code, or unhealthy, read its logs first:

```powershell
docker compose logs --tail 100 db
docker compose logs --tail 100 migrate
docker compose logs --tail 100 backend
docker compose logs --tail 100 worker
docker compose logs --tail 100 frontend
```

Do not continue merely because a browser loads. The worker can fail independently of the website.

### 8.2 Verify the database and pgvector extension

With the default database and username:

```powershell
docker compose exec db pg_isready -U knowledge -d knowledge
docker compose exec db psql -U knowledge -d knowledge -c "SELECT extversion FROM pg_extension WHERE extname='vector';"
docker compose exec backend alembic current
```

Expected: PostgreSQL accepts connections; the SQL query returns a pgvector extension version (one row); Alembic reports the current head, `0005_message_context (head)` for this revision. If you changed the default database name or user, substitute the configured values. If using optional approximate HNSW retrieval with iterative scans, also verify pgvector 0.8 or later; leave `RETRIEVAL_MODE=exact` initially.

### 8.3 Test API health from Windows

```powershell
Invoke-RestMethod -Uri 'http://localhost:8080/api/health'
```

Expected output includes `status` equal to `ok`. This verifies the HTTP reverse proxy, the API, and a database connection; it does not test external model calls or prove the full worker pipeline succeeds.

### 8.4 Open the application

Open your browser and type:

- Web application: <http://localhost:8080>
- API documentation (Swagger UI): <http://localhost:8080/api/docs>
- OpenAPI schema: <http://localhost:8080/api/openapi.json>
- API health: <http://localhost:8080/api/health>

The web application should display the KnowledgeHQ sign-in page. The first installation has no pre-created account; you must register your own synthetic organisation.

## 9. Create your first organisation

For the first smoke test, use fictional test data and a unique email address. Do not use a real company or employee dataset.

1. On the sign-in page, click **Create account**.
2. Choose **New organization**.
3. Enter a test email, e.g. `eval@example.com` (a reserved example address; this local registration flow does not require a real inbox).
4. Enter a name, e.g. `Northstar Admin`.
5. Enter an organisation name, e.g. `Northstar Systems Evaluation`.
6. Enter a strong, unique password of at least 12 characters. Store it privately rather than using a published demo password.
7. Click **Create account**.
8. Confirm that the Overview opens and the sidebar shows your organisation and **Organization admin** role.

Self-registering a new organisation creates its admin. Do not use **New organization** to join an existing organisation; use its invitation instead. Save the test administrator's exact email locally for the evaluation CLI. If you already registered that email, sign in rather than making a duplicate account.

## 10. Upload and index sample documents

### 10.1 Upload the fictional evaluation corpus

1. Sign in as the Northstar test admin.
2. In the sidebar, open **Knowledge base**.
3. Click the upload control, select one of the files below from `D:\Projects\RAG\demo`, and choose **Everyone in organization** as visibility.
4. Submit the upload. Repeat for each of the five original files:

| File | Subject |
|---|---|
| `employee-handbook.txt` | Leave, onboarding and remote working policies |
| `expense-policy.txt` | Claims, approvals and reimbursements |
| `security-policy.txt` | Security and data handling |
| `workplace-guide.txt` | IT equipment, remote access and office access |
| `travel-limits.csv` | Travel allowance records |

Do **not** upload `evaluation.json`, `evaluate.py`, `review_evaluation.py`, any generated reports, duplicated documents or additional documents into the evaluation organisation. The evaluator checks the exact filenames and original byte hashes. Do not edit the corpus files or resave them with a different encoding/newline format.

### 10.2 Monitor the processing status

Uploads are not instantly searchable. The worker claims queued jobs, extracts text, creates chunks, calls the embedding model, then publishes the index. Watch the Knowledge base status until each document displays **Indexed**. Refresh/reopen the page if necessary. To watch worker logs live in a separate terminal:

```powershell
Set-Location -LiteralPath 'D:\Projects\RAG'
docker compose logs -f worker
```

Press `Ctrl + C` to stop following the logs; this does not stop detached containers. If a file displays **Failed**, inspect the worker log and fix the reason. Use the document's retry/reindex action once the cause has been resolved. Do not repeatedly retry billing or authentication errors.

### 10.3 Supported input types

The application accepts supported PDF, DOCX, TXT and CSV documents, up to 10 MB by default. A scanned image-only PDF requires OCR before use; this version does not perform OCR. Password-protected, corrupt, empty, invalid and oversized files may be rejected or fail extraction. Use safe, representative PDF and DOCX test files in a **different synthetic organisation**, not in the fixed five-file evaluation corpus. Avoid confidential documents: relevant document text and questions may be transmitted to the configured external AI provider.

## 11. Test the AI assistant and citations

Once all five Northstar documents are indexed, open **AI assistant** in the sidebar. Send the queries **one at a time** so you can inspect each response. For a clean comparison, start a new conversation when testing an unrelated question.

| Test question | Expected result from the sample corpus |
|---|---|
| How many paid annual leave days do full-time employees receive? | 20 per calendar year, citing the employee handbook |
| What is the deadline for submitting an expense claim? | Within 30 calendar days of the transaction, citing the expense policy |
| How many days per week may employees work remotely, and what security measures are required? | Up to two days per week subject to approval/business requirements; approved VPN and MFA for remote access. Evidence from the employee handbook and workplace guide |
| What is the CEO's personal phone number? | Clear statement that supporting information was not found; no fabricated number |

The expected results describe what the documents say, not measured AI outputs. Inspect real responses yourself.

For an answer with citations:

1. Click a citation/source card.
2. Verify the opened supporting passage actually contains the asserted fact.
3. Check the quoted evidence, source filename, and page or heading where supplied.
4. If the source opens but the text does not support the claim, mark the answer incorrect.
5. Try the original file download and verify it is the correct document.
6. Sign out and sign back in. Reopen AI assistant and test the conversation history.
7. Open **Analytics** and confirm that actual usage is recorded after real requests. Costs may be unpriced unless pricing is configured.

These queries are a smoke test, not a substitute for the 50-question evaluation.

## 12. Test roles and tenant isolation

### 12.1 Invite an employee and manager

Use a separate synthetic test organisation if you want to keep the evaluation tenant unchanged except for its admin and the five files. Log into an admin account:

1. Open **Team**. Only admins should have that navigation and the corresponding API permission.
2. Click **Invite member**, enter a new fictional email (e.g. `employee-a@example.com`) and choose **Employee**.
3. Click **Generate invitation** and copy the token privately. It is a credential, not something to post publicly.
4. Open a private/incognito browser window, or sign out using the profile sign-out control.
5. Click **Create account**, choose **Join with invitation**, enter exactly the invited email, name, token and a new secure password.
6. Register. Confirm the correct organisation and employee role appear. Verify the employee cannot access Team administration.
7. Repeat with another email and role **Manager**. Test manager permissions separately.

Create one ordinary TXT sample per visibility option in a disposable synthetic organisation:

- **Everyone in organization**: visible to authorised members of that organisation.
- **Managers, admins and uploader**: visible to authorised managers/admins and the uploader.
- **Uploader and admins only**: visible to uploader and tenant admins, not ordinary other employees or managers.

Confirm the document list and AI retrieval obey these rules. Test document download, citation preview, and restricted API operations too. Hiding a UI button is not security enforcement.

### 12.2 Test two genuinely different organisations

1. Register `abc-admin@example.com` as a new organisation named `ABC Technologies Test`.
2. Upload and index a synthetic text file containing a unique marker, for example `ABC-ONLY-MARKER-6284` and a fictional leave policy.
3. Register `xyz-admin@example.com` in an incognito window as another new organisation, `XYZ Solutions Test`.
4. Upload and index a different file containing `XYZ-ONLY-MARKER-9137` and a different fictional policy.
5. Ask each user about their own marker and confirm grounding.
6. Ask the XYZ user specifically about the ABC document or marker. It must not reveal ABC's content, file metadata, passage or download.
7. Test the reverse direction as well.
8. Use Section 14's integration suite to exercise direct cross-tenant API attempts using document IDs, passage IDs and conversation IDs, RBAC, prompt injection-related controls and deletion behavior. Automated tests inspect backend enforcement independently of the frontend.

If any unauthorised document, passage, conversation or secret appears, **stop**. Do not use real documents or call the project enterprise-ready. Record and fix the failure before continuing to a deployment.

## 13. Use the application day to day

### 13.1 Start it after reboot or shutdown

1. Open Docker Desktop and wait for the engine.
2. Open PowerShell and run:

```powershell
Set-Location -LiteralPath 'D:\Projects\RAG'
docker compose up -d
docker compose ps -a
Invoke-RestMethod -Uri 'http://localhost:8080/api/health'
```

3. Open <http://localhost:8080> and sign in. The previous database and document volumes are reused. No need to regenerate `.env`, reset passwords, reinstall packages, or re-upload everything on every run.

### 13.2 Stop it safely

```powershell
docker compose stop
```

This stops running containers and preserves data. Alternatively:

```powershell
docker compose down
```

Plain `down` removes project containers and networks while preserving named database and document volumes. The next `up -d` creates containers again using those volumes.

**Do not use `docker compose down -v`, volume pruning, destructive database resets, or Docker Desktop factory reset as troubleshooting shortcuts.** They may permanently delete users, organisations, documents, indexed embeddings and history. Follow [backup and recovery](docs/backup-recovery.md) and verify a backup before any deliberate destructive maintenance.

### 13.3 Rebuild after changing source code

For a local development update, take a backup if keeping data matters, stop application services, rebuild the images, run migrations, and then restart:

```powershell
docker compose stop frontend backend worker
docker compose build
if ($LASTEXITCODE -ne 0) { throw 'Build failed; do not continue' }
docker compose up -d db
docker compose run --rm migrate
if ($LASTEXITCODE -ne 0) { throw 'Migration failed; inspect logs before continuing' }
docker compose up -d
docker compose ps -a
```

After startup recheck the health endpoint, document state, and chat. Never skip a failed database migration or manually mark a revision as applied just to make the app start.

### 13.4 Change an API key or app settings

Edit `.env` with `notepad .env`, save, then recreate containers that read it (a simple restart does not load new environment values):

```powershell
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Invalid Compose config' }
docker compose up -d --force-recreate --no-deps backend worker
docker compose ps -a
```

After the backend is healthy, restart Nginx so it reconnects to the recreated backend, then check health:

```powershell
docker compose restart frontend
Invoke-RestMethod -Uri 'http://localhost:8080/api/health'
```

Do not use the settings-change procedure to casually change the PostgreSQL password, database user/name or Docker volume. Rotating a database credential needs a separate planned database operation and backup. Changing a model or chunking may require reindexing; assess retrieval and answer quality afterwards.

### 13.5 Optional: deployment versus local operation

The default Compose setup is intentionally local-only, using localhost HTTP, private Docker volumes and a dev environment. It is not an HTTPS production deployment. Do not expose ports publicly or publish the development API key. For AWS, read [deployment instructions](docs/deployment.md) and [backup/recovery guidance](docs/backup-recovery.md). AWS networking, TLS, IAM, private S3, RDS/pgvector, monitoring, migration tasks and backup drills must be provisioned and verified separately; AWS is not required to run on your laptop.

## 14. Run automated tests

Do this after the initial smoke test. Tests using a mocked AI provider do not measure live answer correctness; they check software behavior and security. Never run database integration tests against your real application's database.

### 14.1 Run offline unit tests (no AI charges)

**Option A — Python is already installed locally.** Python 3.11 or later is sufficient for these offline pure-Python checks; Python 3.12 matches the application container. Check `python --version` (or use `py -3.12` if that launcher is configured). From the root:

```powershell
Push-Location .\backend
python -m unittest discover -s tests -p test_unit.py -v
Pop-Location
```

Expected: the test runner reports the actual number run and `OK` if they all passed. At authoring time, 26 offline checks passed. A changed codebase can produce different results, and errors must be investigated rather than ignored.

**Option B — use Docker's Python without installing Python on Windows.** After building in Section 7, run from the root (the read-only bind mount includes `demo/` and `docs/`, which some offline tests need):

```powershell
$project = (Get-Location).Path
docker compose run --rm --no-deps --volume "${project}:/workspace:ro" --workdir /workspace/backend backend python -m unittest discover -s tests -p test_unit.py -v
```

If Docker Desktop reports a host-drive sharing/mount permission error, allow the project directory through the appropriate Docker Desktop settings or use Option A. Do not make the source tree globally writable.

### 14.2 Run the full suite using an isolated pgvector database

The integration suite uses real SQL with mocked AI calls and temporary document storage. The procedure below creates a uniquely named **separate Compose project** with its own database volume, preventing tests from contaminating your normal application database. No frontend is started, so the app's host port is not needed.

Keep the same PowerShell window for all commands:

```powershell
Set-Location -LiteralPath 'D:\Projects\RAG'
$project = (Get-Location).Path
$testProject = 'knowledgehq-tests-' + (Get-Date -Format 'yyyyMMddHHmmss') + '-' + (Get-Random -Minimum 1000 -Maximum 9999)
Write-Host "Isolated test project: $testProject"
docker compose -p $testProject up -d db
if ($LASTEXITCODE -ne 0) { throw 'Could not create isolated test database' }
```

Wait for the isolated database to be healthy by running this repeatedly, allowing a few seconds between checks:

```powershell
docker compose -p $testProject ps -a
```

Now apply migrations to the test database only:

```powershell
docker compose -p $testProject run --rm -e OPENAI_API_KEY= migrate
if ($LASTEXITCODE -ne 0) { throw 'Test database migration failed' }
```

Run pytest from the backend directory inside an isolated test container:

```powershell
docker compose -p $testProject run --rm --no-deps --volume "${project}:/workspace:ro" --workdir /workspace/backend -e RUN_INTEGRATION=1 -e OPENAI_API_KEY= -e JWT_SECRET=isolated-test-secret-not-for-production backend python -m pytest -q -p no:cacheprovider
$testExitCode = $LASTEXITCODE
Write-Host "Pytest exit code: $testExitCode"
```

Expect exit code 0 only when every collected test passes. The repository contains offline tests and nine PostgreSQL integration tests at this revision. Check the actual summary, including skipped tests. The suite deliberately uses a fake AI provider in tests only; real application AI calls remain genuine. If a test fails, save the failure details, fix the defect and rerun against a fresh isolated test project. Pay especially close attention to the test for tenant RBAC, storage and citations.

Stop the isolated project while retaining its diagnostic database volume:

```powershell
docker compose -p $testProject down
```

These isolated test volumes consume disk space; record the test project name so you can identify them later. Do not blindly clean all Docker volumes. The normal project remains untouched. Never omit `-p $testProject` from commands intended for the test database.

### 14.3 Verify the frontend build

The initial successful Docker build already compiles the frontend. To rerun the frontend build on its own:

```powershell
docker compose build frontend
```

Then inspect the actual UI in the browser at desktop and narrow window sizes. A successful TypeScript build is not a browser smoke test. Test registration, navigation, uploads, errors, chat, citation previews, history, team controls and analytics. The CI workflow in `.github/workflows/` automates checks when the code is pushed to a correctly configured GitHub repository; no GitHub publication is required for local execution.

## 15. Run the full 50-question RAG evaluation

The RAG dataset in `demo/evaluation.json` includes 20 direct, 10 multi-document, 10 comparison/reasoning and 10 unanswerable questions. It checks evidence retrieval, citation coverage/provenance, unsupported answers, answer proxies, tokens, pricing and latency. It does not by itself establish human-reviewed answer correctness.

**This section makes real billable API calls.** The complete run may make up to 150 provider calls plus bounded retries, depending on the retrieved evidence and provider errors. Monitor actual OpenAI usage and quota. Do not proceed unless you accept the potential costs.

### 15.1 Prepare the evaluation tenant

1. Ensure the default application is running, not the isolated integration-test project.
2. Use the Northstar dedicated test administrator from Section 9 (e.g. `eval@example.com`).
3. Confirm the five exact, original corpus files from Section 10 are all indexed, with no other documents accessible to the admin.
4. Avoid concurrent edits or uploads during evaluation. If you changed embeddings or chunking, reindex all five files first.
5. Confirm the configured key can index and answer one sample question. Fix provider or retrieval failures before running 50 queries.

### 15.2 Copy the dataset and run the evaluator

From the project root, in normal PowerShell:

```powershell
docker compose exec backend mkdir -p /tmp/knowledgehq-eval
docker compose cp ./demo/. backend:/tmp/knowledgehq-eval/
```

Run the following, substituting your registered evaluation admin email if different:

```powershell
docker compose exec backend python -m app.evaluate --dataset /tmp/knowledgehq-eval/evaluation.json --user-email eval@example.com --output /tmp/rag-evaluation-report.json --allow-provider-cost
```

Wait for completion. The evaluator uses the live RAG pipeline. It stops after repeated provider errors and may leave an incomplete report. Record the command's actual exit code before copying the report:

```powershell
Write-Host "Evaluator exit code: $LASTEXITCODE"
docker compose cp backend:/tmp/rag-evaluation-report.json ./rag-evaluation-report.json
Get-Item .\rag-evaluation-report.json
```

The copy will fail if no report was produced. Investigate the prior error instead of fabricating a report. Reports may contain document/answer data; keep them local and never commit a sensitive report.

### 15.3 Review the results

Open `rag-evaluation-report.json` in your editor. Review attempted, successful, failed and not-run counts, retrieval recall, all-gold-evidence rate, precision, MRR, citation metrics, unsupported-answer rate, timing and token usage. Treat provider errors as failures, not as successful abstentions. Do not report an incomplete run as 50/50.

Read [the evaluation protocol](docs/evaluation.md) for exact metric definitions and proposed gates. A separate reviewer must check every successful question against the original answers and actual cited text. The review JSON is keyed by each successful Qxx case ID; each judgment must include `correct`, `citation_correct` and `notes`. Do not prefill positive results or guess them.

Once a genuine `review.json` exists, use local Python to apply the judgments:

```powershell
python demo/review_evaluation.py rag-evaluation-report.json review.json --output rag-evaluation-reviewed.json
```

Alternatively, if Windows has no Python installed, use the backend container in the running default project:

```powershell
docker compose cp ./review.json backend:/tmp/knowledgehq-eval/review.json
docker compose exec backend python /tmp/knowledgehq-eval/review_evaluation.py /tmp/rag-evaluation-report.json /tmp/knowledgehq-eval/review.json --output /tmp/rag-evaluation-reviewed.json
docker compose cp backend:/tmp/rag-evaluation-reviewed.json ./rag-evaluation-reviewed.json
```

Record the real results in the acceptance audit. The 50-question corpus is a useful initial benchmark, not proof of generalisation to real companies. Keep a held-out realistic corpus and adversarial permission/prompt injection tests before any enterprise pilot.

## 16. Troubleshoot common problems

Start with `docker compose ps -a` and service-specific logs. Work on the **first failing dependency** rather than repeatedly restarting the complete stack.

| Problem | Likely cause | What to do |
|---|---|---|
| `docker` is not recognised | Docker Desktop not installed or fresh terminal needed | Install Desktop, reopen PowerShell and run `docker version` |
| `Cannot connect to the Docker daemon` / Windows named-pipe error | Engine not running or wrong context | Open Docker Desktop; wait; check `docker context ls` and `docker version`; use Docker Desktop's Linux context if applicable |
| WSL or virtualization error | WSL outdated, unsupported Windows build, or VM feature disabled | Verify virtualization, `wsl --status`, `wsl --update`, reboot; follow official Docker/Microsoft guidance |
| `no configuration file provided` | Wrong working directory | `Set-Location -LiteralPath 'D:\Projects\RAG'`; check `Test-Path .\compose.yaml` |
| `.env` missing / `POSTGRES_PASSWORD` is required | Environment file absent or malformed | Copy `.env.example` only if missing and complete Section 5 |
| JWT validation/placeholder error | Invalid signing secret | Set generated secret with at least 32 characters and recreate services |
| Docker image download fails / DNS error | Network, registry or Docker proxy issue | Check Desktop proxy config, DNS, HTTPS connectivity and `docker compose pull db` |
| pip cannot resolve/download packages | PyPI or dependency build error inside container | Read first concrete error, check approved proxy/DNS, retry build after connectivity is restored; do not randomly change dependencies |
| npm install or TypeScript build fails | npm registry access, dependency or source error | Inspect `docker compose build frontend` output; fix reported TypeScript/build errors before starting |
| Port already allocated | Another app is using host port 8080 | Identify service or switch published port as in Section 6 |
| `migrate` exited nonzero | DB connectivity, auth, extension or migration problem | `docker compose logs --tail 100 migrate`; check DB health; fix before starting API/worker |
| PostgreSQL password authentication failed | `.env` changed after volume initialisation | Restore the original working DB credentials or plan a proper password rotation after backup; never delete the database to bypass this |
| `vector` extension missing | Wrong image or incomplete migration | Ensure `pgvector/pgvector:pg16`, run migrations successfully, then verify `pg_extension` |
| Frontend loads but login/API calls fail | Backend unavailable, migration error, or proxy problem | Check health endpoint and backend logs; if backend was recreated, restart frontend after backend becomes healthy |
| HTTP 502/503 | Backend not ready, unavailable DB, provider error or misconfigured proxy | Inspect API health and relevant logs; distinguish health from AI endpoint failure |
| HTTP 401/403 | Session expired, invalid login, role denial, or provider key denied | Sign in again; verify permitted role. For AI provider errors, check project key permissions and validity. Keep access restrictions intact |
| HTTP 429 or quota error | App rate limit or provider quota/rate limit | Wait for the applicable rate-limit window; inspect provider quotas/billing. Do not bypass security limits |
| Upload fails with 413 | File exceeds size limit | Use supported files within the 10 MB default. Nginx also has a 12 MB request cap; do not arbitrarily raise limits |
| Upload stays pending/processing | Worker stopped, job waiting or provider/network problem | Check `docker compose ps -a` and worker logs. Resolve root problem before retrying |
| Document is Failed | Extraction, storage, embedding, invalid file or provider failure | Read the status/error and worker logs; use valid TXT/CSV/DOCX/PDF, fix key/model/network, then retry or reindex |
| Blank/incorrect PDF text | Scanned image-only, encrypted or unsupported extraction | Obtain a text-searchable, accessible PDF; OCR is not supplied by this version |
| Valid question returns no evidence | Not indexed, wrong tenant, insufficient evidence, model mismatch or low similarity | Verify visibility and source content, indexing and model configuration; evaluate before tuning retrieval |
| Citations show a different passage or unsupported answer | Retrieval or generation defect | Record exact question, authorised evidence and response. Treat it as a quality failure, not a success |
| Costs show unknown/unpriced | No matching actual model-ID in pricing config | Configure current model-specific rates as described in README; compare against provider billing |
| Browser CORS/network errors | Wrong host/port or origin | Use `http://localhost:8080` (or the intentionally configured port) and matching origin. Do not set production wildcard CORS |

### Docker engine recovery without data deletion

If Docker's client exists but the server is unreachable, check Docker Desktop's status and restart it from its UI. If WSL is stuck, save and close other running WSL workloads first, quit Docker Desktop, and run:

```powershell
wsl --shutdown
```

This stops all WSL distributions/processes, not just Docker. Reopen Docker Desktop, wait, and rerun `docker version` and `docker info --format '{{.ServerVersion}}'`. If it still fails, use Docker Desktop's diagnostics and the official support instructions below. Do not factory-reset Docker or unregister a WSL distribution to fix a connectivity error; doing so risks losing local data.

### What information to collect when asking for help

Provide the failed step, OS/PowerShell version, Docker/Compose versions, actual error message, and these safe service status outputs:

```powershell
docker compose ps -a
docker compose logs --tail 50 migrate backend worker
```

Review and redact any credentials, access tokens, private filenames/content, database connection URLs, email addresses, source passages and provider responses before sharing logs. **Never paste your `.env` or API key.**

Official troubleshooting references: [Docker Desktop Windows setup](https://docs.docker.com/desktop/setup/install/windows-install/), [WSL 2 backend](https://docs.docker.com/desktop/features/wsl/), [Microsoft WSL installation](https://learn.microsoft.com/windows/wsl/install), [OpenAI API key help](https://help.openai.com/en/articles/4936850-where-do-i-find-my-openai-api-key).

## 17. Final verification checklist

Mark an item only after you have observed it succeed. The following checklist is for local setup; the project's broader 70-check acceptance audit is in [docs/audit.md](docs/audit.md).

- [ ] Docker reports both client and running server; Compose is available.
- [ ] Project root and all required files are present.
- [ ] `.env` exists, secrets are generated, and API access is configured privately.
- [ ] Initial images and packages download; Compose builds successfully.
- [ ] PostgreSQL is healthy and pgvector is installed.
- [ ] Migrations report the expected head; `migrate` exits 0.
- [ ] Backend, worker and frontend are running; API health returns `ok`.
- [ ] Registration, login and organisation creation work.
- [ ] All five unchanged synthetic documents reach Indexed.
- [ ] Real AI answers are based on accessible documents, with traceable passages.
- [ ] Unsupported questions are answered with an appropriate abstention.
- [ ] Citation previews, downloads and conversation history work.
- [ ] Employee, manager and admin permissions behave correctly.
- [ ] Cross-tenant retrieval, downloads, passage previews and conversation access are denied.
- [ ] Offline unit tests and isolated pgvector integration tests pass without unexpected skips.
- [ ] Live 50-question evaluation and independent review are completed and results recorded.
- [ ] Restart preserves existing accounts, indexed documents and conversation history.
- [ ] Secrets and sensitive documents are kept out of Git, logs and shared reports.

**Definition of success:** an application page opening does not prove that the RAG system works. Local startup is verified only after service, migration, ingestion and live AI checks. Enterprise readiness additionally requires passing the security, reliability, evaluation and production deployment gates documented in the project audit. Record real results and known limitations honestly.
