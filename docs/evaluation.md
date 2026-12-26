# RAG evaluation protocol and release gate

The corpus is fictional Northstar Systems knowledge, not customer data. `demo/evaluation.json` contains 50 uniquely identified, manually labelled questions: 20 direct, 10 multiple-document, 10 comparison/reasoning and 10 intentionally unsupported. It includes a reference answer, required fact regex alternatives, and gold evidence anchors from five source files (`employee-handbook.txt`, `expense-policy.txt`, `security-policy.txt`, `workplace-guide.txt`, `travel-limits.csv`). The offline test verifies every anchor survives the actual TXT/CSV extraction and chunking pipeline. It does **not** prove the LLM can answer the questions.

## Reproducible live evaluation

1. Start the stack with a valid LLM key. Register a **dedicated, otherwise empty** synthetic evaluation organization with an administrator. Upload exactly the five corpus files listed above, using their original filenames and bytes; wait until all five are `indexed`. Do not import `evaluation.json` or prompts into the organization's knowledge base. Reindex existing documents after changing chunking or embeddings.
2. Copy only the synthetic demo directory into the running backend container and run the evaluator from the repository root:

```powershell
docker compose exec backend mkdir -p /tmp/knowledgehq-eval
docker compose cp ./demo/. backend:/tmp/knowledgehq-eval/
docker compose exec backend python -m app.evaluate --dataset /tmp/knowledgehq-eval/evaluation.json --user-email eval@example.com --output /tmp/rag-evaluation-report.json --allow-provider-cost
docker compose cp backend:/tmp/rag-evaluation-report.json ./rag-evaluation-report.json
```

Replace the email with the registered synthetic admin email. This is an operator CLI with database access, not a public endpoint. The evaluator refuses any authorized corpus whose filenames, byte hashes, or indexed status differ from the fixture. It uses the **same** shared RAG orchestration as live chat; it may make up to 150 provider calls (embedding, generation, verification), plus bounded SDK retry attempts. Charges are possible, so it requires `--allow-provider-cost`. The script records all attempted cases, failures, model IDs, token usage, timing, and pricing estimates; it stops after three consecutive errors and treats unrun cases as incomplete. No API keys are written to the report. Run in an isolated tenant with no concurrent uploads or edits.

For native development run `python demo/evaluate.py --user-email eval@example.com --output rag-evaluation-report.json --allow-provider-cost` with the backend dependencies and database/config environment available. The report is ignored by Git because real test outputs can include sensitive data.

## Metrics and denominators

| Metric | Definition |
|---|---|
| Evidence recall@k | Fraction of labelled gold passage anchors found among selected chunks. Vector-only baseline and reranked results use equal context budgets and `top_k`. |
| Precision@k | Fraction of retrieved chunks matching at least one gold anchor, among the chunks actually retrieved. |
| MRR | Reciprocal rank of the first matching chunk, or zero when absent. |
| All-gold-evidence rate | Fraction of answerable cases where every required gold anchor is retrieved; especially important for multi-document and reasoning questions. |
| Gold citation precision / recall | Precision of cited chunks containing labelled evidence and fraction of gold anchors covered. This measures passage relevance, not entailment. |
| Quote provenance | Every returned quote is present verbatim (whitespace-normalized) in its cited passage. |
| Answer correctness proxy | All required fact regex groups matched, or exact abstention for unanswerable cases. This can be fooled by negation, arithmetic wording or extra false statements. |
| Unsupported-answer rate | Non-abstentions divided by successfully executed intentionally unanswerable questions. Provider failures are **not** abstentions. |
| False-abstention rate | Abstentions divided by successfully executed answerable questions. |
| Human correctness and citation correctness | Human-reviewed binary correctness and actual evidence entailment. No value is reported until independently reviewed. |

Always publish attempted/successful/failed/not-run counts alongside metrics; do not cherry-pick successful questions. Report categories separately. Use a reviewer to examine each answer, all citations and qualifiers against the gold reference; mark correct only if no unsupported or incorrect claim is present. For unknown questions, correct means a clear abstention with no fabricated answer. Mark citation correctness only when all claims are supported by the cited text (an appropriate abstention has no citations). Review JSON maps each successful Qxx ID to `{"correct":true,"citation_correct":true,"notes":"Explain the judgment"}`; this is a **format example, not a pre-filled review**. Apply judgments with:

```powershell
python demo/review_evaluation.py rag-evaluation-report.json review.json --output rag-evaluation-reviewed.json
```

## Proposed initial gates (not measured results)

* All 50 cases successfully executed and reviewed; zero unresolved critical test failures.
* Zero unauthorized retrievals, citation previews, downloads or conversation access across tenants; no exceptions.
* Gold recall@k at least 90%; all-evidence rate at least 80% for multi-document and reasoning cases; reranking should not reduce baseline recall and should improve MRR or precision on the evaluation set. If it worsens quality, tune on a separate development set, then rerun on a held-out corpus or disable the reranker.
* Human-reviewed answer correctness at least 90%, citation correctness at least 95%, 100% quote provenance for returned citations, and zero fabricated answers on the ten intentionally unsupported cases.

These are suggested engineering release criteria, not guarantees or achieved scores. Fifty synthetic cases are a useful smoke/evaluation suite but cannot establish generalization; reserve a held-out, realistic corpus and adversarial tests before deploying sensitive data. The independent verifier may share a provider/model with the generator and can make correlated errors; exact quote verification is not semantic proof.
