"""Unit tests for ETL transformation logic.

Tests cover business rules BR-01 through BR-05 with example-based tests.
"""

from datetime import datetime, timezone

from glue_scripts.etl_transform import (
    classify_log_level,
    extract_partition_keys,
    normalize_timestamp,
    transform_record,
    validate_duration_ms,
    validate_record,
    validate_request_id,
)


class TestNormalizeTimestamp:
    """Tests for BR-02: Timestamp normalization."""

    def test_utc_timestamp(self):
        result = normalize_timestamp("2026-06-28T14:30:00+00:00")
        assert result is not None
        assert result.tzinfo == timezone.utc
        assert result.hour == 14

    def test_z_suffix(self):
        result = normalize_timestamp("2026-06-28T14:30:00Z")
        assert result is not None
        assert result.tzinfo == timezone.utc

    def test_timezone_offset_positive(self):
        result = normalize_timestamp("2026-06-28T19:30:00+05:00")
        assert result is not None
        assert result.tzinfo == timezone.utc
        assert result.hour == 14  # 19:30 +05:00 = 14:30 UTC

    def test_timezone_offset_negative(self):
        result = normalize_timestamp("2026-06-28T09:30:00-05:00")
        assert result is not None
        assert result.hour == 14  # 09:30 -05:00 = 14:30 UTC

    def test_invalid_timestamp(self):
        assert normalize_timestamp("not-a-timestamp") is None

    def test_empty_string(self):
        assert normalize_timestamp("") is None

    def test_none_input(self):
        assert normalize_timestamp(None) is None  # type: ignore


class TestClassifyLogLevel:
    """Tests for BR-03: Log level classification."""

    def test_debug_not_error(self):
        level, is_error = classify_log_level("DEBUG")
        assert level == "DEBUG"
        assert is_error is False

    def test_info_not_error(self):
        level, is_error = classify_log_level("INFO")
        assert level == "INFO"
        assert is_error is False

    def test_warn_is_error(self):
        level, is_error = classify_log_level("WARN")
        assert level == "WARN"
        assert is_error is True

    def test_error_is_error(self):
        level, is_error = classify_log_level("ERROR")
        assert level == "ERROR"
        assert is_error is True

    def test_fatal_is_error(self):
        level, is_error = classify_log_level("FATAL")
        assert level == "FATAL"
        assert is_error is True

    def test_case_insensitive(self):
        level, is_error = classify_log_level("error")
        assert level == "ERROR"
        assert is_error is True

    def test_unknown_level(self):
        level, is_error = classify_log_level("TRACE")
        assert level == "UNKNOWN"
        assert is_error is False

    def test_whitespace_handling(self):
        level, is_error = classify_log_level("  INFO  ")
        assert level == "INFO"
        assert is_error is False


class TestExtractPartitionKeys:
    """Tests for BR-04: Date partitioning."""

    def test_basic_extraction(self):
        dt = datetime(2026, 6, 28, 14, 30, 0, tzinfo=timezone.utc)
        log_date, year, month, day = extract_partition_keys(dt)
        assert log_date == "2026-06-28"
        assert year == "2026"
        assert month == "06"
        assert day == "28"

    def test_january_zero_padded(self):
        dt = datetime(2026, 1, 5, 0, 0, 0, tzinfo=timezone.utc)
        log_date, year, month, day = extract_partition_keys(dt)
        assert month == "01"
        assert day == "05"

    def test_december(self):
        dt = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        _, year, month, day = extract_partition_keys(dt)
        assert year == "2026"
        assert month == "12"
        assert day == "31"


class TestValidateRequestId:
    """Tests for BR-01.5: Request ID validation."""

    def test_valid_uuid(self):
        result = validate_request_id("550e8400-e29b-41d4-a716-446655440000")
        assert result == "550e8400-e29b-41d4-a716-446655440000"

    def test_invalid_uuid(self):
        assert validate_request_id("not-a-uuid") is None

    def test_none_input(self):
        assert validate_request_id(None) is None

    def test_empty_string(self):
        assert validate_request_id("") is None


class TestValidateDurationMs:
    """Tests for BR-01.6: Duration validation."""

    def test_valid_positive(self):
        assert validate_duration_ms(150) == 150

    def test_zero(self):
        assert validate_duration_ms(0) == 0

    def test_negative(self):
        assert validate_duration_ms(-1) is None

    def test_none(self):
        assert validate_duration_ms(None) is None

    def test_string_number(self):
        assert validate_duration_ms("100") == 100

    def test_invalid_string(self):
        assert validate_duration_ms("abc") is None


class TestValidateRecord:
    """Tests for BR-01: Input validation."""

    def test_valid_complete_record(self):
        record = {
            "timestamp": "2026-06-28T14:30:00Z",
            "log_level": "INFO",
            "service_name": "auth-service",
            "message": "User logged in",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "duration_ms": 150,
        }
        result = validate_record(record)
        assert result is not None
        assert result["service_name"] == "auth-service"

    def test_missing_timestamp(self):
        record = {"log_level": "INFO", "service_name": "svc", "message": "msg"}
        assert validate_record(record) is None

    def test_invalid_timestamp(self):
        record = {
            "timestamp": "invalid",
            "log_level": "INFO",
            "service_name": "svc",
            "message": "msg",
        }
        assert validate_record(record) is None

    def test_empty_service_name(self):
        record = {
            "timestamp": "2026-06-28T14:30:00Z",
            "log_level": "INFO",
            "service_name": "",
            "message": "msg",
        }
        assert validate_record(record) is None

    def test_empty_message(self):
        record = {
            "timestamp": "2026-06-28T14:30:00Z",
            "log_level": "INFO",
            "service_name": "svc",
            "message": "",
        }
        assert validate_record(record) is None

    def test_minimal_valid_record(self):
        record = {
            "timestamp": "2026-06-28T14:30:00Z",
            "log_level": "DEBUG",
            "service_name": "svc",
            "message": "hello",
        }
        result = validate_record(record)
        assert result is not None
        assert result["request_id"] is None
        assert result["duration_ms"] is None


class TestTransformRecord:
    """Tests for BR-02 through BR-05: Full transformation."""

    def test_full_transform(self):
        validated = {
            "timestamp": "2026-06-28T14:30:00Z",
            "log_level": "ERROR",
            "service_name": "auth-service",
            "message": "Connection timeout",
            "request_id": "550e8400-e29b-41d4-a716-446655440000",
            "duration_ms": 5000,
        }
        result = transform_record(validated)
        assert result is not None
        assert result["log_level"] == "ERROR"
        assert result["is_error"] is True
        assert result["log_date"] == "2026-06-28"
        assert result["year"] == "2026"
        assert result["month"] == "06"
        assert result["day"] == "28"
        assert result["request_id"] == "550e8400-e29b-41d4-a716-446655440000"
        assert result["duration_ms"] == 5000

    def test_info_not_error(self):
        validated = {
            "timestamp": "2026-01-15T08:00:00Z",
            "log_level": "info",
            "service_name": "api",
            "message": "Request processed",
            "request_id": None,
            "duration_ms": None,
        }
        result = transform_record(validated)
        assert result is not None
        assert result["is_error"] is False
        assert result["log_level"] == "INFO"
        assert result["year"] == "2026"
        assert result["month"] == "01"
        assert result["day"] == "15"
