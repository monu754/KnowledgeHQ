# Historical snapshot - 26 December 2026

> This pre-release review predates the build and migration fixes. Its findings and counts describe the original review only. See [current verification](verification.md) for repeatable checks.

## Engineering acceptance audit

**13/70 complete (18.6%)** · 14 partially verified · 43 blocked/unverified.

This replaces the reset checklist using evidence from the current Windows workspace only. PASS means the entire check is supported by an executed offline test or, for document-only requirements, reviewed documentation and a static content test. PARTIAL means some smaller assertion passed, but the full requirement has not. BLOCKED means required runtime, remote infrastructure or browser verification has not executed. A written test is not a passed test. No production or live RAG metrics have been invented.

## Core functionality (0/11)

| ID | Acceptance check | Status | Evidence or remaining gate |
|---|---|---|---|
| 1.1 | User registration and login work | BLOCKED | Real Postgres API test: test_upload_validation_duplicate_and_login. |
| 1.2 | Users can create or join an organisation | BLOCKED | Invitation/create-tenant integration tests authored; database required. |
| 1.3 | Roles and permissions work correctly | BLOCKED | ABC/XYZ admin-manager-employee ACL matrix in test_tenant_rbac_storage_and_citations. |
| 1.4 | PDF, DOCX, TXT and CSV uploads work | PARTIAL | TXT/CSV extraction verified offline; full upload/worker/PDF/DOCX test awaits runtime. |
| 1.5 | Invalid and oversized files are rejected | PARTIAL | Malformed-file tests passed; multipart size limit integration test not run. |
| 1.6 | Document processing status updates correctly | BLOCKED | Full worker status and retry test authored. |
| 1.7 | Document deletion removes associated content and embeddings | BLOCKED | Physical object, vector cascade, status 202 and durable retry tests authored. |
| 1.8 | Users can ask questions about uploaded documents | BLOCKED | Mock-provider real SQL integration and live evaluation pending. |
| 1.9 | Conversation history persists after logout and login | BLOCKED | Re-login persistence assertions authored. |
| 1.10 | Citations open the correct source document | BLOCKED | Passage preview/download API tests and browser click-through required. |
| 1.11 | The assistant handles questions with no supporting evidence | PARTIAL | Fail-closed unit tests pass; real vector/LLM unknown cases unexecuted. |

## RAG and AI quality (2/12)

| ID | Acceptance check | Status | Evidence or remaining gate |
|---|---|---|---|
| 2.1 | Text extraction is accurate on representative documents | PARTIAL | TXT/CSV gold anchors tested; genuine PDF/DOCX fixtures pending dependencies. |
| 2.2 | Chunking preserves relevant context | PASS | test_chunk_bounds_and_overlap, test_meaningful_sentence_boundary, test_policy_sections_and_exact_locators and all corpus anchors pass. |
| 2.3 | Embeddings are stored correctly | BLOCKED | Actual returned model and vector dimension persistence test authored; provider and DB required. |
| 2.4 | pgvector similarity search returns relevant chunks | BLOCKED | Exact/HNSW ordering and actual query plan test authored. |
| 2.5 | Retrieval respects organisation and document permissions | BLOCKED | Vector/hybrid candidate inspection under ABC/XYZ and employee ACLs authored. |
| 2.6 | Reranking improves retrieval where implemented | PARTIAL | Controlled relevance fixture improves rank; actual 50-case baseline comparison required. |
| 2.7 | Answers are grounded in retrieved context | PARTIAL | Per-claim quote/ref validation and verifier verdict tests pass; live entailment unmeasured. |
| 2.8 | Citations point to the actual supporting passages | PARTIAL | Verbatim quote validation passed; runtime passage endpoint and human citation review pending. |
| 2.9 | Multi-document questions work | BLOCKED | 10 labelled questions and multi-citation integration test; real models untested. |
| 2.10 | Unanswerable questions do not produce fabricated answers | PARTIAL | Unit abstention/invalid-citation tests passed; 10 live negative cases unexecuted. |
| 2.11 | A repeatable evaluation dataset exists | PASS | test_fifty_gold_labels_match_documents verifies 50 unique questions in 20/10/10/10 categories and every label against extracted sample corpus. |
| 2.12 | Retrieval and answer-quality metrics are recorded | PARTIAL | Scoring and failure denominator tests pass; no live run/report or reviewer grades yet. |

## Security (0/12)

| ID | Acceptance check | Status | Evidence or remaining gate |
|---|---|---|---|
| 3.1 | Passwords are securely hashed | BLOCKED | Argon2id hash and password verification assertion authored; dependency missing. |
| 3.2 | JWT validation is enforced on protected endpoints | BLOCKED | Invalid signed-token and active user checks authored. |
| 3.3 | Backend enforces RBAC | BLOCKED | Administration and visibility assertions require real API/database. |
| 3.4 | Cross-tenant retrieval is blocked | BLOCKED | Bidirectional vector and lexical candidate assertions; must pass before release. |
| 3.5 | Cross-tenant document downloads are blocked | BLOCKED | ABC/XYZ download and passage ID manipulation assertions authored. |
| 3.6 | Cross-tenant conversation access is blocked | BLOCKED | Read, ask and feedback cross-tenant assertions authored. |
| 3.7 | Prompt injection in uploaded documents is tested | PARTIAL | Known-marker/hidden-character filter and per-claim validation unit tests pass; hostile upload + verifier and live attack tests still pending. |
| 3.8 | File upload validation is enforced | PARTIAL | File parser tests pass; endpoint checks for invalid/oversized payloads pending. |
| 3.9 | Secrets are not committed to GitHub | BLOCKED | Workspace has no Git repository; ignore rules present, actual tracked history/remote scan not possible. |
| 3.10 | Rate limiting is enabled | BLOCKED | Real database atomic concurrency and 429 assertions authored, not run. |
| 3.11 | Sensitive content is excluded from unnecessary logs | PARTIAL | Allowlisted formatter test passes; inspect actual API, worker, proxy and provider logs. |
| 3.12 | Audit logs record important administrative actions | BLOCKED | Audit rows created by code and delete audit assertion authored; DB/administrative scenario required. |

## Performance and reliability (1/11)

| ID | Acceptance check | Status | Evidence or remaining gate |
|---|---|---|---|
| 4.1 | Average latency is measured | BLOCKED | Seeded real SQL average and end-to-end instrumentation test authored. |
| 4.2 | P50, P95 and P99 latency are calculated when enough data exists | BLOCKED | 100 known samples and expected percentile assertions authored. |
| 4.3 | Retrieval and generation latency are separated | BLOCKED | Separate clocks and SQL checks authored; runtime unverified. |
| 4.4 | LLM token usage is recorded | BLOCKED | Provider mock usage and correlation assertions authored. |
| 4.5 | Estimated LLM costs are calculated correctly | PASS | test_exact_model and test_invalid verify per-million-token arithmetic, exact model lookup and invalid/unpriced rates. Database persistence still awaits integration. |
| 4.6 | Failed LLM calls are handled | BLOCKED | Mock upstream failure and 429/503 handling integration tests authored. |
| 4.7 | Document processing failures can be retried | BLOCKED | Failure/re-index/worker lifecycle integration test authored. |
| 4.8 | Concurrent requests are tested | BLOCKED | Threaded real rate-limit and tenant read tests authored; no load test executed. |
| 4.9 | Database indexes are checked | BLOCKED | Index migration, pg_indexes and HNSW EXPLAIN assertions authored. |
| 4.10 | Large document uploads are tested | BLOCKED | Oversized and representative near-limit upload/indexing fixtures authored; execution pending. |
| 4.11 | API errors do not expose internal stack traces | PARTIAL | Safe formatter tests pass; API sanitized failure assertions and runtime logs pending. |

## Deployment and DevOps (2/12)

| ID | Acceptance check | Status | Evidence or remaining gate |
|---|---|---|---|
| 5.1 | Dockerfiles build successfully | BLOCKED | Docker client installed, engine unavailable. |
| 5.2 | Docker Compose starts the full local application | BLOCKED | Compose syntax/expanded configuration validated; daemon unavailable. |
| 5.3 | Database migrations run successfully | BLOCKED | Five sequential migrations, actual Alembic upgrade on isolated pgvector needed. |
| 5.4 | Environment variables are documented | PASS | test_environment_and_backup_documentation checks all .env.example keys appear in README; configuration reviewed. |
| 5.5 | Frontend and backend communicate correctly | BLOCKED | TypeScript build and browser/API smoke test pending npm dependencies and Docker. |
| 5.6 | Automated tests run in CI | BLOCKED | CI workflow defined; no Git repository/remote run. |
| 5.7 | AWS infrastructure is configured | BLOCKED | Starter templates reviewed as source, no AWS deployment or CloudFormation validation. |
| 5.8 | S3 document access is secure | BLOCKED | Private bucket, encryption and IAM template; real permission tests pending. |
| 5.9 | Production database connectivity is verified | BLOCKED | No production database deployed. |
| 5.10 | CloudWatch logs and monitoring work | BLOCKED | CloudWatch configuration and logging events authored; no runtime AWS verification. |
| 5.11 | HTTPS and production CORS are configured | BLOCKED | Production instructions and explicit origin configuration, no deployed HTTPS/CORS smoke test. |
| 5.12 | A backup and recovery strategy is documented | PASS | docs/backup-recovery.md reviewed and test_environment_and_backup_documentation verifies key recovery steps; actual restore drill not performed. |

## Portfolio and demonstration (8/12)

| ID | Acceptance check | Status | Evidence or remaining gate |
|---|---|---|---|
| 6.1 | README explains the business problem | PASS | test_required_diagrams_and_business_description and manual README content review. |
| 6.2 | Architecture diagram is included | PASS | Mermaid flowchart reviewed and static documentation test passes. |
| 6.3 | Database ER diagram is included | PASS | Mermaid ER entities reviewed and static documentation test passes. |
| 6.4 | Ingestion sequence diagram is included | PASS | Reviewed ingestion sequence in docs/architecture.md; documentation test passes. |
| 6.5 | Question-answering sequence diagram is included | PASS | Reviewed question-answering sequence, claim verifier and authorization recheck; documentation test passes. |
| 6.6 | Screenshots show the actual working application | BLOCKED | Application has not run; no screenshot substituted. |
| 6.7 | Sample company documents are included | PASS | Five synthetic fixtures read and every expected gold anchor tested. |
| 6.8 | Five-minute demo has been rehearsed | BLOCKED | Script prepared, live rehearsal pending. |
| 6.9 | Demo citations are verified | PARTIAL | Gold evidence anchors verified statically; actual generated citations and click-through not verified. |
| 6.10 | Business value assumptions are documented | PASS | Hypothetical 200 staff-hours/month example reviewed; test_hypothetical_value_and_honest_limitations passes. |
| 6.11 | Known limitations are disclosed | PASS | README limitations and verification blockers reviewed; documentation test passes. |
| 6.12 | No secrets or private documents are present in the repository | BLOCKED | Synthetic fixtures and source only selected for archive, but no Git repository or history to certify. Re-run mandatory secret scan before publishing. |

## Conditions for changing status

Run tests on migrated PostgreSQL with `RUN_INTEGRATION=1`, verify the web build and browser smoke test, run the 50-question live evaluation plus human review, rehearse the demo, and independently verify deployment/backup/security in staging. Cross-tenant access must never pass. Record the command, environment, timestamp and actual result for each upgraded check. Review [evaluation protocol](evaluation.md) and [verification report](verification.md). Revert a check to PARTIAL/BLOCKED if a later regression invalidates its evidence.
