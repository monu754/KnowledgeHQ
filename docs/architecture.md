# Architecture and implementation plan

## Phase 1: architecture

```mermaid
flowchart LR
  B[React dashboard] -->|HTTPS JSON| A[FastAPI]
  A --> Auth[JWT and tenant policy]
  Auth --> D[(PostgreSQL + pgvector)]
  A --> S[Private object storage]
  W[Ingestion worker] -->|Claim queued document| D
  W --> S
  W --> P[Parser and chunker]
  P --> E[Embedding provider]
  E --> D
  A --> R[RAG orchestrator]
  R -->|Authorised cosine search| D
  R --> L[LLM provider]
  R -->|Usage and citations| D
  A --> M[Metrics and audit records]
```

Local Docker uses a shared private mounted storage directory, with S3 selected by configuration in AWS. The worker claims durable database jobs independently of HTTP requests. Synchronous chat calls are bounded by provider timeouts. Recall-first exact cosine search with SQL filters is the default; an optional HNSW index using bounded iterative scans is available for larger corpora. A GIN full-text index adds lexical candidates. A dependency-free reranker combines cosine similarity, term overlap, source diversity and near-duplicate suppression, then bounds context size. Known injection markers are excluded from context. A generation step produces individual claims with verbatim source quotes, and an independent verification step checks support and completeness by default. The provider boundary supports replacement of embeddings and generation without coupling retrieval to an API vendor.

## Phase 2: schema and tenant policies

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ USERS : contains
  ORGANIZATIONS ||--o{ INVITATIONS : invites
  ORGANIZATIONS ||--o{ DOCUMENTS : owns
  USERS ||--o{ DOCUMENTS : uploads
  DOCUMENTS ||--o{ CHUNKS : contains
  USERS ||--o{ CONVERSATIONS : owns
  CONVERSATIONS ||--o{ MESSAGES : contains
  USERS ||--o{ USAGE_EVENTS : generates
  ORGANIZATIONS ||--o{ USAGE_EVENTS : meters
  ORGANIZATIONS ||--o{ AUDIT_EVENTS : records
```

* Tenant identity comes from the active user loaded using a signed short-lived JWT, never from a request-supplied organisation ID. Emails are globally unique. A self-registering user creates a new tenant as admin; employees/managers join only with a one-time invitation for their email. An admin cannot deactivate or demote themselves.
* Document visibility: `organization` = all tenant employees; `management` = uploader, manager or admin; `private` = uploader or admin. Changes/deletion/reindex require uploader or admin. Admin is intentionally privileged within their tenant. All file reads, listings, retrieval and citation checks use the same policy.
* Conversation history belongs to a single active tenant user. Stored answers with inaccessible or deleted sources are withheld. Retrieval joins the document table and filters before ranking; chunks also carry the organisation via a composite foreign key.
* Rate limits use durable PostgreSQL counters shared across replicas, with per-user and per-organization AI quotas. Structured operational logs allowlist route templates, status, duration and request IDs; no raw prompt, document body or secret is logged intentionally. Operational audit events contain actor/action/opaque IDs only. Usage events correlate provider requests by request ID. Production database IAM, least-privilege grants, TLS and backups are deployment responsibilities.
* Logical document deletion and durable object-cleanup jobs commit atomically with vector cascade deletion. Derived assistant messages and copied excerpts dependent on any supplied context are scrubbed before chunk deletion/re-indexing. Failed physical removal returns 202 and retries with backoff. A cited passage is reauthorized against current indexed document and chunk state before preview.

## Sequences

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant S as Storage
  participant D as PostgreSQL
  participant W as Worker
  participant E as Embeddings
  U->>A: Upload document
  A->>A: Authorize and validate
  A->>S: Store bytes using random key
  A->>D: Persist Uploaded status and checksum
  A-->>U: 202 accepted
  W->>D: Claim job with SKIP LOCKED
  W->>S: Read object
  W->>W: Parse and chunk by page/section
  W->>E: Embed chunks
  W->>D: Atomically replace chunks and mark Indexed
  U->>A: Poll document status
```

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant E as Embeddings
  participant D as PostgreSQL
  participant L as LLM
  U->>A: Question and conversation ID
  A->>A: Validate user, ownership and limits
  A->>E: Embed question
  A->>D: Filter by tenant and ACL; vector + lexical candidates
  A->>A: Rerank and cap context; reject known injection markers
  alt Insufficient matches
    A-->>U: No supported answer
  else Relevant context
    A->>L: System policy + untrusted excerpts and source IDs
    L-->>A: Claims and verbatim supporting quotes
    A->>A: Verify quote provenance against retrieved passages
    A->>L: Independent claim entailment and completeness check
    L-->>A: Per-claim verification verdict
    A->>A: Recheck access to entire supplied context
    A->>D: Store answer, references, metrics
    A-->>U: Answer and citations
  end
```

## Implementation plan

1. Architecture and threat boundaries (this document).
2. SQLAlchemy schema and reproducible Alembic migration.
3. FastAPI authentication, invitations, membership and access policies.
4. Private storage, upload validation, durable ingestion and document lifecycle.
5. OpenAI integration, exact vector retrieval, structured citations and abstention.
6. React dashboard, document/library management, chat and user management.
7. Latency/usage/pricing metrics and analytics filters.
8. Unit and PostgreSQL-backed integration tests, including isolation attacks.
9. Docker Compose reproducible local environment.
10. AWS configuration, deployment guide and CI.
11. Build, test and smoke verification; report blocked verification honestly.
12. Demo knowledge base, script, README and limitations.
