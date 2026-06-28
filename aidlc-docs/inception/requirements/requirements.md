# Requirements Document

## Intent Analysis

- **User Request**: Create a small demo project to exercise the AIDLC workflow, AWS Data Engineering power, and Infrastructure as Code power. Code generation only — no deployment.
- **Request Type**: New Project (Greenfield)
- **Scope**: Multiple Components (data pipeline + CDK infrastructure)
- **Complexity**: Moderate
- **Requirements Depth**: Standard

---

## Project Overview

A **log analytics data pipeline** project that demonstrates:
1. AWS Glue Crawler for schema discovery
2. AWS Glue ETL Job for log transformation
3. AWS CDK (Python) for infrastructure definition
4. Organized project structure with separation of concerns

The project generates all code artifacts but is NOT intended for deployment — it serves as a demonstration of the AIDLC workflow and integrated Kiro powers.

---

## Functional Requirements

### FR-01: Log Ingestion Layer
- Raw log files land in an S3 bucket (raw zone)
- Supported log format: structured JSON logs (application logs with timestamp, level, message, metadata)
- Glue Crawler discovers the schema of raw log files automatically

### FR-02: ETL Transformation
- Glue ETL Job reads raw logs from the raw S3 zone
- Transforms logs: parse timestamps, normalize fields, filter errors, enrich with derived fields
- Writes processed/transformed data to a processed S3 zone in Parquet format
- Partitions output by date (year/month/day)

### FR-03: Data Catalog
- Glue Data Catalog database holds metadata for both raw and processed tables
- Crawler populates table definitions automatically
- Table schema includes: timestamp, log_level, service_name, message, request_id, duration_ms

### FR-04: Infrastructure as Code
- Single AWS CDK stack (Python) defines all resources:
  - S3 buckets (raw and processed zones)
  - Glue Database
  - Glue Crawler
  - Glue ETL Job
  - IAM roles with least-privilege policies
- CDK app is synthesizable (generates valid CloudFormation)

---

## Non-Functional Requirements

### NFR-01: Code Quality
- Python code follows PEP 8 style
- Type hints used throughout
- Docstrings on all public functions and classes

### NFR-02: Security (Extension: Security Baseline ACTIVE)
- No hardcoded credentials (SEC-03)
- S3 buckets with encryption at rest enabled (SEC-05)
- IAM roles follow least-privilege principle (SEC-02)
- Glue job scripts do not expose internal paths in error messages (SEC-08)

### NFR-03: Resiliency (Extension: Resiliency Baseline ACTIVE)
- Glue ETL job has retry configuration (RES-03)
- Availability targets documented (RES-01) — target: 99.5% for batch pipeline (non-real-time)
- RTO: 4 hours, RPO: 24 hours (acceptable for batch log processing)

### NFR-04: Testing (Extension: Property-Based Testing ACTIVE)
- Property-based tests for ETL transformation logic using Hypothesis (TEST-01, TEST-02)
- Standard pytest unit tests for CDK constructs
- Tests are runnable locally without AWS credentials

### NFR-05: Project Structure
- Organized directory layout:
  ```
  /
  ├── infra/              # CDK infrastructure code
  ├── glue_scripts/       # Glue ETL job scripts
  ├── tests/              # Unit and property-based tests
  └── pyproject.toml      # Project configuration
  ```

---

## Technical Constraints

- **Language**: Python 3.11+
- **IaC Tool**: AWS CDK v2 (aws-cdk-lib)
- **Testing**: pytest + hypothesis
- **No deployment** — code generation only
- **No sample data** — just infrastructure and ETL code

---

## Active Extensions

| Extension | Status | Enforcement Level |
|-----------|--------|-------------------|
| Security Baseline | ACTIVE | Blocking (all SEC rules) |
| Property-Based Testing | ACTIVE | Blocking (all TEST rules) |
| Resiliency Baseline | ACTIVE | Blocking (all RES rules) |

---

## Out of Scope

- Actual AWS deployment
- Athena queries (per user choice)
- EMR processing
- Sample data generation
- CI/CD pipeline
- Monitoring dashboards
