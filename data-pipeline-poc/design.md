## Context

Client has pivoted from Amorphic to AWS native tooling for the data pipeline. This is a greenfield POC to demonstrate an end-to-end data pipeline using Glue, Step Functions, Athena, Glue Catalog with Apache Iceberg, and Circle CI for CI/CD. Infrastructure will be managed via Terraform.

## Goals / Non-Goals

**Goals:**
- Demonstrate end-to-end data pipeline: Ingest → Transform → Serve
- Use Medallion architecture (Bronze → Silver → Gold) on S3
- Apache Iceberg table format via Glue Catalog for ACID transactions and time travel
- Step Functions to orchestrate Glue jobs with error handling and retries
- Athena for querying Iceberg tables in the Gold zone
- Terraform for reproducible infrastructure
- Circle CI for automated deployment

**Non-Goals:**
- Production-grade data governance or lineage tooling
- Real-time/streaming ingestion (batch only for POC)
- Multi-account or multi-region setup
- Data masking or PII handling (POC uses synthetic data)
- Cost optimization tuning (right-sizing Glue DPUs, etc.)

## Decisions

### 1. Terraform over CDK for infrastructure
Terraform is the primary IaC tool. CDK is an option if the team prefers, but Terraform gives us cloud-agnostic patterns and a mature state management story.

**Rationale**: Broader team familiarity, strong AWS provider, easy Circle CI integration.

**Alternative considered**: AWS CDK — tighter AWS integration but adds a build step and TypeScript/Python dependency.

### 2. Medallion architecture (Bronze/Silver/Gold) on S3
Three S3 prefixes (or buckets) representing data maturity levels:
- **Bronze**: Raw ingested data, as-is from source
- **Silver**: Cleaned, deduplicated, schema-enforced
- **Gold**: Aggregated, business-ready datasets

**Rationale**: Industry-standard pattern, clear data lineage, easy to reason about.

### 3. Apache Iceberg via Glue Catalog
Use Iceberg as the table format for Silver and Gold zones. Glue Catalog serves as the Hive-compatible metastore.

**Rationale**: Iceberg gives us ACID transactions, schema evolution, time travel, and partition evolution — all critical for a production-grade lakehouse. Glue Catalog is the native AWS metastore with zero infrastructure to manage.

### 4. Step Functions for orchestration
A single Step Functions state machine orchestrates the pipeline: Bronze ingestion → Silver transformation → Gold aggregation, with error handling and SNS notifications.

**Rationale**: Serverless, visual workflow, native Glue integration, built-in retry/catch. No Airflow or MWAA overhead for a POC.

**Alternative considered**: MWAA (Managed Airflow) — more powerful but overkill for a POC and adds cost.

### 5. Circle CI for CI/CD
Circle CI workflows handle:
- Terraform fmt/validate/plan on PR
- Terraform apply on merge to main
- Glue job script upload to S3 on merge
- Integration test trigger post-deploy

**Rationale**: Client requirement. Circle CI has good Terraform orbs and AWS integration.

### 6. Synthetic sample data for POC
Use a CSV/JSON sample dataset (e.g., e-commerce orders) to demonstrate the pipeline end-to-end.

**Rationale**: No dependency on real data sources. Easy to validate transformations.

## Architecture

```
                         ┌─────────────────────────────────────────────────┐
                         │              Circle CI Pipeline                 │
                         │  ┌───────────┐  ┌───────────┐  ┌────────────┐  │
                         │  │ TF Lint/  │→│ TF Plan/  │→│ Deploy ETL │  │
                         │  │ Validate  │  │ Apply     │  │ Scripts    │  │
                         │  └───────────┘  └───────────┘  └────────────┘  │
                         └─────────────────────────────────────────────────┘
                                              │
                                              ▼
┌──────────┐   upload    ┌──────────────────────────────────────────────────────────┐
│  Source   │───────────▶│                    AWS Account                           │
│  Data    │             │                                                          │
│ (CSV/JSON)│            │  ┌─────────┐    ┌─────────────────────────────────────┐  │
└──────────┘             │  │   S3    │    │        Step Functions               │  │
                         │  │ Landing │───▶│  ┌─────────┐ ┌─────────┐ ┌───────┐ │  │
                         │  └─────────┘    │  │ Bronze  │→│ Silver  │→│ Gold  │ │  │
                         │                 │  │ Glue Job│ │ Glue Job│ │Glue Job│ │  │
                         │                 │  └─────────┘ └─────────┘ └───────┘ │  │
                         │                 └──────────┬──────────────────────────┘  │
                         │                            │                             │
                         │                            ▼                             │
                         │  ┌──────────────────────────────────────────────────┐    │
                         │  │              Glue Catalog (Iceberg)              │    │
                         │  │  ┌──────────┐  ┌──────────┐  ┌──────────┐       │    │
                         │  │  │ bronze_db│  │silver_db │  │ gold_db  │       │    │
                         │  └──────────────────────────────────────────────────┘    │
                         │                            │                             │
                         │                            ▼                             │
                         │                 ┌──────────────────┐                     │
                         │                 │     Athena        │                     │
                         │                 │  (Query Iceberg)  │                     │
                         │                 └──────────────────┘                     │
                         │                                                          │
                         │  S3 Buckets:                                             │
                         │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
                         │  │ landing  │ │  bronze  │ │  silver  │ │   gold   │   │
                         │  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │
                         └──────────────────────────────────────────────────────────┘
```

## Data Flow

1. **Ingest (Bronze)**: Source CSV/JSON lands in S3 `landing/` → Glue job reads raw data, writes to Bronze zone as Iceberg table (no transformations, just format conversion + partitioning)
2. **Transform (Silver)**: Glue job reads Bronze Iceberg table → cleans nulls, deduplicates, enforces schema → writes to Silver Iceberg table
3. **Aggregate (Gold)**: Glue job reads Silver → applies business aggregations (e.g., daily order totals) → writes to Gold Iceberg table
4. **Query**: Athena queries Gold Iceberg tables for validation and analytics

## Risks / Trade-offs

- [Iceberg + Glue compatibility] → Use Glue 4.0+ which has native Iceberg support
- [Circle CI AWS auth] → Use OIDC federation or IAM user with scoped permissions
- [Glue cold start] → First job run may be slow; acceptable for POC
- [Cost] → Glue DPU-hours can add up; use minimal workers (2 DPU) for POC
