# Business Logic Model — log-analytics-pipeline

## Pipeline Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    ETL TRANSFORMATION PIPELINE                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐  │
│  │  READ    │───▶│ VALIDATE │───▶│TRANSFORM │───▶│  WRITE   │  │
│  │  (S3)    │    │  (BR-01) │    │(BR-02~05)│    │(Parquet) │  │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘  │
│                       │                                           │
│                       ▼                                           │
│                 ┌──────────┐                                      │
│                 │  SKIP &  │                                      │
│                 │   LOG    │                                      │
│                 └──────────┘                                      │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Stage 1: Read (Input)

**Function**: `read_raw_logs(source_path: str) -> DataFrame`

- Reads JSON files from the raw S3 zone
- Uses Glue dynamic frame or Spark DataFrame
- Supports recursive reading of partitioned S3 prefixes
- Input schema: RawLogRecord (see domain-entities.md)

---

## Stage 2: Validate (BR-01)

**Function**: `validate_records(df: DataFrame) -> tuple[DataFrame, int]`

- Applies validation rules BR-01.1 through BR-01.6
- Returns: (valid_records_df, skipped_count)
- Skipped records are counted but not written to output
- Validation is non-halting — bad records don't crash the job

**Logic**:
```
FOR each record:
  IF timestamp not parseable → SKIP
  IF service_name is empty → SKIP
  IF message is empty → SKIP
  IF log_level not recognized → SET to "UNKNOWN"
  IF request_id invalid format → SET to null
  IF duration_ms < 0 → SET to null
  EMIT valid record
```

---

## Stage 3: Transform (BR-02 through BR-05)

**Function**: `transform_records(df: DataFrame) -> DataFrame`

Sub-functions:
- `normalize_timestamp(ts: str) -> datetime` — BR-02
- `classify_log_level(level: str) -> tuple[str, bool]` — BR-03
- `extract_partition_keys(ts: datetime) -> tuple[str, str, str, str]` — BR-04
- `enrich_record(record) -> ProcessedLogRecord` — BR-05

**Logic**:
```
FOR each valid record:
  normalized_ts = normalize_timestamp(record.timestamp)
  level, is_error = classify_log_level(record.log_level)
  log_date, year, month, day = extract_partition_keys(normalized_ts)
  
  EMIT ProcessedLogRecord(
    timestamp=normalized_ts,
    log_level=level,
    service_name=record.service_name,
    message=record.message,
    request_id=record.request_id,
    duration_ms=record.duration_ms,
    is_error=is_error,
    log_date=log_date,
    year=year,
    month=month,
    day=day
  )
```

---

## Stage 4: Write (Output)

**Function**: `write_processed_logs(df: DataFrame, output_path: str) -> None`

- Writes to processed S3 zone in Parquet format
- Partitions by: year, month, day (Hive-style)
- Compression: snappy
- Mode: append (each job run adds data)

---

## Orchestration Flow

1. **Glue Crawler (Raw)**: Runs on schedule or trigger → discovers raw log schema → updates Data Catalog
2. **Glue ETL Job**: Runs on schedule or trigger → reads raw → validates → transforms → writes processed
3. **Glue Crawler (Processed)**: Runs after ETL job → discovers processed schema → updates Data Catalog

---

## Error Handling Strategy

| Scenario | Behavior |
|----------|----------|
| Invalid record | Skip and increment counter (non-halting) |
| S3 read failure | Job fails → Glue retries (max 2, with backoff) |
| S3 write failure | Job fails → Glue retries (max 2, with backoff) |
| Job timeout | Job terminates → next run resumes from bookmark |
| All records invalid | Job succeeds with 0 output records + warning log |

---

## Observability

| Metric | Description |
|--------|-------------|
| records_read | Total records read from raw zone |
| records_valid | Records passing validation |
| records_skipped | Records failing validation |
| records_written | Records written to processed zone |
| job_duration_seconds | Total ETL job execution time |
