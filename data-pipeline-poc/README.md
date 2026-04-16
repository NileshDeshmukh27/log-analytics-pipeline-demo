# Data Pipeline POC — AWS Native + Circle CI

End-to-end data pipeline using AWS Glue, Step Functions, Athena, Glue Catalog with Apache Iceberg. Infrastructure managed by Terraform, CI/CD via Circle CI.

## Architecture

```
Source Data (CSV) → S3 Landing → Glue (Bronze) → Glue (Silver) → Glue (Gold) → Athena
                                    ↑               ↑               ↑
                                 Iceberg          Iceberg         Iceberg
                                    └───── Glue Catalog (Metastore) ─────┘
```

Orchestrated by Step Functions. Deployed via Circle CI + Terraform.

## Project Structure

```
data-pipeline-poc/
├── .circleci/config.yml        # Circle CI pipeline
├── terraform/                  # All infrastructure as code
│   ├── main.tf                 # Provider + backend config
│   ├── variables.tf            # Input variables
│   ├── s3.tf                   # S3 buckets (landing/bronze/silver/gold)
│   ├── iam.tf                  # IAM roles for Glue + Step Functions
│   ├── glue.tf                 # Glue Catalog DBs + Glue jobs
│   ├── step_functions.tf       # Step Functions state machine + SNS
│   ├── athena.tf               # Athena workgroup + named queries
│   └── outputs.tf              # Useful outputs
├── glue/                       # PySpark ETL scripts
│   ├── bronze_ingestion.py     # Raw → Bronze (format conversion)
│   ├── silver_transform.py     # Bronze → Silver (clean/dedupe)
│   └── gold_aggregate.py       # Silver → Gold (business aggregations)
├── sample-data/
│   └── orders.csv              # Synthetic test data
├── proposal.md                 # Business case and capabilities
└── design.md                   # Architecture decisions and diagrams
```

## Medallion Architecture

| Zone   | Purpose                        | Format  |
|--------|--------------------------------|---------|
| Landing| Raw files as uploaded          | CSV/JSON|
| Bronze | Raw data as Iceberg table      | Iceberg |
| Silver | Cleaned, deduped, typed        | Iceberg |
| Gold   | Business aggregations          | Iceberg |

## Prerequisites

- AWS account with appropriate permissions
- Terraform >= 1.5
- Circle CI account (trial) connected to your repo
- AWS credentials configured in Circle CI (env vars: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`)

## Quick Start (Local)

```bash
# 1. Init and plan Terraform
cd terraform
terraform init
terraform plan -var="environment=dev"

# 2. Apply infrastructure
terraform apply -var="environment=dev"

# 3. Upload sample data to landing bucket
aws s3 cp ../sample-data/orders.csv s3://$(terraform output -raw s3_buckets | jq -r '.landing')/orders/

# 4. Trigger the pipeline
aws stepfunctions start-execution \
  --state-machine-arn $(terraform output -raw step_function_arn)
```

## Circle CI Pipeline

| Job                  | Trigger       | What it does                          |
|----------------------|---------------|---------------------------------------|
| terraform-validate   | All branches  | fmt check + validate                  |
| terraform-plan       | PR branches   | Plan and show diff                    |
| terraform-apply      | main only     | Apply infrastructure changes          |
| deploy-glue-scripts  | main only     | Sync Glue scripts to S3               |
| integration-test     | main only     | Upload data + trigger + verify pipeline|

## Team Discussion Points

1. **Terraform vs CDK** — This POC uses Terraform. If the team prefers CDK, the same resources can be ported. Discuss and decide.
2. **Data sources** — POC uses synthetic CSV. What are the real source systems? (S3 drops, JDBC, API?)
3. **Scheduling** — Step Functions can be triggered by EventBridge on a cron. What's the cadence?
4. **Monitoring** — CloudWatch dashboards for Glue job metrics. Worth adding to POC?
5. **Circle CI OIDC** — Prefer OIDC federation over static IAM keys for Circle CI → AWS auth.
