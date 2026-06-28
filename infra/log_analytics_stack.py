"""CDK stack defining the log analytics pipeline infrastructure.

Resources:
- S3 buckets (raw and processed) with encryption and access controls
- Glue Data Catalog database
- Glue Crawler for schema discovery
- Glue ETL Job for log transformation
- IAM roles with least-privilege policies
"""

import aws_cdk as cdk
from aws_cdk import (
    RemovalPolicy,
    Stack,
    aws_glue as glue,
    aws_iam as iam,
    aws_s3 as s3,
)
from constructs import Construct


class LogAnalyticsStack(Stack):
    """Single CDK stack containing all log analytics pipeline resources."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # S3 Buckets
        raw_bucket = self._create_secure_bucket("RawLogsBucket")
        processed_bucket = self._create_secure_bucket("ProcessedLogsBucket")

        # Glue Data Catalog
        database = self._create_glue_database()

        # IAM Roles (separate for blast radius isolation — RES-10)
        crawler_role = self._create_crawler_role(raw_bucket)
        etl_role = self._create_etl_role(raw_bucket, processed_bucket)

        # Glue Crawler
        self._create_crawler(raw_bucket, database, crawler_role)

        # Glue ETL Job
        self._create_etl_job(raw_bucket, processed_bucket, database, etl_role)

    def _create_secure_bucket(self, id: str) -> s3.Bucket:
        """Create an S3 bucket with security defaults.

        Applies:
        - SSE-S3 encryption at rest (SEC-05)
        - Block all public access (SEC-02)
        - Enforce SSL/TLS (SEC-04)
        - DESTROY removal policy (demo project)
        """
        return s3.Bucket(
            self,
            id,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

    def _create_glue_database(self) -> glue.CfnDatabase:
        """Create Glue Data Catalog database for log analytics."""
        return glue.CfnDatabase(
            self,
            "GlueDatabase",
            catalog_id=cdk.Aws.ACCOUNT_ID,
            database_input=glue.CfnDatabase.DatabaseInputProperty(
                name="log_analytics_db",
                description="Log analytics pipeline data catalog",
            ),
        )

    def _create_crawler_role(self, raw_bucket: s3.Bucket) -> iam.Role:
        """Create least-privilege IAM role for Glue Crawler (SEC-02).

        Permissions:
        - Read raw S3 bucket
        - Write to Glue Data Catalog
        - Write CloudWatch Logs
        """
        role = iam.Role(
            self,
            "CrawlerRole",
            assumed_by=iam.ServicePrincipal("glue.amazonaws.com"),
            description="IAM role for Glue Crawler with least-privilege access",
        )

        # S3 read access on raw bucket only
        raw_bucket.grant_read(role)

        # Glue catalog permissions
        role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "glue:GetDatabase",
                    "glue:GetTable",
                    "glue:CreateTable",
                    "glue:UpdateTable",
                    "glue:GetPartition",
                    "glue:BatchCreatePartition",
                ],
                resources=[
                    f"arn:aws:glue:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}:catalog",
                    f"arn:aws:glue:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}:database/log_analytics_db",
                    f"arn:aws:glue:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}:table/log_analytics_db/*",
                ],
            )
        )

        # CloudWatch Logs permissions
        role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=["arn:aws:logs:*:*:*"],
            )
        )

        return role

    def _create_etl_role(
        self, raw_bucket: s3.Bucket, processed_bucket: s3.Bucket
    ) -> iam.Role:
        """Create least-privilege IAM role for Glue ETL Job (SEC-02).

        Permissions:
        - Read raw S3 bucket
        - Read/write processed S3 bucket
        - Read Glue Data Catalog
        - Write CloudWatch Logs
        """
        role = iam.Role(
            self,
            "EtlJobRole",
            assumed_by=iam.ServicePrincipal("glue.amazonaws.com"),
            description="IAM role for Glue ETL Job with least-privilege access",
        )

        # S3 permissions
        raw_bucket.grant_read(role)
        processed_bucket.grant_read_write(role)

        # Glue catalog read permissions
        role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "glue:GetDatabase",
                    "glue:GetTable",
                    "glue:GetPartition",
                ],
                resources=[
                    f"arn:aws:glue:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}:catalog",
                    f"arn:aws:glue:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}:database/log_analytics_db",
                    f"arn:aws:glue:{cdk.Aws.REGION}:{cdk.Aws.ACCOUNT_ID}:table/log_analytics_db/*",
                ],
            )
        )

        # CloudWatch Logs permissions
        role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=["arn:aws:logs:*:*:*"],
            )
        )

        return role

    def _create_crawler(
        self,
        raw_bucket: s3.Bucket,
        database: glue.CfnDatabase,
        role: iam.Role,
    ) -> glue.CfnCrawler:
        """Create Glue Crawler targeting the raw S3 bucket."""
        return glue.CfnCrawler(
            self,
            "RawLogsCrawler",
            role=role.role_arn,
            database_name="log_analytics_db",
            targets=glue.CfnCrawler.TargetsProperty(
                s3_targets=[
                    glue.CfnCrawler.S3TargetProperty(
                        path=f"s3://{raw_bucket.bucket_name}/",
                    )
                ]
            ),
            table_prefix="raw_",
            schema_change_policy=glue.CfnCrawler.SchemaChangePolicyProperty(
                update_behavior="UPDATE_IN_DATABASE",
                delete_behavior="LOG",
            ),
        )

    def _create_etl_job(
        self,
        raw_bucket: s3.Bucket,
        processed_bucket: s3.Bucket,
        database: glue.CfnDatabase,
        role: iam.Role,
    ) -> glue.CfnJob:
        """Create Glue ETL Job with retry and timeout configuration (RES-03).

        Configuration:
        - PySpark runtime (Glue 4.0)
        - G.1X worker type, 2 workers
        - Max 2 retries with 60-minute timeout
        - Job bookmarks enabled for incremental processing
        """
        return glue.CfnJob(
            self,
            "EtlTransformJob",
            role=role.role_arn,
            command=glue.CfnJob.JobCommandProperty(
                name="glueetl",
                python_version="3",
                script_location=f"s3://{raw_bucket.bucket_name}/scripts/etl_transform.py",
            ),
            glue_version="4.0",
            worker_type="G.1X",
            number_of_workers=2,
            max_retries=2,
            timeout=60,
            default_arguments={
                "--job-language": "python",
                "--job-bookmark-option": "job-bookmark-enable",
                "--enable-metrics": "true",
                "--enable-continuous-cloudwatch-log": "true",
                "--raw_bucket": raw_bucket.bucket_name,
                "--processed_bucket": processed_bucket.bucket_name,
                "--database_name": "log_analytics_db",
            },
        )
