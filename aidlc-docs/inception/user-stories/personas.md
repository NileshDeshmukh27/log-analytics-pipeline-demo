# User Personas

## Persona 1: Data Engineer (Primary)

| Attribute | Description |
|-----------|-------------|
| **Name** | Alex — Senior Data Engineer |
| **Role** | Builds and maintains data pipelines |
| **Goals** | Process raw logs efficiently, ensure data quality, make data queryable |
| **Pain Points** | Manual schema management, unpartitioned data slowing queries, inconsistent log formats |
| **Technical Skills** | Python, PySpark, AWS Glue, S3, SQL |
| **Motivation** | Reliable, automated pipelines that transform raw data into analytics-ready formats |

**Relevant Stories**: STORY-01 (Log Ingestion), STORY-02 (ETL Transformation), STORY-03 (Data Catalog)

---

## Persona 2: Platform Engineer (Secondary)

| Attribute | Description |
|-----------|-------------|
| **Name** | Jordan — Cloud Platform Engineer |
| **Role** | Defines and maintains infrastructure as code |
| **Goals** | Secure, reproducible infrastructure; least-privilege IAM; encryption everywhere |
| **Pain Points** | Manual resource provisioning, permission sprawl, undocumented infrastructure |
| **Technical Skills** | AWS CDK, CloudFormation, IAM, Python |
| **Motivation** | Fully codified infrastructure that is secure by default and easy to audit |

**Relevant Stories**: STORY-04 (Infrastructure as Code) — also involved in security aspects of all stories
