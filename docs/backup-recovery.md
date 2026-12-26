# Backup, recovery, and verification strategy

## Local development

The PostgreSQL and private object Docker volumes both contain state. For a consistent backup, stop the web and worker services before snapshotting; database and object backup timestamps must match. With Docker running, create a PostgreSQL custom-format dump using `pg_dump -Fc` from an authorized database session and save the private document volume separately using a trusted backup tool. Protect dumps, documents, and credentials with restricted directory permissions and encryption. Never place them in Git or the synthetic demo corpus.

Restore to a **new isolated environment**, not the live database. Restore the PostgreSQL dump to an empty target database with compatible pgvector installed, restore objects under their original opaque keys, run `alembic upgrade head`, reindex if model/chunking configuration changed, and smoke-test login, tenant isolation, downloads, citations and processing. Confirm no pending object deletion job points to an unexpectedly restored object. Only switch traffic after both backups are consistent and the restore has been verified.

## AWS production plan

Enable encrypted RDS automated backups, point-in-time recovery and protected snapshot retention. The supplied RDS starter uses 7-day backup retention and deletion protection. Select retention, RPO and RTO based on business requirements (initial discussion targets: RPO <= 24 hours, RTO <= 4 hours; **not achieved or verified**). Protect S3 objects with a separate restricted backup/replication plan, and decide whether object versioning is appropriate for retention policies. Versioning changes permanent deletion semantics; removing a current version alone is not erasure of older versions. Configure lifecycle expiry, protected backup retention and verified deletion procedures in accordance with the organization's requirements. Use least-privilege backup/restore roles, encryption, MFA/approval for destructive operations, and alert on failed backups.

Run a quarterly restore drill in a temporary private VPC/database and isolated S3 bucket, restore both to a compatible time, then verify representative document checksums, chunk and document counts, tenant-specific search, role access, and provider/worker functionality. Measure actual recovery time and data loss; update RTO/RPO. Rotate/separately restore secrets using Secrets Manager rather than backing up plaintext `.env`. Record drill results, owners and follow-up actions. No production backups or restore drill have been executed in the authoring environment.
