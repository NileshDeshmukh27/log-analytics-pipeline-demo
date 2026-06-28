# User Stories

## STORY-01: Log Ingestion with Schema Discovery

**As a** Data Engineer,
**I want** raw JSON log files landing in S3 to have their schema automatically discovered by a Glue Crawler,
**So that** I don't have to manually define and maintain table schemas as log formats evolve.

### Acceptance Criteria

- [ ] S3 bucket exists for raw log zone with encryption at rest enabled (SEC-05)
- [ ] S3 bucket blocks public access (SEC-02)
- [ ] Glue Crawler is configured to scan the raw S3 path
- [ ] Glue Crawler populates the Data Catalog with correct column types (timestamp, log_level, service_name, message, request_id, duration_ms)
- [ ] Crawler IAM role follows least-privilege — only GetObject on the raw bucket and Glue catalog write permissions (SEC-02)
- [ ] Crawler has retry configuration for transient failures (RES-03)
- [ ] CDK defines the S3 bucket and Glue Crawler as infrastructure

### Feature Area
Log Ingestion + Infrastructure

---

## STORY-02: ETL Log Transformation

**As a** Data Engineer,
**I want** a Glue ETL Job that reads raw logs, normalizes timestamps, filters error-level logs, enriches with derived fields, and writes Parquet output partitioned by date,
**So that** downstream consumers get clean, queryable, performant data.

### Acceptance Criteria

- [ ] Glue ETL Job reads from raw S3 zone
- [ ] Job parses ISO 8601 timestamps and normalizes to UTC
- [ ] Job filters and flags error/warn level logs with a derived `is_error` boolean field
- [ ] Job adds derived field `log_date` (YYYY-MM-DD) for partitioning
- [ ] Output is written to processed S3 zone in Parquet format, partitioned by year/month/day
- [ ] Processed S3 bucket has encryption at rest enabled (SEC-05)
- [ ] ETL script does not expose internal paths or stack traces in error output (SEC-08)
- [ ] Job has retry configuration: max 2 retries with backoff (RES-03)
- [ ] Job has timeout configured to prevent infinite runs (RES-03)
- [ ] ETL transformation logic has property-based tests verifying round-trip and invariant properties (TEST-01, TEST-02)
- [ ] CDK defines the Glue ETL Job, processed S3 bucket, and job IAM role

### Feature Area
ETL Transformation + Infrastructure

---

## STORY-03: Data Catalog Management

**As a** Data Engineer,
**I want** a Glue Data Catalog database that holds metadata for both raw and processed tables,
**So that** I can discover and query data through a centralized catalog without manual DDL.

### Acceptance Criteria

- [ ] Glue Database exists in the Data Catalog
- [ ] Raw table definition is populated by the Crawler (from STORY-01)
- [ ] Processed table definition reflects Parquet schema with partition keys (year, month, day)
- [ ] Catalog database name follows naming convention (lowercase, hyphenated)
- [ ] No credentials or secrets stored in catalog connection properties (SEC-03)
- [ ] CDK defines the Glue Database resource

### Feature Area
Data Catalog + Infrastructure

---

## STORY-04: Infrastructure as Code (CDK Stack)

**As a** Platform Engineer,
**I want** all AWS resources defined in a single CDK stack using Python,
**So that** the entire pipeline infrastructure is version-controlled, reproducible, and auditable.

### Acceptance Criteria

- [ ] Single CDK stack defines all resources: S3 buckets, Glue Database, Glue Crawler, Glue ETL Job, IAM roles
- [ ] CDK app is synthesizable — `cdk synth` produces valid CloudFormation without errors
- [ ] No hardcoded AWS account IDs, secrets, or credentials in CDK code (SEC-03)
- [ ] All S3 buckets have default encryption enabled via CDK properties (SEC-05)
- [ ] All S3 buckets block public access (SEC-02)
- [ ] IAM roles use inline policies with least-privilege permissions (SEC-02)
- [ ] CDK code has type hints and docstrings (NFR-01)
- [ ] CDK construct tests verify resource creation using assertions (pytest)
- [ ] Project structure is organized: `infra/`, `glue_scripts/`, `tests/`
- [ ] `pyproject.toml` defines all dependencies with pinned versions (SEC-07)

### Feature Area
Infrastructure + Project Setup

---

## Story-Persona Mapping

| Story | Primary Persona | Secondary Persona |
|-------|----------------|-------------------|
| STORY-01 | Alex (Data Engineer) | Jordan (Platform Engineer) |
| STORY-02 | Alex (Data Engineer) | Jordan (Platform Engineer) |
| STORY-03 | Alex (Data Engineer) | Jordan (Platform Engineer) |
| STORY-04 | Jordan (Platform Engineer) | Alex (Data Engineer) |

---

## INVEST Compliance

| Criterion | Status | Notes |
|-----------|--------|-------|
| **Independent** | ✅ | Each story can be implemented and tested independently |
| **Negotiable** | ✅ | Acceptance criteria can be adjusted based on constraints |
| **Valuable** | ✅ | Each delivers a distinct piece of pipeline functionality |
| **Estimable** | ✅ | Scope is clear and bounded |
| **Small** | ✅ | Coarse but bounded — each is a single unit of work |
| **Testable** | ✅ | Acceptance criteria are verifiable with tests |
