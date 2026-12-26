# Engineering verification report — 26 December 2026

This report records the earlier engineering verification run. For the later pre-publication scan, hardened ignore rules, and removal of the example database password, see [repository-audit.md](repository-audit.md). The current `.env.example` intentionally has a blank `POSTGRES_PASSWORD`; a real local `.env` or a temporary non-secret password value for configuration-only validation is required before running the Compose config check below.

The authoritative 70-item checklist is [audit.md](audit.md) and machine-readable `audit.json`. **13/70 checks (18.6%) complete**, 14 partially verified, 43 blocked/unverified. No gate has been marked green merely for having implementation code. Document-only checks were reviewed and content-tested; runtime checks require the corresponding actual environment.

## Executed evidence

| Command | Result |
|---|---|
| `cd backend; python -m unittest discover -s tests -p test_unit.py -v` | 26 tests passed; includes extraction, chunking, retrieval policy, quote validation, verifier schema, model pricing, safe logging, all 50 gold labels, metrics math, and documentation checks. |
| `python -m compileall -q backend demo` | Passed (syntax only). |
| `docker compose --env-file .env.example config --no-env-resolution --quiet` | Passed (configuration only, not startup). |
| Audit JSON parse and reconciliation | 70 unique requirement rows; count matches status distribution. |
| `docker info --format '{{.ServerVersion}}'` | Failed: Docker Desktop Linux engine named pipe unavailable. |
| `python -m pip index versions sqlalchemy --retries 0 --timeout 5` | Failed: no package distribution accessible in environment. |
| `npm view react@19.1.0 version --fetch-retries=0 --fetch-timeout=5000` | Failed: registry DNS ENOTFOUND. |
| `git status --short` | No Git repository initialized in this workspace; no remote CI or history audit. |

The tests run offline on Windows Python 3.14; deployment uses Python 3.12. Test fixture extraction of actual PDF/DOCX files, SQL indexes, migrations, S3, auth/RBAC, actual vector search and tenant boundaries, concurrent API requests, latency percentiles, provider requests, live 50-question evaluation, React build, browser tests and AWS services have **not** executed. The older 12-test verification is superseded. The 26 passing tests are not 26 completed acceptance requirements.

## New implementation and test coverage

* Shared RAG orchestration (`app/rag_service.py`), semantic/lexical candidate pool, constrained reranker, optional HNSW search and GIN index migration. Controlled offline reranking fixture passed; actual improvement vs vector-only retrieval unmeasured.
* Per-claim quote provenance, fail-closed generation, verifier and bounded context. Known injection marker screening tested offline, but full adversarial live-model test and penetration test remain open.
* Five synthetic documents and 50 cases, evaluator with category metrics, actual model usage, synthetic corpus hash preflight, explicit cost opt-in and separate human review. All expected anchors passed extraction/chunking checks. **0/50 live queries executed**, no measured recall/answer/citation or hallucination scores yet.
* Five migration revisions, deletion outbox retries, context-source revocation and derived assistant message scrubbing. Test fixtures cover physical cleanup, cross-tenant and role-based ACLs in both vector and lexical paths, secure passage access, deletion and reindex, model failure/429, PDF/DOCX/TXT/CSV and near-limit/oversized uploads, DB concurrency, and usage/latency. Integration suite is authored, not passed.
* Frontend citation expansion fetches the current source passage through the authenticated API and shows the exact supporting quotes. Browser behavior and frontend build are unverified.

## Mandatory next gates

1. Repair/start Docker for Linux containers, restore dependency registry access, supply a valid API key and strong development signing secret. Rebuild local stack. Reindex previously uploaded docs after chunking/model changes.
2. Start an **isolated** PostgreSQL+pgvector database, migrate from scratch and from the initial revision, verify all test assertions with `RUN_INTEGRATION=1 python -m pytest -q`. Zero cross-tenant leaks; investigate every failure. Execute the frontend build and a real browser smoke test (capture screenshots only after working).
3. Upload synthetic fixtures and execute all 50 evaluation cases as documented in `evaluation.md`; independently review correctness and citation entailment. Do not infer scores from unit tests. Only upgrade acceptance items when their full evidence exists.
4. Push to an authorized Git repository after scanning secrets/history; inspect actual CI results. Provision staging deliberately with approved AWS access and potential costs, then verify S3/IAM, RDS connectivity, CloudWatch, HTTPS/CORS and restore strategy.

This remains an unverified engineering reference, not an enterprise-ready release.

## Known limitations

No AWS resources were deployed. The application behavior described in the README reflects implemented source; the runtime checks below are not verified until their respective tests execute.

- Docker/pgvector integration, TypeScript build, browser smoke tests and live provider calls remain unverified in the current environment. The frontend lockfile and complete transitive dependency inventory remain outstanding.
- No OCR for scanned PDFs, comprehensive malware scanning, SSO, MFA, password recovery, email verification, or full production identity management.
- Chat is non-streaming. Conversation history persists, but question retrieval is independent rather than conversational rewriting.
- One organization per account and invitation tokens are manually shared; JWTs use session storage. Tenant enforcement is application/SQL based rather than PostgreSQL RLS.
- Deletion revokes access and queues physical cleanup. Pending cleanup, existing downloads, object versions, backups, or orphaned objects require appropriate operational handling.
- Heuristic reranking, prompt-injection defenses and AI verification need live adversarial and held-out evaluation. Model verification cannot guarantee factual accuracy.
- No production latency, business-value, security certification or RAG-quality claim is implied. See the complete [acceptance audit](docs/audit.md).
