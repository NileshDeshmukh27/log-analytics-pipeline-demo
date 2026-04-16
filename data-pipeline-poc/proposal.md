## Why

The client needs a modern data pipeline on AWS using native services. The previous approach using Amorphic has been replaced with AWS Glue and native tooling for better control, cost transparency, and alignment with the team's existing AWS skills. This POC validates the end-to-end data pipeline architecture using Glue, Step Functions, Athena, Glue Catalog, and Apache Iceberg — with Circle CI as the CI/CD pipeline and Terraform/CDK for infrastructure.

## What Changes

- AWS Glue ETL jobs for data ingestion and transformation
- Glue Catalog as the central metadata store with Apache Iceberg table format
- Step Functions for pipeline orchestration
- Athena for ad-hoc querying and validation
- S3 as the data lake storage layer (Bronze/Silver/Gold zones)
- Terraform (or CDK) for all infrastructure provisioning
- Circle CI pipeline for CI/CD automation

## Capabilities

### New Capabilities
- `glue-etl`: Glue jobs (PySpark) for ingestion, transformation, and data quality checks
- `glue-catalog-iceberg`: Glue Catalog databases/tables using Apache Iceberg table format
- `step-functions-orchestration`: Step Functions state machine to orchestrate the full pipeline
- `athena-queries`: Athena named queries for validation and analytics
- `terraform-infra`: Terraform modules for all AWS resources (S3, Glue, Step Functions, Athena, IAM)
- `circleci-pipeline`: Circle CI config for linting, testing, and deploying infrastructure + ETL code

### Modified Capabilities
<!-- None — greenfield POC -->

## Impact

- **Infrastructure**: S3 buckets (landing/bronze/silver/gold), Glue jobs, Glue Catalog, Step Functions, Athena workgroup, IAM roles
- **CI/CD**: Circle CI workflows for Terraform plan/apply and Glue job deployment
- **Security**: IAM least-privilege roles, S3 bucket policies, encryption at rest
- **Cost**: Pay-per-use model (Glue DPU-hours, Athena bytes scanned, S3 storage)
