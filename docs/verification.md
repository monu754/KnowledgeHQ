# Verifying KnowledgeHQ

The maintainer confirmed that the local application works after the frontend build, migration and rate-limit fixes. For a specific revision, check its [GitHub Actions run](https://github.com/monu754/KnowledgeHQ/actions/workflows/ci.yml) and record the commit alongside any manual results.

## Repeatable checks

| Check | What to verify |
| --- | --- |
| [Start the stack](../SETUP_AND_RUN.md) | Migrations exit successfully, Alembic reaches head and the health endpoint returns `ok`. |
| [Run the tests](../SETUP_AND_RUN.md#run-tests) | Use a disposable database for integration tests. The mocked provider keeps those tests independent of live model access. |
| [Try the demo](demo.md) | Index the policies, compare a citation with its source and check an unsupported question. |
| Check access | Sign in under another organization and confirm the original document and passage are inaccessible. |
| [Measure answer quality](evaluation.md) | Record model settings, failures, abstentions and reviewed answers for the full corpus. |

The [CI workflow](../.github/workflows/ci.yml) exercises migration upgrades and rollback on a fresh PostgreSQL service, runs pytest, builds the frontend and builds both images. The [AWS workflow](../.github/workflows/deploy.yml) requires a separate manual dispatch.

## Known limitations

Live model accuracy, production capacity and recovery times are not verified by a local smoke test. Scanned PDFs require external OCR. No AWS resources were deployed as part of this documentation update.

The [acceptance checklist](audit.md), [original counts](audit.json) and [repository review](repository-audit.md) preserve the December 2026 baseline.
