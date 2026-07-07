"""Main application stack — Glue ETL infrastructure."""
import aws_cdk as cdk
from aws_cdk import (
    Stack,
    aws_glue as glue,
    aws_iam as iam,
    aws_s3 as s3,
)
from constructs import Construct


class AppStack(Stack):
    """Primary infrastructure stack for the log analytics Glue ETL pipeline."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # --- S3 Buckets ---
        raw_bucket = s3.Bucket(
            self,
            "RawLogsBucket",
            bucket_name=cdk.Fn.sub(
                "log-analytics-raw-${AWS::AccountId}-${AWS::Region}"
            ),
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=cdk.RemovalPolicy.RETAIN,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
        )

        processed_bucket = s3.Bucket(
            self,
            "ProcessedLogsBucket",
            bucket_name=cdk.Fn.sub(
                "log-analytics-processed-${AWS::AccountId}-${AWS::Region}"
            ),
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=cdk.RemovalPolicy.RETAIN,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
        )

        scripts_bucket = s3.Bucket(
            self,
            "ScriptsBucket",
            bucket_name=cdk.Fn.sub(
                "log-analytics-scripts-${AWS::AccountId}-${AWS::Region}"
            ),
            encryption=s3.BucketEncryption.S3_MANAGED,
            removal_policy=cdk.RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
        )

        # --- IAM Role for Glue ---
        glue_role = iam.Role(
            self,
            "GlueJobRole",
            assumed_by=iam.ServicePrincipal("glue.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSGlueServiceRole"
                ),
            ],
        )

        raw_bucket.grant_read(glue_role)
        processed_bucket.grant_read_write(glue_role)
        scripts_bucket.grant_read(glue_role)

        # --- Glue Database ---
        glue_database = glue.CfnDatabase(
            self,
            "LogAnalyticsDatabase",
            catalog_id=cdk.Aws.ACCOUNT_ID,
            database_input=glue.CfnDatabase.DatabaseInputProperty(
                name="log_analytics",
                description="Database for log analytics ETL pipeline",
            ),
        )

        # --- Glue ETL Job ---
        glue.CfnJob(
            self,
            "LogTransformJob",
            name="log-analytics-transform",
            role=glue_role.role_arn,
            command=glue.CfnJob.JobCommandProperty(
                name="glueetl",
                python_version="3",
                script_location=f"s3://{scripts_bucket.bucket_name}/etl/transform.py",
            ),
            default_arguments={
                "--job-language": "python",
                "--job-bookmark-option": "job-bookmark-enable",
                "--TempDir": f"s3://{scripts_bucket.bucket_name}/temp/",
                "--source_bucket": raw_bucket.bucket_name,
                "--target_bucket": processed_bucket.bucket_name,
                "--database_name": "log_analytics",
            },
            glue_version="4.0",
            number_of_workers=2,
            worker_type="G.1X",
            max_retries=1,
            timeout=60,
        )

        # --- Glue Crawler ---
        glue.CfnCrawler(
            self,
            "RawLogsCrawler",
            name="log-analytics-raw-crawler",
            role=glue_role.role_arn,
            database_name="log_analytics",
            targets=glue.CfnCrawler.TargetsProperty(
                s3_targets=[
                    glue.CfnCrawler.S3TargetProperty(
                        path=f"s3://{raw_bucket.bucket_name}/",
                    ),
                ],
            ),
            schema_change_policy=glue.CfnCrawler.SchemaChangePolicyProperty(
                update_behavior="UPDATE_IN_DATABASE",
                delete_behavior="LOG",
            ),
        )

        # --- Outputs ---
        cdk.CfnOutput(
            self,
            "RawBucketName",
            value=raw_bucket.bucket_name,
            description="S3 bucket for raw log ingestion",
        )
        cdk.CfnOutput(
            self,
            "ProcessedBucketName",
            value=processed_bucket.bucket_name,
            description="S3 bucket for processed/transformed logs",
        )
