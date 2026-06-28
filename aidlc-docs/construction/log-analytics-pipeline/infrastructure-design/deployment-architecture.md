# Deployment Architecture — log-analytics-pipeline

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           AWS Account                                     │
│                                                                           │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                    LogAnalyticsStack (CDK)                         │   │
│  │                                                                    │   │
│  │   ┌─────────────┐                     ┌─────────────┐            │   │
│  │   │  Raw Logs    │                     │  Processed   │            │   │
│  │   │  S3 Bucket   │────────────────────▶│  S3 Bucket   │            │   │
│  │   │ (SSE-S3,     │    Glue ETL Job     │ (SSE-S3,     │            │   │
│  │   │  no public)  │    (PySpark)        │  no public)  │            │   │
│  │   └──────┬───────┘                     └──────────────┘            │   │
│  │          │                                                          │   │
│  │          │ Glue Crawler                                             │   │
│  │          ▼                                                          │   │
│  │   ┌──────────────────────────────────────────────────┐            │   │
│  │   │              Glue Data Catalog                     │            │   │
│  │   │                                                    │            │   │
│  │   │   Database: log_analytics_db                       │            │   │
│  │   │   ├── Table: raw_logs (JSON)                       │            │   │
│  │   │   └── Table: processed_logs (Parquet)              │            │   │
│  │   └──────────────────────────────────────────────────┘            │   │
│  │                                                                    │   │
│  │   ┌────────────┐    ┌────────────┐                                │   │
│  │   │ Crawler     │    │ ETL Job    │                                │   │
│  │   │ IAM Role    │    │ IAM Role   │                                │   │
│  │   │ (read raw)  │    │ (read raw, │                                │   │
│  │   │             │    │  write proc)│                                │   │
│  │   └────────────┘    └────────────┘                                │   │
│  │                                                                    │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                           │
│   CloudWatch Logs ◄──── ETL Job Metrics & Logs                           │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow

```
1. Raw JSON logs → S3 Raw Bucket (ingestion)
         │
2. Glue Crawler → discovers schema → populates Data Catalog (raw_logs table)
         │
3. Glue ETL Job → reads raw → validates → transforms → writes Parquet
         │
4. Processed Parquet → S3 Processed Bucket (partitioned by year/month/day)
         │
5. [Future] Athena queries against processed_logs table
```

---

## CDK App Entry Point

```python
# infra/app.py
import aws_cdk as cdk
from log_analytics_stack import LogAnalyticsStack

app = cdk.App()
LogAnalyticsStack(app, "LogAnalyticsStack")
app.synth()
```

---

## CDK Configuration

```json
// cdk.json
{
  "app": "python infra/app.py",
  "context": {
    "@aws-cdk/aws-s3:serverAccessLogsUseBucketPolicy": true,
    "@aws-cdk/core:stackRelativeExports": true
  }
}
```

---

## File Layout (Final)

```
kiro-demo-10062026/
├── infra/
│   ├── __init__.py
│   ├── app.py                   # CDK app entry point
│   └── log_analytics_stack.py   # Stack definition
├── glue_scripts/
│   ├── __init__.py
│   └── etl_transform.py        # PySpark ETL script
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Hypothesis profiles
│   ├── test_stack.py            # CDK assertions
│   ├── test_etl_logic.py       # Unit tests
│   └── test_etl_properties.py  # Property-based tests
├── pyproject.toml               # Dependencies (pinned)
├── cdk.json                     # CDK config
├── .gitignore                   # Ignore patterns
└── README.md                    # Project documentation
```

---

## Deployment Notes (for reference — NOT deployed in this demo)

| Step | Command | Purpose |
|------|---------|---------|
| 1 | `python -m venv .venv && source .venv/bin/activate` | Create virtual environment |
| 2 | `pip install -e ".[dev]"` | Install dependencies |
| 3 | `cdk synth` | Generate CloudFormation template |
| 4 | `pytest` | Run all tests |
| 5 | `cdk deploy` | Deploy to AWS (NOT done in this demo) |

---

## Cost Estimate (if deployed)

| Resource | Cost Model | Est. Monthly (demo scale) |
|----------|-----------|---------------------------|
| S3 (both buckets) | Storage + requests | < $1 |
| Glue Crawler | Per run (DPU-hours) | < $1 |
| Glue ETL Job | Per run (DPU-hours) | < $5 |
| Glue Data Catalog | Per table/partition stored | Free tier |
| CloudWatch Logs | Per GB ingested | < $1 |
| **Total** | | **< $8/month** |
