# KnowledgeHQ

[![Build and test](https://github.com/monu754/KnowledgeHQ/actions/workflows/ci.yml/badge.svg)](https://github.com/monu754/KnowledgeHQ/actions/workflows/ci.yml)

KnowledgeHQ helps teams search internal knowledge in plain English. Upload a policy, ask a question, then open the cited passage to check the answer against the original document.

> **How soon must I submit an expense claim?**
>
> Within 30 calendar days. Include the receipt and a justification.
>
> Source &middot; [Fictional expense policy](demo/expense-policy.txt)

[Setup guide](SETUP_AND_RUN.md) &middot; [Sample questions](docs/demo.md) &middot; [Architecture](docs/architecture.md) &middot; [API](docs/api.md)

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

## How it works

- **Ingestion** &middot; A background worker extracts text from PDF, DOCX, TXT and CSV files, splits it into passages and stores embeddings in PostgreSQL with pgvector.
- **Access** &middot; FastAPI scopes searches and downloads to the user's organization and document permissions. Admins invite members as employees, managers or admins.
- **Answers** &middot; The API combines vector and keyword search, reranks passages and checks supporting quotes. The React interface lets readers inspect citations and leave feedback.
- **Usage** &middot; Analytics track model and token usage. Cost estimates depend on configured prices. The [evaluation guide](docs/evaluation.md) explains how to score 50 labelled questions.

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
