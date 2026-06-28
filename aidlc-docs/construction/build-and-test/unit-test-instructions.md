# Unit Test Instructions — log-analytics-pipeline

## Running All Tests

```bash
source .venv/bin/activate
pytest tests/ -v
```

**Expected**: 56 tests pass

## Test Breakdown

| Test File | Type | Count | Coverage |
|-----------|------|-------|----------|
| `tests/test_etl_logic.py` | Unit (example-based) | 26 | Business rules BR-01 to BR-05 |
| `tests/test_etl_properties.py` | Property-based (Hypothesis) | 8 | Invariants P1-P5 |
| `tests/test_stack.py` | CDK assertions | 10 | Infrastructure resources |
| **Total** | | **56** (with Hypothesis profiles) | |

## Running Specific Test Files

```bash
# ETL logic only
pytest tests/test_etl_logic.py -v

# Property-based tests only
pytest tests/test_etl_properties.py -v

# CDK stack tests only
pytest tests/test_stack.py -v
```

## Hypothesis Profiles (TEST-05)

```bash
# Fast local development (10 examples per property)
HYPOTHESIS_PROFILE=dev pytest tests/test_etl_properties.py -v

# Thorough CI mode (100 examples per property)
HYPOTHESIS_PROFILE=ci pytest tests/test_etl_properties.py -v
```

## Test Coverage

```bash
pip install pytest-cov
pytest tests/ --cov=glue_scripts --cov=infra --cov-report=term-missing
```

**Target**: > 80% line coverage for `glue_scripts/etl_transform.py`

## What Each Test Verifies

### test_etl_logic.py (Unit Tests)
- `TestNormalizeTimestamp`: UTC conversion, timezone handling, edge cases
- `TestClassifyLogLevel`: Error classification, case handling, unknown levels
- `TestExtractPartitionKeys`: Date extraction, zero-padding
- `TestValidateRequestId`: UUID format validation
- `TestValidateDurationMs`: Non-negative integer validation
- `TestValidateRecord`: Full record validation (happy path + rejection)
- `TestTransformRecord`: End-to-end transformation correctness

### test_etl_properties.py (Property-Based Tests)
- `TestTimestampNormalizationProperty`: UTC output + idempotency
- `TestLogLevelClassificationProperty`: Determinism + consistency
- `TestPartitionConsistencyProperty`: Date alignment + parseability
- `TestDataPreservationProperty`: No field loss in transform
- `TestIdempotencyProperty`: Same input → same output

### test_stack.py (CDK Assertions)
- `TestS3Buckets`: Count, encryption, public access block
- `TestGlueDatabase`: Name, description
- `TestGlueCrawler`: Count, targets, prefix
- `TestGlueEtlJob`: Count, retry, workers, bookmarks
- `TestIamRoles`: Glue service principal trust
