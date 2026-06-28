# NFR Requirements — log-analytics-pipeline

## Availability & Resiliency (RES-01)

| Attribute | Value | Rationale |
|-----------|-------|-----------|
| Availability Target | 99.5% | Batch pipeline — not real-time critical |
| RTO | 4 hours | Acceptable delay for log processing |
| RPO | 24 hours | Daily batch — data re-processable from raw zone |
| Max Acceptable Downtime | ~3.6 hours/month | Aligned with 99.5% target |

---

## Security Requirements

### SEC-01: Input Validation
- ETL job validates all input fields before processing (BR-01)
- Invalid records are skipped — never passed to downstream logic
- No SQL injection risk (no SQL queries in ETL path)

### SEC-02: Authentication & Authorization
- Glue Crawler IAM role: read-only on raw S3 bucket + Glue Catalog write
- Glue ETL Job IAM role: read raw bucket, write processed bucket, Glue Catalog access
- All roles use inline policies with explicit resource ARNs (no `*` on actions)
- S3 buckets block all public access

### SEC-03: Secrets Management
- No hardcoded credentials in any source file
- No AWS account IDs in CDK code (use `Aws.ACCOUNT_ID` / `Aws.REGION`)
- `.gitignore` covers `cdk.out/`, `.env`, `*.pem`

### SEC-04: Data in Transit
- S3 bucket policies enforce `aws:SecureTransport` (HTTPS only)
- Glue connections use TLS by default (AWS-managed)

### SEC-05: Data at Rest
- Both S3 buckets: SSE-S3 encryption enabled (default encryption)
- Glue Data Catalog: encrypted (AWS-managed)

### SEC-06: Logging & Monitoring
- Glue ETL Job logs to CloudWatch Logs (default behavior)
- Job metrics emitted: records_read, records_valid, records_skipped, records_written
- No PII in log messages (log data is application logs, not user data)

### SEC-07: Dependency Security
- All Python dependencies pinned in `pyproject.toml`
- Use well-known packages only (aws-cdk-lib, pytest, hypothesis, boto3-stubs)
- No transitive dependency from untrusted sources

### SEC-08: Error Handling
- ETL script catches exceptions generically — logs error class and message only
- No stack traces, file paths, or internal details in job output
- Error responses are internal (no external API consumers)

---

## Resiliency Requirements

### RES-03: Retry & Timeout
- Glue ETL Job: max 2 retries, 30-second delay between attempts
- Glue ETL Job timeout: 60 minutes (prevents runaway jobs)
- Glue Crawler: max 2 retries (AWS default)

### RES-04: Graceful Degradation
- Invalid records → skip and count (job continues)
- Empty input → job succeeds with 0 records written + info log
- Partial S3 prefix → job processes available files only

### RES-05: Health Checks
- Not directly applicable (batch job, not long-running service)
- Proxy: Job completion status + CloudWatch metrics serve as health indicators

### RES-06: Observability
- Structured logging with job run ID as correlation identifier
- Metrics: job_duration, records_read, records_valid, records_skipped, records_written
- CloudWatch Logs for full job output

### RES-07: Data Durability
- Raw data preserved in raw zone (never deleted by ETL)
- Processed data re-derivable from raw zone at any time
- S3 versioning: not required (data is append-only, re-processable)

### RES-08: Capacity Planning
- Glue ETL Job: G.1X worker type, 2 workers (appropriate for demo scale)
- Scalable by increasing NumberOfWorkers in CDK config

### RES-10: Blast Radius Limitation
- Raw and processed zones in separate S3 buckets (isolation)
- ETL job failure doesn't affect raw data or catalog
- Crawler and ETL job have separate IAM roles (permission isolation)

---

## Testing Requirements

### TEST-01: Identify Properties
- P1: Timestamp normalization round-trip
- P2: Log level classification determinism
- P3: Partition key consistency with timestamp
- P4: No data loss (input fields preserved)
- P5: Transformation idempotency

### TEST-02: Input Generation
- Use Hypothesis library with custom strategies for:
  - Valid ISO 8601 timestamps (with/without timezone)
  - Log levels (valid + edge cases)
  - Service names (varying lengths, special characters)
  - Messages (varying lengths including max 4096)
  - UUIDs (valid + malformed)
  - Duration values (0, positive, edge of int range)

### TEST-03: Shrinking & Reproducibility
- Hypothesis database stored in `.hypothesis/` directory
- CI runs with fixed seed for reproducibility
- `.hypothesis/` in `.gitignore` (regenerated per environment)

### TEST-04: Coverage Targets
- Serialization: timestamp parse→format round-trip
- Classification: log_level → is_error mapping
- Business logic: validate → transform pipeline invariants

### TEST-05: CI Integration
- `hypothesis.settings(max_examples=100)` for CI
- `hypothesis.settings(max_examples=10)` for local dev (fast feedback)
- PBT failures block the build

---

## Performance Requirements

| Metric | Target | Notes |
|--------|--------|-------|
| ETL Throughput | 10K records/minute | Demo scale, G.1X x2 workers |
| Job Duration | < 10 minutes | For up to 100K records |
| Crawler Duration | < 5 minutes | Single table scan |

---

## Code Quality Requirements

| Attribute | Standard |
|-----------|----------|
| Style | PEP 8 (enforced via ruff) |
| Type hints | All public functions |
| Docstrings | Google-style on all public APIs |
| Test coverage | > 80% line coverage for ETL logic |
