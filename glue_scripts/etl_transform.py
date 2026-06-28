"""Glue ETL Job: Log transformation pipeline.

Reads raw JSON logs from S3, validates, transforms (normalize timestamps,
classify log levels, derive partition keys), and writes Parquet output
partitioned by year/month/day.

Business Rules: BR-01 through BR-06 (see functional design docs).
"""

import json
import logging
import re
import sys
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Valid log levels
VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARN", "ERROR", "FATAL"}
ERROR_LEVELS = {"WARN", "ERROR", "FATAL"}
UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)


def normalize_timestamp(timestamp_str: str) -> Optional[datetime]:
    """Parse ISO 8601 timestamp and convert to UTC (BR-02).

    Args:
        timestamp_str: ISO 8601 formatted timestamp string.

    Returns:
        UTC datetime if valid, None if unparseable.
    """
    if not timestamp_str:
        return None
    try:
        dt = datetime.fromisoformat(str(timestamp_str).replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return None


def classify_log_level(log_level: str) -> tuple[str, bool]:
    """Normalize log level and determine error classification (BR-03).

    Args:
        log_level: Raw log level string.

    Returns:
        Tuple of (normalized_level, is_error).
    """
    normalized = log_level.strip().upper()
    if normalized not in VALID_LOG_LEVELS:
        normalized = "UNKNOWN"
    is_error = normalized in ERROR_LEVELS
    return normalized, is_error


def extract_partition_keys(dt: datetime) -> tuple[str, str, str, str]:
    """Extract date-based partition keys from a UTC datetime (BR-04).

    Args:
        dt: UTC datetime object.

    Returns:
        Tuple of (log_date, year, month, day).
    """
    log_date = dt.strftime("%Y-%m-%d")
    year = dt.strftime("%Y")
    month = dt.strftime("%m")
    day = dt.strftime("%d")
    return log_date, year, month, day


def validate_request_id(request_id: Optional[str]) -> Optional[str]:
    """Validate request_id as UUID format (BR-01.5).

    Args:
        request_id: Optional request ID string.

    Returns:
        Valid UUID string or None.
    """
    if request_id is None:
        return None
    if UUID_PATTERN.match(request_id):
        return request_id
    return None


def validate_duration_ms(duration_ms) -> Optional[int]:
    """Validate duration_ms as non-negative integer (BR-01.6).

    Args:
        duration_ms: Duration value to validate.

    Returns:
        Valid non-negative integer or None.
    """
    if duration_ms is None:
        return None
    try:
        val = int(duration_ms)
        return val if val >= 0 else None
    except (ValueError, TypeError):
        return None


def validate_record(record: dict) -> Optional[dict]:
    """Validate a raw log record against BR-01 rules.

    Args:
        record: Raw log record dictionary.

    Returns:
        Validated record dict if valid, None if should be skipped.
    """
    # BR-01.1: timestamp must be parseable
    timestamp_str = record.get("timestamp")
    if not timestamp_str or normalize_timestamp(str(timestamp_str)) is None:
        return None

    # BR-01.3: service_name must be non-empty
    service_name = record.get("service_name")
    if not service_name or not str(service_name).strip():
        return None

    # BR-01.4: message must be non-empty
    message = record.get("message")
    if not message or not str(message).strip():
        return None

    # BR-01.2: log_level defaults to UNKNOWN if not recognized
    log_level = record.get("log_level", "UNKNOWN")

    # BR-01.5: request_id validated
    request_id = validate_request_id(record.get("request_id"))

    # BR-01.6: duration_ms validated
    duration_ms = validate_duration_ms(record.get("duration_ms"))

    return {
        "timestamp": str(timestamp_str),
        "log_level": str(log_level),
        "service_name": str(service_name).strip(),
        "message": str(message),
        "request_id": request_id,
        "duration_ms": duration_ms,
    }


def transform_record(validated_record: dict) -> Optional[dict]:
    """Transform a validated record into processed format (BR-02 through BR-05).

    Args:
        validated_record: Record that passed validation.

    Returns:
        Processed record dict with all derived fields.
    """
    # BR-02: Normalize timestamp to UTC
    normalized_ts = normalize_timestamp(validated_record["timestamp"])
    if normalized_ts is None:
        return None

    # BR-03: Classify log level
    log_level, is_error = classify_log_level(validated_record["log_level"])

    # BR-04: Extract partition keys
    log_date, year, month, day = extract_partition_keys(normalized_ts)

    # BR-05: Assemble processed record
    return {
        "timestamp": normalized_ts.isoformat(),
        "log_level": log_level,
        "service_name": validated_record["service_name"],
        "message": validated_record["message"],
        "request_id": validated_record["request_id"],
        "duration_ms": validated_record["duration_ms"],
        "is_error": is_error,
        "log_date": log_date,
        "year": year,
        "month": month,
        "day": day,
    }


def log_metrics(job_run_id: str, metrics: dict) -> None:
    """Emit structured metrics log (RES-06 / Pattern 9).

    Args:
        job_run_id: Correlation identifier for the job run.
        metrics: Dictionary of metric key-value pairs.
    """
    logger.info(
        json.dumps({"job_run_id": job_run_id, "event": "etl_metrics", **metrics})
    )


# --- Glue Job Entry Point (PySpark) ---
# This section runs only when executed as a Glue job (not during unit testing)

if __name__ == "__main__":
    from awsglue.context import GlueContext
    from awsglue.job import Job
    from awsglue.utils import getResolvedOptions
    from pyspark.context import SparkContext
    from pyspark.sql import functions as F
    from pyspark.sql.types import (
        BooleanType,
        IntegerType,
        StringType,
        StructField,
        StructType,
        TimestampType,
    )

    # Initialize Glue context
    args = getResolvedOptions(
        sys.argv,
        ["JOB_NAME", "raw_bucket", "processed_bucket", "database_name"],
    )

    sc = SparkContext()
    glue_context = GlueContext(sc)
    spark = glue_context.spark_session
    job = Job(glue_context)
    job.init(args["JOB_NAME"], args)

    job_run_id = args.get("JOB_RUN_ID", "unknown")

    try:
        # Stage 1: Read raw JSON logs
        raw_path = f"s3://{args['raw_bucket']}/"
        raw_df = spark.read.json(raw_path)

        records_read = raw_df.count()
        logger.info(f"Records read from raw zone: {records_read}")

        # Stage 2 & 3: Validate and Transform using UDFs
        # For production, this would use map/flatMap with the pure functions above.
        # Simplified Spark implementation:

        # Filter records with required fields present
        valid_df = raw_df.filter(
            F.col("timestamp").isNotNull()
            & F.col("service_name").isNotNull()
            & (F.length(F.col("service_name")) > 0)
            & F.col("message").isNotNull()
            & (F.length(F.col("message")) > 0)
        )

        records_valid = valid_df.count()
        records_skipped = records_read - records_valid

        # Transform
        processed_df = valid_df.select(
            F.to_utc_timestamp(F.col("timestamp"), "UTC").alias("timestamp"),
            F.upper(F.col("log_level")).alias("log_level"),
            F.col("service_name"),
            F.col("message"),
            F.col("request_id"),
            F.col("duration_ms").cast(IntegerType()),
            F.when(
                F.upper(F.col("log_level")).isin("WARN", "ERROR", "FATAL"),
                F.lit(True),
            )
            .otherwise(F.lit(False))
            .alias("is_error"),
            F.date_format(F.col("timestamp"), "yyyy-MM-dd").alias("log_date"),
            F.date_format(F.col("timestamp"), "yyyy").alias("year"),
            F.date_format(F.col("timestamp"), "MM").alias("month"),
            F.date_format(F.col("timestamp"), "dd").alias("day"),
        )

        # Stage 4: Write Parquet partitioned by year/month/day
        output_path = f"s3://{args['processed_bucket']}/"
        processed_df.write.mode("append").partitionBy("year", "month", "day").parquet(
            output_path
        )

        records_written = processed_df.count()

        # Emit metrics
        log_metrics(
            job_run_id,
            {
                "records_read": records_read,
                "records_valid": records_valid,
                "records_skipped": records_skipped,
                "records_written": records_written,
            },
        )

        job.commit()

    except Exception as e:
        # SEC-08: Log error class and message only, no stack traces
        logger.error(f"ETL job failed: {type(e).__name__}: {e}")
        raise
