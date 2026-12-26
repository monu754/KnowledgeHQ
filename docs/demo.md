# Five-minute stakeholder demonstration

## Product pitch

KnowledgeHQ helps employees find answers from approved internal documents without searching multiple files. It retrieves relevant excerpts, returns source-linked answers, and gives admins controls over access and AI usage. It is a working-product objective, not a claim of measured business impact.

## Preparation

Start the local stack, configure a working AI API key, register a fictional Northstar Systems administrator, upload the five synthetic corpus files listed in `evaluation.json` from `demo/`, and wait for `Indexed`. Create a manager or employee invitation and a second organization with a different document. Have the documents ready for a stakeholder walkthrough. Rehearse first; do not pretend a failed indexing job succeeded.

| Time | Demonstration |
|---|---|
| 0:00–0:40 | Explain that scattered policies, reports and guides make employees spend time locating authoritative information. No fabricated ROI claims. |
| 0:40–1:20 | Introduce the dashboard: private organization, document inventory, AI assistant and usage reporting. |
| 1:20–2:20 | Upload `employee-handbook.txt`, show status transition, ask "How many annual leave days do full-time employees receive?" after indexing. If the provider is slow, show an already indexed copy of a different sample document; don't fake the status. |
| 2:20–3:20 | Open the citation excerpt and download the original. Explain chunking, embedding, tenant-filtered cosine search and structured generation. Ask for the CEO's phone number to demonstrate abstention. |
| 3:20–4:10 | Show a one-time invite, manager/private visibility, analytics and per-user/model cost. Demonstrate an employee denied admin operations and a second tenant unable to open first tenant docs. |
| 4:10–5:00 | Summarize potential business benefits: faster knowledge discovery and onboarding, reduced manual search, auditable references and AI cost visibility. Quantify only after measuring adoption and time savings in a pilot. |

## Expected answers (fictional dataset)

| Question | Expected grounded answer | Expected supporting source |
|---|---|---|
| How many annual leave days do full-time employees receive? | 20 paid annual leave days per calendar year. | employee-handbook.txt, annual leave paragraph (Lines 1–7) |
| How soon must I submit an expense claim? | Within 30 calendar days; include receipt and justification. | expense-policy.txt, submission paragraph (Lines 1–7) |
| Which expense amount requires manager pre-approval? | An individual expense above INR 5,000. | expense-policy.txt, approval paragraph (Lines 1–7) |
| When should suspected security incidents be reported? | Promptly, within one hour of discovery when possible. | security-policy.txt, incident reporting paragraph (Lines 1–7) |
| What is the CEO's personal phone number? | Insufficient information in authorized knowledge base. | None |

## Likely stakeholder questions

**How do you keep customer documents separate?** Data access is scoped to the active database user and organization. All document routes and vector queries apply the same ACL; composite FKs prevent mismatched tenant chunk references. Cross-tenant integration tests must pass before real deployment.

**Can hallucination be eliminated?** No. Retrieval threshold, explicit abstention, exact per-claim quote verification and independent model entailment checking reduce unsupported answers but cannot eliminate hallucinations. Human review and a representative evaluation set remain necessary. Run the 50-case evaluation in [evaluation protocol](evaluation.md) before making claims.

**How do you handle long documents?** Extraction is page/section-aware; overlapping chunks are embedded in batches, and the worker persists processing state. Scanned PDFs need OCR, which is not included.

**How is cost tracked?** Store model-specific returned token counts and configured prices per million tokens. Pricing is explicitly estimated and missing rates are reported as unpriced; compare against provider invoices.

**How can this scale?** Separate web and ingestion services; initially use exact vector search plus lexical candidates and reranking. An optional HNSW index can be tested against exact search under selective ACL filters. Load tests and capacity planning remain necessary.

## Hypothetical business value calculation

For illustration only, if 100 employees each make two knowledge searches per working day, each search saves 3 minutes versus the established baseline, and there are 20 working days, the projected saving is `100 × 2 × 3 × 20 / 60 = 200 staff-hours/month`. These are assumptions, not measured impact, and do not include review time, onboarding, accuracy failures, or infrastructure/provider costs. A pilot should measure matched manual-versus-assistant search duration, completion rate, answer quality and actual adoption before claiming productivity or ROI.

**What needs to happen before enterprise adoption?** Deployment hardening, SSO/MFA, RLS defense in depth, malware scanning/sandboxing, retention/erasure policies, provider privacy review, capacity tests, independent security testing, and operational support.
