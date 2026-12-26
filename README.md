# KnowledgeHQ

**Enterprise AI Knowledge Assistant | Retrieval-Augmented Generation (RAG) | Multi-Tenant SaaS**

KnowledgeHQ is a full-stack AI knowledge platform designed to help organizations search internal knowledge, employee policies, operational guides and business documents through natural-language conversations.

Instead of generating a generic response, KnowledgeHQ retrieves relevant passages from the user's authorized knowledge base and uses them to generate an answer with traceable source citations. The system combines AI engineering, backend development, vector databases, enterprise access control and cloud deployment architecture into one cohesive application.

## Why KnowledgeHQ?

Organizations accumulate valuable information across PDFs, reports, policies and spreadsheets. Employees need a reliable way to find the right information without manually searching every document.

KnowledgeHQ is designed to address this through:

- **Intelligent knowledge discovery:** ask questions using natural language and retrieve relevant information across documents.
- **Evidence-backed answers:** inspect supporting passages and access the original source directly from a response.
- **Private organizational workspaces:** manage knowledge, users and conversations within an organization.
- **Operational visibility:** monitor document processing, AI usage, token consumption and estimated model costs.

## Engineering highlights

| Capability | Engineering approach |
| --- | --- |
| **Hybrid RAG retrieval** | PostgreSQL and pgvector semantic similarity search, lexical candidate retrieval, relevance reranking and configurable context selection |
| **Grounded AI responses** | Structured generation, per-claim evidence references, exact quote checks and a dedicated verification step |
| **Multi-tenant architecture** | Organization-scoped SQL queries, role-based document visibility and authenticated passage/download access |
| **Asynchronous ingestion** | Durable database-backed processing jobs, section-aware chunking, batch embeddings, retry and reindex workflows |
| **Configurable AI integration** | Separate embedding, generation and verification models behind a provider interface; bounded timeouts and retries |
| **AI observability** | Request, input/output token, model, timing and estimated cost tracking |
| **Evaluation framework** | 50 labelled RAG evaluation questions with gold evidence, retrieval metrics and independent answer-review support |
| **Deployment architecture** | Containerized services, Alembic migrations, automated CI workflows and AWS infrastructure templates |

## Product experience

### Knowledge management

- Upload and organize PDF, DOCX, TXT and CSV files.
- Track document ingestion and indexing status.
- Manage visibility for the organization, management team or document owner.
- Reindex and remove documents through dedicated lifecycle operations.

### AI assistant

- Ask natural-language questions across authorized documents.
- Retrieve and prioritize relevant evidence from the organization's knowledge base.
- View answers alongside linked source passages and original document downloads.
- Continue existing conversations and provide answer feedback.

### Administration and analytics

- Create an organization and invite team members into its workspace.
- Manage administrator, manager and employee roles.
- Review document activity, model usage, token consumption and request latency.
- Track estimated model expenditure using configurable pricing.

## System architecture

```mermaid
flowchart LR
    U[User] --> F[React + Nginx]
    F --> A[FastAPI]
    A --> DB[(PostgreSQL + pgvector)]
    A --> S[Private document storage]
    DB --> W[Ingestion worker]
    W --> S
    W --> E[Embedding model]
    W --> DB
    A --> E
    A --> L[Generation model]
    A --> V[Verification model]
```

The application separates the user interface, API, ingestion worker, database and AI provider. This separation allows individual components to be developed, tested and operated independently.

See the [architecture documentation](docs/architecture.md) for the system diagram, database ER diagram, ingestion sequence and question-answering sequence.

### Document ingestion pipeline

```mermaid
flowchart LR
    A[Upload] --> B[Validate and store]
    B --> C[Queue ingestion job]
    C --> D[Extract text]
    D --> E[Chunk with overlap]
    E --> F[Generate embeddings]
    F --> G[Store vectors and source references]
    G --> H[Indexed knowledge]
```

A background worker extracts document content, retains page and section context, generates embeddings in batches and publishes indexed chunks with their source references. PostgreSQL preserves job status and supports retry and reindex operations.

### Question-answering pipeline

```mermaid
flowchart LR
    Q[Question] --> A[Authenticate and determine access]
    A --> E[Generate query embedding]
    E --> R[Hybrid retrieval]
    R --> S[Rerank and select context]
    S --> G[Generate cited answer]
    G --> V[Validate evidence and verify claims]
    V --> O[Answer with source references]
```

The RAG retrieval service applies organization and document visibility constraints before selecting evidence. The generation pipeline uses a bounded context budget, validates supporting quotes and includes an explicit abstention path for questions without sufficient evidence.

## Enterprise security architecture

| Control | Implementation |
| --- | --- |
| Authentication | JWT-based sessions and Argon2 password hashing |
| Authorization | Administrator, manager and employee access roles |
| Tenant isolation | Organization-scoped document, retrieval and conversation queries |
| Document permissions | Organization-wide, management and private visibility levels |
| Citation access | Authenticated passage previews and authorized original downloads |
| Credential handling | Environment-based configuration and managed secret integration |
| Availability controls | Database-backed rate limiting, input validation and bounded provider retries |
| Auditability | Administrative audit records and structured application logging |

Security is part of the retrieval and API design, rather than being limited to visibility controls in the frontend.

## AI evaluation and engineering quality

KnowledgeHQ includes a reproducible **50-question evaluation dataset** built from five original fictional company documents.

| Question category | Questions | Purpose |
| --- | ---: | --- |
| Direct questions | 20 | Evaluate single-document evidence retrieval |
| Multi-document questions | 10 | Evaluate retrieval across independent sources |
| Comparison and reasoning | 10 | Evaluate evidence combination and structured reasoning |
| Unanswerable questions | 10 | Evaluate evidence-aware abstention |
| **Total** | **50** | **Repeatable RAG evaluation** |

The evaluation runner uses the shared application RAG pipeline and reports evidence recall@k, precision@k, mean reciprocal rank, citation coverage, quote provenance, answer-correctness proxies, unsupported-answer rate, latency and token usage. An independent review workflow supports factual and citation correctness judgments.

**Engineering verification highlights:**

- 26 offline unit tests passed, covering extraction, chunking, retrieval policy, evidence validation, pricing, logging and dataset consistency.
- All 50 gold evidence labels are included in repeatable extraction/chunking checks.
- Five Alembic migration revisions define the evolving PostgreSQL schema.
- Integration test scenarios cover SQL retrieval, access control, document lifecycle, provider failure handling and isolation.
- GitHub Actions workflows define backend tests, frontend builds and container image builds.

Explore the [evaluation protocol](docs/evaluation.md), [engineering acceptance checklist](docs/audit.md) and [verification report](docs/verification.md) for test methodology and evidence.

### Example knowledge questions

The bundled Northstar Systems demo corpus illustrates how the assistant can use organization policy documents for questions such as:

| Example question | Expected evidence from the synthetic corpus |
| --- | --- |
| What is the annual leave entitlement? | Employee handbook and leave policy |
| How soon must an employee submit an expense claim? | Finance reimbursement policy |
| What remote working limit and security controls apply? | Employee handbook and workplace guide |
| What is the CEO's personal phone number? | Evidence-aware abstention |

These examples describe the intended demonstration using the supplied synthetic documents. Follow the [demo walkthrough](docs/demo.md) to reproduce the product experience.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Lucide |
| API | FastAPI, Python 3.12, Pydantic, SQLAlchemy |
| Database | PostgreSQL 16, pgvector, Alembic |
| AI | OpenAI API, text-embedding-3-small, gpt-4o-mini, configurable model provider |
| Authentication | JWT, Argon2 |
| Storage | Private local storage, optional Amazon S3 |
| Infrastructure | Docker, Docker Compose, Nginx |
| Cloud architecture | AWS ECS/Fargate, RDS, S3, IAM, ECR, CloudWatch templates |
| Testing and CI | unittest, pytest, GitHub Actions |

## Getting started

### Prerequisites

- [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) or Docker Engine with Docker Compose.
- OpenAI API credentials and model access for indexing and chat.
- A modern web browser.

### Local installation

From the root of the cloned project, open PowerShell:

```powershell
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item .env.example .env
}
notepad .env
```

Configure your signing secret, unique database password and API key. The [complete setup guide](SETUP_AND_RUN.md) includes secure credential generation, Docker/WSL configuration and detailed startup steps.

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
```

| Service | URL |
| --- | --- |
| KnowledgeHQ web application | [http://localhost:8080](http://localhost:8080) |
| FastAPI Swagger documentation | [http://localhost:8080/api/docs](http://localhost:8080/api/docs) |
| API health | [http://localhost:8080/api/health](http://localhost:8080/api/health) |

Create your organization, upload the five synthetic documents in `demo/`, wait for indexing and begin a conversation.

### Configuration

The application uses environment variables to separate configuration from source code.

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

## Project structure

```text
KnowledgeHQ/
|-- backend/
|   |-- app/                 API, RAG services, authentication and ingestion
|   |-- alembic/             Database migrations
|   |-- tests/               Unit and integration tests
|   |-- requirements.txt
|   |-- Dockerfile
|-- frontend/
|   |-- src/                 React and TypeScript application
|   |-- package.json
|   |-- Dockerfile
|-- demo/                    Synthetic policies and evaluation corpus
|-- docs/                    Architecture and engineering documentation
|-- infra/                   AWS infrastructure templates
|-- .github/workflows/        CI and deployment workflows
|-- .env.example             Environment variable template
|-- .gitignore
|-- compose.yaml
|-- SETUP_AND_RUN.md
|-- LICENSE
```

## Run the tests

```powershell
Push-Location backend
python -m unittest discover -s tests -p test_unit.py -v
Pop-Location
```

The [setup guide](SETUP_AND_RUN.md) also provides isolated PostgreSQL integration testing, frontend build commands and live RAG evaluation instructions.

## Cloud deployment design

KnowledgeHQ includes AWS infrastructure templates and a manual deployment workflow for separate web and worker services on ECS/Fargate, managed PostgreSQL with RDS, private document storage with S3, identity and access management through IAM, image storage through ECR and application monitoring through CloudWatch.

The [deployment guide](docs/deployment.md) explains the deployment architecture, provisioning sequence and environment configuration. The [backup and recovery plan](docs/backup-recovery.md) describes database and storage protection.

## Documentation

| Resource | Description |
| --- | --- |
| [Setup and run](SETUP_AND_RUN.md) | Complete local installation and operational runbook |
| [Architecture](docs/architecture.md) | System, database and sequence diagrams |
| [API reference](docs/api.md) | REST endpoints, authentication and schemas |
| [RAG evaluation](docs/evaluation.md) | Dataset, retrieval metrics and answer review |
| [Demo walkthrough](docs/demo.md) | Synthetic company demonstration and business-value model |
| [Engineering audit](docs/audit.md) | 70-point acceptance checklist |
| [Verification report](docs/verification.md) | Engineering test evidence, implementation scope and release considerations |
| [Repository audit](docs/repository-audit.md) | Repository security, structure and dependency review |
| [Cloud deployment](docs/deployment.md) | AWS architecture and provisioning |
| [Backup and recovery](docs/backup-recovery.md) | Data protection and operational recovery |

## Author

**Manotosh Mandal**

KnowledgeHQ brings together applied AI, retrieval systems, secure API design, multi-tenant data architecture, full-stack software engineering and cloud-oriented system design as a single end-to-end engineering project.

## License

This project is licensed under the [MIT License](LICENSE). See the [third-party dependency license inventory](docs/dependency-licenses.md) for dependency information.
