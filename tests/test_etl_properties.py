"""Property-based tests for ETL transformation logic (TEST-01 through TEST-04).

Uses Hypothesis to verify invariants over randomized inputs.
Properties tested:
- P1: Timestamp normalization round-trip
- P2: Log level classification determinism
- P3: Partition key consistency with timestamp
- P4: No data loss (input fields preserved in output)
- P5: Transformation idempotency
"""

from datetime import datetime, timedelta, timezone

from hypothesis import given
from hypothesis import strategies as st

from glue_scripts.etl_transform import (
    classify_log_level,
    extract_partition_keys,
    normalize_timestamp,
    transform_record,
    validate_record,
)

# --- Custom Strategies (TEST-02) ---

valid_log_levels = st.sampled_from(["DEBUG", "INFO", "WARN", "ERROR", "FATAL"])

valid_timestamps = st.datetimes(
    min_value=datetime(2020, 1, 1),
    max_value=datetime(2030, 12, 31),
    timezones=st.just(timezone.utc),
).map(lambda dt: dt.isoformat())

timezone_offsets = st.integers(min_value=-12, max_value=14).map(
    lambda h: timezone(timedelta(hours=h))
)

timestamps_with_tz = st.datetimes(
    min_value=datetime(2020, 1, 1),
    max_value=datetime(2030, 12, 31),
    timezones=timezone_offsets,
).map(lambda dt: dt.isoformat())

service_names = st.text(
    min_size=1,
    max_size=128,
    alphabet=st.characters(whitelist_categories=("L", "N", "Pd")),
)

messages = st.text(min_size=1, max_size=256)

uuids = st.uuids().map(str)

durations = st.integers(min_value=0, max_value=2**31 - 1)

valid_records = st.fixed_dictionaries(
    {
        "timestamp": valid_timestamps,
        "log_level": valid_log_levels,
        "service_name": service_names,
        "message": messages,
    },
    optional={
        "request_id": uuids,
        "duration_ms": durations,
    },
)


# --- Property Tests ---


class TestTimestampNormalizationProperty:
    """P1: Timestamp round-trip — normalized timestamps are idempotent."""

    @given(timestamps_with_tz)
    def test_normalization_produces_utc(self, ts_str: str):
        """All valid timestamps normalize to UTC."""
        result = normalize_timestamp(ts_str)
        if result is not None:
            assert result.tzinfo == timezone.utc

    @given(timestamps_with_tz)
    def test_normalization_is_idempotent(self, ts_str: str):
        """Normalizing a normalized timestamp yields the same result."""
        first = normalize_timestamp(ts_str)
        if first is not None:
            second = normalize_timestamp(first.isoformat())
            assert first == second


class TestLogLevelClassificationProperty:
    """P2: Classification is deterministic — same input always yields same output."""

    @given(valid_log_levels)
    def test_classification_deterministic(self, level: str):
        """Same log level always produces same classification."""
        result1 = classify_log_level(level)
        result2 = classify_log_level(level)
        assert result1 == result2

    @given(valid_log_levels)
    def test_classification_consistent_with_definition(self, level: str):
        """is_error matches the defined error levels exactly."""
        normalized, is_error = classify_log_level(level)
        expected_error = normalized in {"WARN", "ERROR", "FATAL"}
        assert is_error == expected_error

    @given(st.text(min_size=1, max_size=20))
    def test_unknown_levels_not_error(self, level: str):
        """Unrecognized levels default to UNKNOWN and are not errors."""
        normalized, is_error = classify_log_level(level)
        if normalized == "UNKNOWN":
            assert is_error is False


class TestPartitionConsistencyProperty:
    """P3: Partition keys are consistent with the timestamp."""

    @given(
        st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2030, 12, 31),
            timezones=st.just(timezone.utc),
        )
    )
    def test_partition_matches_date(self, dt: datetime):
        """Partition year/month/day match the actual date of the timestamp."""
        log_date, year, month, day = extract_partition_keys(dt)
        assert log_date == dt.strftime("%Y-%m-%d")
        assert year == str(dt.year).zfill(4)
        assert month == str(dt.month).zfill(2)
        assert day == str(dt.day).zfill(2)

    @given(
        st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2030, 12, 31),
            timezones=st.just(timezone.utc),
        )
    )
    def test_log_date_parseable(self, dt: datetime):
        """log_date is always a valid YYYY-MM-DD string."""
        log_date, _, _, _ = extract_partition_keys(dt)
        parsed = datetime.strptime(log_date, "%Y-%m-%d")
        assert parsed.date() == dt.date()


class TestDataPreservationProperty:
    """P4: No data loss — all valid input fields are preserved in output."""

    @given(valid_records)
    def test_input_fields_preserved(self, record: dict):
        """All input fields from a valid record appear in the transformed output."""
        validated = validate_record(record)
        if validated is not None:
            result = transform_record(validated)
            if result is not None:
                # Core fields must be present
                assert result["service_name"] == validated["service_name"]
                assert result["message"] == validated["message"]
                assert result["request_id"] == validated["request_id"]
                assert result["duration_ms"] == validated["duration_ms"]


class TestIdempotencyProperty:
    """P5: Processing same record twice yields same output."""

    @given(valid_records)
    def test_transform_idempotent(self, record: dict):
        """Transforming the same record twice produces identical results."""
        validated = validate_record(record)
        if validated is not None:
            result1 = transform_record(validated)
            result2 = transform_record(validated)
            assert result1 == result2
