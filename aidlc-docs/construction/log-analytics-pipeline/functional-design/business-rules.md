# Business Rules — log-analytics-pipeline

## BR-01: Input Validation

| Rule | Description | Action on Violation |
|------|-------------|---------------------|
| BR-01.1 | `timestamp` must be parseable as ISO 8601 | Skip record, log warning |
| BR-01.2 | `log_level` must be a recognized severity | Default to "UNKNOWN", flag in output |
| BR-01.3 | `service_name` must be non-empty | Skip record, log warning |
| BR-01.4 | `message` must be non-empty | Skip record, log warning |
| BR-01.5 | `request_id` if present must be UUID format | Set to null, continue processing |
| BR-01.6 | `duration_ms` if present must be >= 0 | Set to null, continue processing |

**Design Decision**: Invalid records are SKIPPED (not halting the job). A count of skipped records is tracked for observability.

---

## BR-02: Timestamp Normalization

| Rule | Description |
|------|-------------|
| BR-02.1 | Parse ISO 8601 timestamp with timezone support |
| BR-02.2 | Convert all timestamps to UTC |
| BR-02.3 | If timezone is missing, assume UTC |
| BR-02.4 | Output as Python datetime (for Parquet timestamp column) |

**Property**: `normalize(timestamp).tzinfo == UTC` for all valid inputs (round-trip invariant for TEST-01)

---

## BR-03: Log Level Classification

| Rule | Description |
|------|-------------|
| BR-03.1 | Normalize log_level to uppercase |
| BR-03.2 | Derive `is_error = True` if log_level in (WARN, ERROR, FATAL) |
| BR-03.3 | Derive `is_error = False` if log_level in (DEBUG, INFO) |
| BR-03.4 | If log_level is unrecognized (after BR-01.2 default), `is_error = False` |

**Property**: `is_error == (log_level in {'WARN', 'ERROR', 'FATAL'})` — deterministic classification (TEST-01)

---

## BR-04: Date Partitioning

| Rule | Description |
|------|-------------|
| BR-04.1 | Extract date from normalized UTC timestamp |
| BR-04.2 | Derive `log_date` as YYYY-MM-DD string |
| BR-04.3 | Derive partition keys: `year` (4 chars), `month` (2 chars, zero-padded), `day` (2 chars, zero-padded) |
| BR-04.4 | Output Parquet is written to path: `s3://processed-bucket/year=YYYY/month=MM/day=DD/` |

**Property**: `parse(log_date) == normalize(timestamp).date()` — consistency between timestamp and partition (TEST-01)

---

## BR-05: Data Enrichment

| Rule | Description |
|------|-------------|
| BR-05.1 | All derived fields (`is_error`, `log_date`, `year`, `month`, `day`) are added to every output record |
| BR-05.2 | Optional fields (`request_id`, `duration_ms`) are preserved as-is if valid, set to null if invalid |
| BR-05.3 | No fields from the input are removed (only added/transformed) |

**Property**: `set(input_fields) ⊆ set(output_fields)` — no data loss (TEST-01)

---

## BR-06: Output Format

| Rule | Description |
|------|-------------|
| BR-06.1 | Output format is Apache Parquet |
| BR-06.2 | Compression: snappy (default Parquet compression) |
| BR-06.3 | Partitioning: Hive-style (`year=YYYY/month=MM/day=DD/`) |
| BR-06.4 | Schema must match ProcessedLogRecord entity exactly |

---

## Property-Based Test Candidates (TEST-01 Compliance)

| Property | Description | Applicable Rule |
|----------|-------------|-----------------|
| P1: Timestamp round-trip | `normalize(format(normalize(ts))) == normalize(ts)` | BR-02 |
| P2: Classification determinism | Same input → same `is_error` output | BR-03 |
| P3: Partition consistency | `partition_keys == extract_date_parts(timestamp)` | BR-04 |
| P4: No data loss | All valid input fields present in output | BR-05 |
| P5: Idempotency | Processing same record twice yields same output | All |

---

## Failure Modes (RES-02 Compliance)

| Component | Failure Mode | Impact | Mitigation |
|-----------|-------------|--------|------------|
| S3 (raw) | Bucket unavailable | Job fails to read input | Retry with backoff (max 2) |
| S3 (processed) | Write failure | Partial output | Job retries; Glue bookmarks prevent re-processing |
| Glue Crawler | Timeout | Catalog not updated | Retry with backoff |
| Glue ETL Job | OOM | Job crashes | Configure appropriate worker type/count |
| Glue ETL Job | Malformed input data | Records skipped | Validation rules (BR-01), skip counter |
| Glue ETL Job | Timeout | Partial processing | Set job timeout, retry from bookmark |
| Data Catalog | Unavailable | Crawler/queries fail | Retry with backoff |
