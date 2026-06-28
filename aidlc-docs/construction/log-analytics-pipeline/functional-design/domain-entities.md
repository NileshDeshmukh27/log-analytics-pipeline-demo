# Domain Entities — log-analytics-pipeline

## Entity: RawLogRecord

The input format — JSON log entries as produced by application services.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| timestamp | string (ISO 8601) | Yes | When the event occurred |
| log_level | string | Yes | Severity: DEBUG, INFO, WARN, ERROR, FATAL |
| service_name | string | Yes | Name of the producing service |
| message | string | Yes | Human-readable log message |
| request_id | string | No | Correlation ID for request tracing |
| duration_ms | integer | No | Processing duration in milliseconds |

### Constraints
- `timestamp` must be valid ISO 8601 (e.g., `2026-06-28T14:30:00Z` or `2026-06-28T14:30:00+05:30`)
- `log_level` must be one of: DEBUG, INFO, WARN, ERROR, FATAL (case-insensitive)
- `service_name` must be non-empty string, max 128 characters
- `message` must be non-empty string, max 4096 characters
- `request_id` if present, must be valid UUID format
- `duration_ms` if present, must be non-negative integer

---

## Entity: ProcessedLogRecord

The output format — enriched and normalized log data in Parquet.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| timestamp | timestamp (UTC) | Yes | Normalized UTC timestamp |
| log_level | string | Yes | Uppercase severity level |
| service_name | string | Yes | Producing service name |
| message | string | Yes | Log message |
| request_id | string | No | Correlation ID (null if not provided) |
| duration_ms | integer | No | Duration (null if not provided) |
| is_error | boolean | Yes | Derived: true if log_level in (WARN, ERROR, FATAL) |
| log_date | string (YYYY-MM-DD) | Yes | Derived: date portion for partitioning |
| year | string | Yes | Partition key: 4-digit year |
| month | string | Yes | Partition key: 2-digit month |
| day | string | Yes | Partition key: 2-digit day |

### Derivation Rules
- `timestamp`: Parse ISO 8601 input → convert to UTC
- `log_level`: Uppercase normalize
- `is_error`: `log_level IN ('WARN', 'ERROR', 'FATAL')`
- `log_date`: Extract date from UTC timestamp as `YYYY-MM-DD`
- `year`: Extract from log_date
- `month`: Extract from log_date (zero-padded)
- `day`: Extract from log_date (zero-padded)

---

## Entity: GlueCatalogTable

Metadata representation in the Glue Data Catalog.

| Attribute | Value |
|-----------|-------|
| Database | `log-analytics-db` |
| Raw Table | `raw_logs` — JSON SerDe, partitioned by S3 prefix |
| Processed Table | `processed_logs` — Parquet, partitioned by year/month/day |

---

## Entity Relationships

```
RawLogRecord (S3 JSON)
       │
       │ [Glue Crawler discovers schema]
       ▼
GlueCatalogTable (raw_logs)
       │
       │ [Glue ETL Job transforms]
       ▼
ProcessedLogRecord (S3 Parquet)
       │
       │ [Glue Crawler discovers schema]
       ▼
GlueCatalogTable (processed_logs)
```
