# KnowledgeHQ

[![Build and test](https://github.com/monu754/KnowledgeHQ/actions/workflows/ci.yml/badge.svg)](https://github.com/monu754/KnowledgeHQ/actions/workflows/ci.yml)

**KnowledgeHQ is a document search and Q&A workspace for teams.** Employees can search internal knowledge in plain English, check the passage behind an answer and download the original file.

[Screenshots](#product-tour) &middot; [Tech stack](#tech-stack) &middot; [Try it locally](#run-locally) &middot; [Project flow](#project-flow) &middot; [Engineering challenges](#engineering-challenges) &middot; [API](docs/api.md)

## The problem

An employee has a travel receipt and two questions. Is there still time to claim the expense? What proof does Finance need? Searching for "expenses" may find the handbook, a travel spreadsheet and a reimbursement policy. The employee still has to find the right paragraph and check which rules apply.

## What we built

In **Knowledge base**, a team member uploads the reimbursement policy and chooses who can read it. Once it is indexed, an employee opens **AI assistant** and asks a question.

> **How soon must I submit an expense claim, and what do I need to include?**
>
> Submit it within **30 calendar days of the transaction**. Include the receipt and a business justification.
>
> Example based on [Expense Reimbursement, Submission](demo/expense-policy.txt).

The employee can open the cited passage, compare the wording and flag an unhelpful answer. If the documents do not cover a question, the assistant should say so. Try both cases with the [fictional policies](docs/demo.md).

## Product tour

These screenshots show the local app running with the [fictional Northstar Systems documents](demo/).

### Dashboard

The overview shows how many documents are ready to search, recent uploads and shortcuts for common tasks.

![Dashboard with five indexed files and quick actions](docs/screenshots/dashboard.png)

### Knowledge base

Check who can read each file and whether indexing has finished. The actions on each row let you download, reindex or remove a document.

![Knowledge base showing four text policies and one CSV file, all indexed](docs/screenshots/knowledge-base.png)

### AI assistant with citations

Open a citation to compare the answer with the original passage. Here, line 4 of the expense policy confirms both the 30-day deadline and the required documentation.

![Expense claim answer with the supporting quote and original passage expanded](docs/screenshots/assistant.png)

### Analytics

Review latency, failures and token usage by model. This demo recorded two questions, one temporary provider failure and one successful answer. Costs appear as **Unpriced** because the demo has no configured rates.

![Analytics dashboard showing request outcomes, latency, token consumption and model usage](docs/screenshots/analytics.png)

## Tech stack

| Layer | Technologies | Role |
| --- | --- | --- |
| Web interface | React 19, TypeScript, Vite, Tailwind CSS, Lucide React | Workspace, chat, source previews and analytics |
| API | Python, FastAPI, Uvicorn, Pydantic | Request handling and validation |
| Data | PostgreSQL 16, pgvector, SQLAlchemy, Psycopg, Alembic | Full-text and vector search, persistent jobs and schema migrations |
| Document processing | Python worker, pypdf, python-docx, CSV and text parsers | Extraction, chunking and indexing |
| AI | OpenAI Python SDK with configurable models and provider endpoint | Embeddings, answer generation and claim verification |
| Authentication | PyJWT, Argon2 | Signed access tokens and password hashing |
| Local runtime | Docker Compose, Nginx, Docker volumes | Service startup, reverse proxy and persistent storage |
| Testing and CI | pytest, HTTPX, GitHub Actions | API tests, migration checks and image builds |
| Optional AWS infrastructure | ECS, ECR, S3, RDS, CloudWatch | [Deployment plan](docs/deployment.md) for hosting, storage and monitoring |

## Project flow

```mermaid
flowchart TD
    A[Upload a document in React] --> B[FastAPI stores the file and queues a job]
    B --> C[Worker extracts text and splits it into passages]
    C --> D[(PostgreSQL and pgvector)]
    E[Ask a question] --> F[Search only documents the reader can access]
    D --> F
    F --> G[Rank matching passages]
    G --> H{Enough evidence?}
    H -->|No| I[Explain that the sources are insufficient]
    H -->|Yes| J[Generate an answer and check its claims]
    J -->|Supported| K[Show the answer with citations]
    J -->|Unsupported| I
    K --> L[Open the source passage]
```

**Indexing** runs in a separate worker so an upload can return before processing finishes. The worker keeps source locations alongside the text and embeddings. That is how a citation can take a reader back to the right page or section.

**Answering** combines keyword matches with semantic similarity. The API reranks the results, limits the text sent to the model and checks quoted evidence. Opening a source triggers a fresh permission check. The [architecture guide](docs/architecture.md) shows the database relationships and request sequences.

## Engineering challenges

| What went wrong or could go wrong | How we handled it |
| --- | --- |
| The TypeScript build failed on the negative feedback button. | We changed the Lucide import and component from `ThumbDown` to `ThumbsDown`. CI runs the production build on every push. |
| PostgreSQL rejected the rate-limit table because `window` is a reserved word. | We quoted the original column and added a [reversible migration](backend/alembic/versions/0006_rate_limit_window_start.py) to rename it to `window_start` while preserving counters. CI now upgrades, rolls back and upgrades a fresh database. |
| A rate limit could keep blocking users after the minute changed. | An [integration test](backend/tests/test_integration.py) advances a simulated clock and checks rejection, recovery in the next minute and cleanup of stale counters. |
| A relevant passage can still miss a condition such as a deadline. | The assistant checks claims against source quotes and can decline to answer. The [50-question evaluation](docs/evaluation.md) includes questions with no answer in the corpus. |
| Two organizations can have similar policies with different rules. | The API filters by organization and visibility during retrieval and checks access again on passage and file requests. |

See the [build and migration fixes](https://github.com/monu754/KnowledgeHQ/commit/d170b6a) and [verification guide](docs/verification.md).

## Run locally

Install Git and Docker with Compose v2. Start Docker, then run these commands in a terminal.

```sh
git clone https://github.com/monu754/KnowledgeHQ.git
cd KnowledgeHQ
```

Copy [`.env.example`](.env.example) to `.env`. Set a random `JWT_SECRET` of at least 32 characters and a separate URL-safe `POSTGRES_PASSWORD`. The [PowerShell instructions](SETUP_AND_RUN.md#2-create-your-local-environment-file) generate both.

You can explore the site without an API key. For indexing and answers, set `OPENAI_API_KEY` before starting. The provider processes document text and questions, and usage may incur charges. Start with the fictional samples.

```sh
docker compose config --quiet
docker compose up --build -d
docker compose ps -a
```

The migration container should exit with code 0. Once [health](http://localhost:8080/api/health) returns `{"status":"ok"}`, open [KnowledgeHQ](http://localhost:8080) and select **Create account** then **New organization**.

## Check your first answer

1. Upload [expense-policy.txt](demo/expense-policy.txt) from the cloned repository. Wait for **Indexed**.
2. Ask the expense question above. Open the citation and compare the deadline and required evidence with the source.
3. Ask for the CEO's personal phone number. With only this file indexed, the assistant should say it lacks evidence.

If indexing stalls, run `docker compose logs --tail 100 worker`. Use `docker compose stop` to pause the stack and `docker compose up -d` to resume with your data intact.

## Configuration

Compose supplies the database URL and local storage path. Keep the remaining defaults for a first run.

| Settings | Purpose |
| --- | --- |
| `JWT_SECRET`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL` | Authentication and database connection |
| `OPENAI_API_KEY`, `CHAT_MODEL`, `EMBEDDING_MODEL`, `VERIFIER_MODEL`, `OPENAI_BASE_URL` | Model provider, embedding and generation configuration |
| `STORAGE_BACKEND`, `STORAGE_DIRECTORY`, `S3_BUCKET`, `AWS_REGION` | Document storage |
| `MAX_UPLOAD_MB`, `MAX_DOCUMENT_CHARS`, `CHUNK_SIZE`, `CHUNK_OVERLAP` | Document extraction and chunking |
| `TOP_K`, `RETRIEVAL_THRESHOLD`, `RETRIEVAL_CANDIDATES`, `RETRIEVAL_MODE`, `RERANK_ENABLED`, `MAX_CONTEXT_CHARS` | Retrieval and context selection |
| `VERIFY_CLAIMS`, `PROVIDER_TIMEOUT_SECONDS`, `PROVIDER_MAX_RETRIES` | Claim verification and provider reliability |
| `ORGANIZATION_CHAT_LIMIT`, `ORGANIZATION_UPLOAD_LIMIT`, `CORS_ORIGINS` | Rate limits and permitted origins |
| `MODEL_PRICING_JSON` | Configured model prices for estimated AI usage costs |

Use [`.env.example`](.env.example) as a template and keep the actual environment file private. Reindex documents after changing chunking settings or embedding models.

## Development and operations

| Task | Guide |
| --- | --- |
| Run tests or diagnose startup | [Local commands](SETUP_AND_RUN.md#run-tests) and [verification](docs/verification.md) |
| Trace an upload or chat request | [System diagrams](docs/architecture.md) and [interactive API](http://localhost:8080/api/docs) |
| Protect and restore data | [Backup and recovery](docs/backup-recovery.md) |
| Plan an AWS deployment | [ECS provisioning checklist](docs/deployment.md) |

## License

Created by **Manotosh Mandal**. Released under the [MIT License](LICENSE). See the [dependency inventory](docs/dependency-licenses.md) for third-party licenses.
