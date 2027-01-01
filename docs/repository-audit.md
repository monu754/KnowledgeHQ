# Historical snapshot - 26 December 2026

> This pre-release review predates the build and migration fixes. Its findings and counts describe the original review only. See [current verification](verification.md) for repeatable checks.

## Repository readiness audit

**Date:** 26 December 2026. **Scope:** current KnowledgeHQ source tree, both older local ZIP archives (read-only), README, configuration, tests, migration files, synthetic corpus, and dependency declarations. This is not a penetration test or a successful deployment.

**Disposition:** suitable for a clearly labelled portfolio source release once the authorized remote/commit is verified. It is not enterprise-ready. A missing frontend lockfile, unverified runtime, unreviewed historical Git commits (no repository in this workspace at audit time), and incomplete dependency licensing inventory are outstanding.

## A. Security and sensitive information

| Check | Result | Evidence / action |
| --- | --- | --- |
| .env excluded from Git | Pass (ignore rules) | Root rules exclude .env and .env.* except .env.example. A temporary Git repository was used to test actual ignore behavior; .env and nested .env.local were ignored. No .env existed in the inspected workspace. |
| No real OpenAI API keys | Pass (static scan) | No OpenAI-format secret candidates in 222 text files/archive entries scanned before remediation; provider loads server-side configuration. |
| No JWT signing or database credentials committed | Partial | No real credential identified. Removed fixed development DB password from .env.example and required an explicit DATABASE_URL in application settings. CI intentionally uses visibly test-only credentials for its isolated database. The old ignored ZIPs retain their old nonproduction defaults. No Git commits existed locally to inspect. |
| No AWS credentials or account-specific secrets | Pass (static scan) | No AWS access key IDs, secret assignments, private keys or account-specific ARNs detected; deployment uses GitHub secrets/variables and IAM roles. |
| No real company documents or personal information | Pass (application/demo scope) | Northstar fixture documents are explicitly fictional. Browser email placeholders and example.com test addresses are illustrative. Generated .github/modernize/.runtime tooling includes a local path; excluded from publication. |
| Demo documents synthetic only | Pass | Reviewed five fictional policy files, travel-limits CSV, and 50-case dataset. |
| .env.example contains only placeholders | Pass after fix | Blank database password and API key; JWT placeholder rejected by app validation. Compose requires a nonempty password. |
| Dumps/uploads excluded | Pass after fix | Added ignore patterns for upload, data, backup and dump directories, database files, SQL dumps, local AWS credentials, common key formats and runtime tooling. Expanded Docker build-context ignores. No dumps/uploads present. Explicitly intended fixture files remain allowed. |
| Git history checked | Blocked | git rev-parse and git status reported no Git repository. There is no local history to scan or prove clean; inspect destination history before publishing to an existing repository. Do not infer that ignore rules remove tracked files. |

The scanner searched recognized OpenAI, AWS, GitHub, JWT and private-key patterns, candidate credential assignments, database URLs, actual-looking Windows paths and emails. It included readable members of both local old archives, but is not a complete secret detector; arbitrary secrets or encoded binary content can evade patterns. Use a dedicated secret scanner (e.g. Gitleaks or equivalent) against staged files and complete history before public release. Do not publish the ignored archives, modernize runtime files, logs, backups, or real credentials.

After remediation, a second real `git check-ignore --no-index` test in an isolated temporary repository classified **82 intended publication files** and 43 ignored files (including caches, tooling and historical archives). All required existing release files were allowed; no disallowed category slipped through the filter, and a second recognizable-secret-pattern scan of the intended file set found zero candidates. This is a simulated publishable-file check, not actual staging in the user's project repository.

## B. Repository structure

| Required artifact | Result |
| --- | --- |
| README.md, SETUP_AND_RUN.md, .gitignore, .env.example, compose.yaml | Present |
| Backend source and requirements.txt | Present |
| Frontend source and package.json | Present |
| Frontend package-lock.json | **Missing** — npm install --package-lock-only failed ENOTFOUND registry.npmjs.org. No fabricated lockfile. |
| Alembic migrations | Present, five linked revisions (0001–0005) |
| Backend tests | Present, 26 offline tests and nine integration tests authored |
| .github/workflows/ | Present, CI and manual AWS deployment workflows |
| docs/architecture.md, docs/api.md, docs/deployment.md, docs/backup-recovery.md | Present |
| docs/evaluation.md, docs/audit.md, docs/demo.md | Present |
| infra/ templates | Present, storage and database CloudFormation plus ECS task definitions |
| demo/ corpus and dataset | Present, five source files and 50-case dataset |
| LICENSE | Present, MIT selected by the owner |

All local Markdown link destinations were checked. Two historical ZIP bundles are local, excluded from Git, and not canonical source releases; they predate the current setup guide and newer changes. The current source tree is authoritative. Regenerate archives only when a verified release is ready.

## C. Code quality

| Check | Result | Evidence / caveat |
| --- | --- | --- |
| Hardcoded secrets | Pass (static review after remediation) | No real key; explicit database URL required. Isolated CI test credentials are visibly non-production. |
| Debugging statements | Pass (static review) | No production print/debugger calls or console.log found; CLI evaluator/reviewer output is intentional. |
| Placeholder endpoints | Pass (source review) | Auth, documents, conversations, analytics and health handlers contain business logic; deployment templates are identified as templates. Runtime is not yet verified. |
| Fake analytics | Pass (source review) | Dashboard/analytics aggregate database UsageEvent and Document records. Empty/unpriced data is distinguished. |
| Hardcoded AI answers | Pass (source review) | Production orchestration calls configurable provider and validates evidence. Fixtures mock AI only in integration tests; fixed abstention text is intentional. |
| Unused dependencies | Partial | Direct Python dependencies have application, database driver, server, email validation, multipart, storage, AI or test roles; frontend deps support bundles, typings, build, icons and CSS. pytest/httpx are retained for tests (httpx is also needed by the API client stack). No resolved environment available for automated unused-dependency analysis. |
| Duplicate/obsolete implementation files | Pass (active sources) | Exact-file hash comparison showed no duplicate active nonempty files. Old ZIPs remain ignored; local .github/modernize/.runtime is excluded. |
| Environment variable consistency | Pass (static review) | .env.example, Compose, settings, docs, provisioned secret variable references and CI align; optional native DATABASE_URL now mandatory. |
| Unhandled critical exceptions | Partial | Global safe error response, provider exception handling, background-worker recovery and document lifecycle error paths exist. Silent provider-close failures and potential upload cleanup/orphans are noted limitations. No live failure-path integration or concurrency test execution. |
| Accidental local machine paths | Pass (application source) | No host absolute Windows path in app source. SETUP_AND_RUN.md deliberately uses a Windows example project path with substitution instructions. Generated local tooling path ignored; none is needed for runtime. |

The 26 offline tests reran successfully following the changes. Compose configuration syntax passed using an ephemeral placeholder password injected only into the validation command (because the checked-in template is intentionally empty). Docker daemon remains unavailable; this does not prove image builds or migrations. npm DNS failure prevents valid lockfile generation; do not replace npm install with npm ci before the real lockfile exists.

## D. Licensing

MIT source license added following the owner's explicit permission. The [dependency license inventory](dependency-licenses.md) records version-specific backend package metadata and preliminary frontend upstream sources. Frontend exact-version package metadata, all transitive licenses and container/base image contents require an installed/resolved dependency inventory. Psycopg and psycopg-binary 3.2.9 are LGPLv3; review their redistribution obligations before distributing built images. Do not imply that the source project MIT license changes third-party licenses. Demo content is original synthetic policy text, not a copied corporate document.

## Remaining publication and readiness gates

1. Obtain a real npm lockfile on a network-enabled machine; verify npm ci and the frontend build, and update CI and the Dockerfile to use npm ci.
2. Resolve Python and npm transitive dependencies; generate a license/SBOM and vulnerability report, preserve required notices, and review redistribution obligations.
3. Verify publication to the owner-authorized repository, actual staged file set, complete reachable Git history (if existing), remote commit and CI result.
4. Perform the complete Docker startup, isolated PostgreSQL integration test, live 50-question evaluation, two-tenant checks, and real browser smoke test described in [SETUP_AND_RUN.md](../SETUP_AND_RUN.md). Record actual results.
5. Complete production security, deployment and operational gates in the [70-item engineering audit](audit.md).
