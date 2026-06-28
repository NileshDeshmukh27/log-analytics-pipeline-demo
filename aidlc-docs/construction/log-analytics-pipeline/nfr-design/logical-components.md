# Logical Components — log-analytics-pipeline

## Component Diagram

```
┌────────────────────────────────────────────────────────────────────┐
│                         CDK STACK                                    │
│                   (LogAnalyticsStack)                                │
├────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────────┐     ┌─────────────────┐                       │
│  │  Raw S3 Bucket   │     │ Processed Bucket │                       │
│  │  (encrypted,     │     │ (encrypted,      │                       │
│  │   no public)     │     │  no public)      │                       │
│  └────────┬─────────┘     └────────▲─────────┘                       │
│           │                         │                                 │
│           ▼                         │                                 │
│  ┌─────────────────┐     ┌─────────┴─────────┐                       │
│  │  Glue Crawler    │     │  Glue ETL Job     │                       │
│  │  (CrawlerRole)   │     │  (EtlJobRole)     │                       │
│  └────────┬─────────┘     └────────┬─────────┘                       │
│           │                         │                                 │
│           ▼                         │                                 │
│  ┌─────────────────────────────────┴──────────────────────────┐     │
│  │                   Glue Data Catalog                          │     │
│  │                  (log-analytics-db)                           │     │
│  │          ┌──────────┐        ┌──────────────┐               │     │
│  │          │ raw_logs  │        │processed_logs│               │     │
│  │          └──────────┘        └──────────────┘               │     │
│  └──────────────────────────────────────────────────────────────┘     │
│                                                                      │
└────────────────────────────────────────────────────────────────────┘
```

---

## Component: LogAnalyticsStack (CDK)

**File**: `infra/log_analytics_stack.py`

| Resource | CDK Construct | Key Configuration |
|----------|---------------|-------------------|
| Raw Bucket | `s3.Bucket` | encryption=S3_MANAGED, block_public_access=BLOCK_ALL, enforce_ssl=True |
| Processed Bucket | `s3.Bucket` | encryption=S3_MANAGED, block_public_access=BLOCK_ALL, enforce_ssl=True |
| Glue Database | `glue.CfnDatabase` | name="log-analytics-db" |
| Crawler Role | `iam.Role` | read raw bucket + catalog write |
| ETL Job Role | `iam.Role` | read raw + write processed + catalog read |
| Glue Crawler | `glue.CfnCrawler` | targets=raw bucket, database=log-analytics-db |
| Glue ETL Job | `glue.CfnJob` | script=glue_scripts/etl_transform.py, max_retries=2, timeout=60 |

---

## Component: ETL Transform Script (PySpark)

**File**: `glue_scripts/etl_transform.py`

| Function | Responsibility | Pattern Applied |
|----------|---------------|-----------------|
| `main()` | Orchestrate pipeline stages | Safe Error Handling (P6) |
| `read_raw_logs()` | Read JSON from S3 | - |
| `validate_records()` | Apply BR-01 rules | Graceful Degradation (P7) |
| `normalize_timestamp()` | Parse & convert to UTC | PBT Property P1 |
| `classify_log_level()` | Determine is_error | PBT Property P2 |
| `extract_partition_keys()` | Derive year/month/day | PBT Property P3 |
| `transform_records()` | Apply all transformations | PBT Property P4, P5 |
| `write_processed_logs()` | Write Parquet partitioned | - |
| `log_metrics()` | Emit structured metrics | Structured Logging (P9) |

---

## Component: Test Suite

**File**: `tests/test_etl_properties.py`

| Test Class | Properties Verified | Strategy |
|------------|--------------------| ---------|
| `TestTimestampNormalization` | P1: round-trip | ISO 8601 timestamps with timezones |
| `TestLogLevelClassification` | P2: determinism | All valid + edge case levels |
| `TestPartitionConsistency` | P3: date alignment | Random datetimes in valid range |
| `TestDataPreservation` | P4: no data loss | Full log record strategy |
| `TestIdempotency` | P5: same output twice | Re-process same record |

**File**: `tests/test_etl_logic.py`

| Test | Coverage |
|------|----------|
| `test_validate_valid_record` | Happy path validation |
| `test_validate_missing_timestamp` | BR-01.1 skip behavior |
| `test_validate_invalid_log_level` | BR-01.2 default behavior |
| `test_transform_utc_timestamp` | BR-02 normalization |
| `test_transform_timezone_offset` | BR-02 timezone handling |
| `test_error_classification` | BR-03 is_error logic |
| `test_partition_key_derivation` | BR-04 date extraction |

**File**: `tests/test_stack.py`

| Test | Assertion |
|------|-----------|
| `test_s3_buckets_created` | 2 S3 buckets exist |
| `test_s3_encryption_enabled` | SSE-S3 on both buckets |
| `test_s3_public_access_blocked` | BlockPublicAccess on both |
| `test_glue_database_created` | Database with correct name |
| `test_glue_crawler_configured` | Crawler targets raw bucket |
| `test_glue_job_retry_config` | max_retries=2, timeout=60 |
| `test_iam_roles_least_privilege` | No wildcard actions |

---

## Dependency Map

```
infra/log_analytics_stack.py
  └── references → glue_scripts/etl_transform.py (script location)

tests/test_stack.py
  └── imports → infra/log_analytics_stack.py (CDK assertions)

tests/test_etl_logic.py
  └── imports → glue_scripts/etl_transform.py (unit functions)

tests/test_etl_properties.py
  └── imports → glue_scripts/etl_transform.py (property verification)
```
