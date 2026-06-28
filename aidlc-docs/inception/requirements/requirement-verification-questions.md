# Requirements Clarification Questions

Please answer the following questions to help define the demo project scope. Fill in the letter choice after each `[Answer]:` tag.

---

## Question 1
What kind of data pipeline scenario would you like the demo to model?

A) Log analytics pipeline — Ingest raw logs from S3, transform with Glue, query with Athena
B) Sales/order data pipeline — Process order CSV/JSON files, enrich and aggregate, make queryable
C) IoT sensor data pipeline — Ingest sensor readings, cleanse and aggregate time-series data
D) Generic ETL demo — Simple extract-transform-load with sample data (minimal domain context)
E) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
Which AWS services should the demo exercise? (This determines which power features get tested)

A) Full stack: S3 + Glue Crawler + Glue ETL Job + Athena queries + CDK infrastructure
B) Glue-focused: S3 + Glue Crawler + Glue ETL Job + CDK infrastructure (skip Athena)
C) Athena-focused: S3 + Glue Data Catalog + Athena queries + CDK infrastructure (skip Glue ETL)
D) All of the above plus EMR Serverless for Spark processing
E) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 3
What level of CDK infrastructure code would you like generated?

A) Single CDK stack with all resources (simple, everything in one file)
B) Multiple CDK stacks organized by concern (data lake stack, ETL stack, analytics stack)
C) CDK app with shared constructs/library patterns (demonstrates reusable L3 constructs)
D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 4
Should the project include sample data files for testing the pipeline locally?

A) Yes — generate sample CSV/JSON data files that the pipeline would process
B) No — just generate the infrastructure and ETL code, I'll provide my own data
C) Yes — and also include a script to generate synthetic test data
D) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 5
What's the desired project structure?

A) Flat — all Python code in a single directory with CDK app
B) Organized — separate directories for CDK infra, Glue scripts, Athena queries, and sample data
C) Monorepo style — separate packages for infra and application code with shared utilities
D) Other (please describe after [Answer]: tag below)

[Answer]: B
