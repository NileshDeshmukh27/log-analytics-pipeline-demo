# Infrastructure Design — log-analytics-pipeline

## CDK Stack: LogAnalyticsStack

**Single stack** containing all pipeline resources (per user choice Q3: A).

### Stack Parameters

| Parameter | Value | Source |
|-----------|-------|--------|
| Stack Name | `LogAnalyticsStack` | CDK-generated |
| Region | Environment-agnostic | `Aws.REGION` |
| Account | Environment-agnostic | `Aws.ACCOUNT_ID` |

---

## Resource Inventory

### S3 Buckets

#### Raw Log Bucket
| Property | Value | Pattern |
|----------|-------|---------|
| Construct | `s3.Bucket` (L2) | — |
| Encryption | `BucketEncryption.S3_MANAGED` | Pattern 2 (SEC-05) |
| Public Access | `BlockPublicAccess.BLOCK_ALL` | Pattern 4 (SEC-02) |
| Enforce SSL | `True` | Pattern 5 (SEC-04) |
| Removal Policy | `DESTROY` | Demo project (non-prod) |
| Auto Delete | `True` | Demo project cleanup |
| Versioning | `False` | Not required (append-only logs) |

#### Processed Log Bucket
| Property | Value | Pattern |
|----------|-------|---------|
| Construct | `s3.Bucket` (L2) | — |
| Encryption | `BucketEncryption.S3_MANAGED` | Pattern 2 (SEC-05) |
| Public Access | `BlockPublicAccess.BLOCK_ALL` | Pattern 4 (SEC-02) |
| Enforce SSL | `True` | Pattern 5 (SEC-04) |
| Removal Policy | `DESTROY` | Demo project (non-prod) |
| Auto Delete | `True` | Demo project cleanup |
| Versioning | `False` | Not required (re-derivable from raw) |

---

### Glue Data Catalog

#### Database
| Property | Value |
|----------|-------|
| Construct | `glue.CfnDatabase` (L1) |
| Database Name | `log_analytics_db` |
| Description | "Log analytics pipeline data catalog" |

---

### IAM Roles

#### Crawler Role
| Property | Value | Pattern |
|----------|-------|---------|
| Construct | `iam.Role` (L2) | Pattern 3 (SEC-02) |
| Assumed By | `glue.amazonaws.com` | — |
| Inline Policy | Custom — see below | Least privilege |

**Crawler Role Permissions:**
```
s3:GetObject — arn:aws:s3:::{raw_bucket}/*
s3:ListBucket — arn:aws:s3:::{raw_bucket}
glue:GetDatabase — log_analytics_db
glue:GetTable, glue:CreateTable, glue:UpdateTable — log_analytics_db/*
logs:CreateLogGroup, logs:CreateLogStream, logs:PutLogEvents — *
```

#### ETL Job Role
| Property | Value | Pattern |
|----------|-------|---------|
| Construct | `iam.Role` (L2) | Pattern 3 (SEC-02) |
| Assumed By | `glue.amazonaws.com` | — |
| Inline Policy | Custom — see below | Least privilege |

**ETL Job Role Permissions:**
```
s3:GetObject, s3:ListBucket — arn:aws:s3:::{raw_bucket}/*
s3:PutObject, s3:GetObject, s3:ListBucket — arn:aws:s3:::{processed_bucket}/*
glue:GetTable, glue:GetDatabase — log_analytics_db/*
logs:CreateLogGroup, logs:CreateLogStream, logs:PutLogEvents — *
```

---

### Glue Crawler

| Property | Value | Pattern |
|----------|-------|---------|
| Construct | `glue.CfnCrawler` (L1) | — |
| Name | CDK-generated | Best practice: no hardcoded names |
| Role | Crawler Role ARN | Pattern 3 |
| Database | `log_analytics_db` | — |
| Targets | `S3Targets: [{Path: raw_bucket/}]` | — |
| Schema Change Policy | `UpdateBehavior: UPDATE_IN_DATABASE` | — |
| Table Prefix | `raw_` | Namespace tables |

---

### Glue ETL Job

| Property | Value | Pattern |
|----------|-------|---------|
| Construct | `glue.CfnJob` (L1) | — |
| Name | CDK-generated | Best practice |
| Role | ETL Job Role ARN | Pattern 3 |
| Command | `glueetl` (PySpark) | — |
| Script Location | `s3://{raw_bucket}/scripts/etl_transform.py` | Uploaded via CDK asset or manual |
| Glue Version | `4.0` | Latest stable |
| Worker Type | `G.1X` | NFR-assessed |
| Number of Workers | `2` | NFR-assessed |
| Max Retries | `2` | Pattern 1 (RES-03) |
| Timeout | `60` (minutes) | Pattern 1 (RES-03) |
| Default Arguments | See below | — |

**ETL Job Default Arguments:**
```python
{
    "--job-language": "python",
    "--job-bookmark-option": "job-bookmark-enable",
    "--enable-metrics": "true",
    "--enable-continuous-cloudwatch-log": "true",
    "--raw_bucket": raw_bucket.bucket_name,
    "--processed_bucket": processed_bucket.bucket_name,
    "--database_name": "log_analytics_db",
}
```

---

## CDK Implementation Pattern

```python
# infra/log_analytics_stack.py (high-level structure)

class LogAnalyticsStack(Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        # 1. S3 Buckets (with security defaults)
        raw_bucket = self._create_secure_bucket("RawLogs")
        processed_bucket = self._create_secure_bucket("ProcessedLogs")
        
        # 2. Glue Database
        database = self._create_glue_database()
        
        # 3. IAM Roles (least privilege, separate)
        crawler_role = self._create_crawler_role(raw_bucket)
        etl_role = self._create_etl_role(raw_bucket, processed_bucket)
        
        # 4. Glue Crawler
        crawler = self._create_crawler(raw_bucket, database, crawler_role)
        
        # 5. Glue ETL Job
        etl_job = self._create_etl_job(raw_bucket, processed_bucket, etl_role)
    
    def _create_secure_bucket(self, id: str) -> s3.Bucket:
        """Create S3 bucket with security defaults (Pattern 2, 4, 5)."""
        ...
    
    def _create_glue_database(self) -> glue.CfnDatabase:
        """Create Glue Data Catalog database."""
        ...
    
    def _create_crawler_role(self, raw_bucket) -> iam.Role:
        """Create least-privilege crawler IAM role (Pattern 3)."""
        ...
    
    def _create_etl_role(self, raw_bucket, processed_bucket) -> iam.Role:
        """Create least-privilege ETL job IAM role (Pattern 3)."""
        ...
    
    def _create_crawler(self, bucket, database, role) -> glue.CfnCrawler:
        """Create Glue Crawler targeting raw bucket."""
        ...
    
    def _create_etl_job(self, raw_bucket, processed_bucket, role) -> glue.CfnJob:
        """Create Glue ETL Job with retry and timeout (Pattern 1)."""
        ...
```

---

## Security Compliance Summary

| SEC Rule | Implementation |
|----------|---------------|
| SEC-02 | Block public access, least-privilege IAM roles |
| SEC-03 | No hardcoded account IDs or secrets in CDK code |
| SEC-04 | enforce_ssl=True on both buckets |
| SEC-05 | S3_MANAGED encryption on both buckets |
| SEC-06 | CloudWatch logging enabled for ETL job |
| SEC-07 | Dependencies pinned in pyproject.toml |

## Resiliency Compliance Summary

| RES Rule | Implementation |
|----------|---------------|
| RES-03 | max_retries=2, timeout=60min on ETL job |
| RES-07 | Raw data never deleted, processed re-derivable |
| RES-08 | Worker type and count configurable |
| RES-09 | No deployment (code-gen only) — N/A |
| RES-10 | Separate buckets, separate IAM roles |
