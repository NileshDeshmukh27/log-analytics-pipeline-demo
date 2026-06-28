# NFR Design Patterns — log-analytics-pipeline

## Pattern 1: Retry with Backoff (RES-03)

### Glue ETL Job Retry
- **Mechanism**: Glue native retry configuration (CDK property)
- **Max Retries**: 2
- **Backoff**: 30-second delay between attempts (Glue-managed)
- **Timeout**: 60 minutes per attempt

```python
# CDK pattern
glue.CfnJob(self, "EtlJob",
    max_retries=2,
    timeout=60,  # minutes
    ...
)
```

### Glue Crawler Retry
- **Mechanism**: Glue native retry (default behavior)
- **Max Retries**: 2 (AWS default for crawlers)

---

## Pattern 2: Encryption at Rest (SEC-05)

### S3 Bucket Encryption
- **Mechanism**: SSE-S3 (server-side encryption with S3-managed keys)
- **Applied to**: Both raw and processed buckets
- **CDK Pattern**: `encryption=s3.BucketEncryption.S3_MANAGED`

### Glue Data Catalog Encryption
- **Mechanism**: AWS-managed encryption (default for Glue Data Catalog)
- **No additional CDK configuration needed**

---

## Pattern 3: Least-Privilege IAM (SEC-02)

### Crawler Role Pattern
```
Permissions:
  - s3:GetObject on raw bucket only
  - s3:ListBucket on raw bucket only
  - glue:GetDatabase, glue:GetTable, glue:CreateTable, glue:UpdateTable
  - logs:CreateLogGroup, logs:CreateLogStream, logs:PutLogEvents
```

### ETL Job Role Pattern
```
Permissions:
  - s3:GetObject, s3:ListBucket on raw bucket
  - s3:PutObject, s3:GetObject, s3:ListBucket on processed bucket
  - glue:GetTable, glue:GetDatabase (read catalog)
  - logs:CreateLogGroup, logs:CreateLogStream, logs:PutLogEvents
```

### Separation of Roles
- Crawler and ETL Job have SEPARATE IAM roles (blast radius limitation — RES-10)
- No shared role with excessive permissions

---

## Pattern 4: Public Access Block (SEC-02)

### S3 Bucket Pattern
- **block_public_access**: `s3.BlockPublicAccess.BLOCK_ALL`
- Applied to both raw and processed buckets
- Prevents accidental public exposure of log data

---

## Pattern 5: HTTPS Enforcement (SEC-04)

### S3 Bucket Policy Pattern
- Add bucket policy that denies requests where `aws:SecureTransport` is `false`
- Ensures all data access occurs over TLS

```python
# CDK pattern
bucket.add_to_resource_policy(iam.PolicyStatement(
    effect=iam.Effect.DENY,
    principals=[iam.AnyPrincipal()],
    actions=["s3:*"],
    resources=[bucket.arn_for_objects("*")],
    conditions={"Bool": {"aws:SecureTransport": "false"}}
))
```

---

## Pattern 6: Safe Error Handling (SEC-08)

### ETL Script Pattern
```python
try:
    # transformation logic
except Exception as e:
    logger.error(f"Transform failed: {type(e).__name__}: {e}")
    # NO: logger.error(traceback.format_exc())
    # NO: logger.error(f"File: {__file__}, Path: {sys.path}")
    raise  # re-raise for Glue retry mechanism
```

- Log error class and message only
- Never log stack traces, file paths, or internal state
- Re-raise to trigger Glue's retry mechanism

---

## Pattern 7: Graceful Degradation (RES-04)

### Record-Level Validation Pattern
```python
def process_partition(records: Iterator[Row]) -> Iterator[Row]:
    valid_count = 0
    skipped_count = 0
    
    for record in records:
        if is_valid(record):
            yield transform(record)
            valid_count += 1
        else:
            skipped_count += 1
    
    logger.info(f"Processed: {valid_count}, Skipped: {skipped_count}")
```

- Invalid records are skipped, not halting
- Counts tracked for observability
- Empty input is a valid scenario (0 records processed)

---

## Pattern 8: Property-Based Testing Strategy (TEST-01 through TEST-05)

### Test Organization
```
tests/
├── test_etl_properties.py    # Hypothesis property tests
├── test_etl_logic.py         # Standard pytest unit tests
└── test_stack.py             # CDK assertion tests
```

### Hypothesis Strategy Design
```python
# Custom strategy for valid log records
@st.composite
def log_records(draw):
    return {
        "timestamp": draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2030, 12, 31)
        ).map(lambda dt: dt.isoformat() + "Z")),
        "log_level": draw(st.sampled_from(["DEBUG", "INFO", "WARN", "ERROR", "FATAL"])),
        "service_name": draw(st.text(min_size=1, max_size=128, alphabet=st.characters(whitelist_categories=('L', 'N')))),
        "message": draw(st.text(min_size=1, max_size=4096)),
        "request_id": draw(st.uuids().map(str) | st.none()),
        "duration_ms": draw(st.integers(min_value=0, max_value=2**31-1) | st.none()),
    }
```

### CI Configuration
```python
# conftest.py
from hypothesis import settings, Phase

settings.register_profile("ci", max_examples=100)
settings.register_profile("dev", max_examples=10)
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "dev"))
```

---

## Pattern 9: Structured Logging (RES-06)

### ETL Job Logging Pattern
```python
import logging
import json

logger = logging.getLogger(__name__)

def log_metrics(job_run_id: str, metrics: dict) -> None:
    """Emit structured log with correlation ID."""
    logger.info(json.dumps({
        "job_run_id": job_run_id,
        "event": "etl_metrics",
        **metrics
    }))
```

- All logs include `job_run_id` as correlation identifier
- Metrics logged as structured JSON for CloudWatch parsing
- No PII or secrets in log output

---

## Pattern 10: Blast Radius Isolation (RES-10)

### Resource Isolation Strategy
| Resource | Isolation Mechanism |
|----------|-------------------|
| S3 Buckets | Separate buckets for raw vs processed |
| IAM Roles | Separate roles for Crawler vs ETL Job |
| Glue Jobs | Independent job with own error handling |
| Data Catalog | Shared database but isolated table definitions |

- ETL job failure cannot corrupt raw data (read-only access)
- Crawler failure cannot affect processed data (separate role)
- Each component can fail independently without cascading
