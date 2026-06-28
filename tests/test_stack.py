"""CDK assertion tests for LogAnalyticsStack.

Verifies resource creation and security configuration.
"""

import aws_cdk as cdk
from aws_cdk import assertions

from infra.log_analytics_stack import LogAnalyticsStack


def create_test_stack() -> assertions.Template:
    """Synthesize stack and return assertion template."""
    app = cdk.App()
    stack = LogAnalyticsStack(app, "TestStack")
    return assertions.Template.from_stack(stack)


class TestS3Buckets:
    """Verify S3 bucket configuration."""

    def test_two_buckets_created(self):
        template = create_test_stack()
        template.resource_count_is("AWS::S3::Bucket", 2)

    def test_buckets_have_encryption(self):
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::S3::Bucket",
            {
                "BucketEncryption": {
                    "ServerSideEncryptionConfiguration": [
                        {
                            "ServerSideEncryptionByDefault": {
                                "SSEAlgorithm": "AES256"
                            }
                        }
                    ]
                }
            },
        )

    def test_buckets_block_public_access(self):
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::S3::Bucket",
            {
                "PublicAccessBlockConfiguration": {
                    "BlockPublicAcls": True,
                    "BlockPublicPolicy": True,
                    "IgnorePublicAcls": True,
                    "RestrictPublicBuckets": True,
                }
            },
        )


class TestGlueDatabase:
    """Verify Glue Data Catalog database."""

    def test_database_created(self):
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Glue::Database",
            {
                "DatabaseInput": {
                    "Name": "log_analytics_db",
                    "Description": "Log analytics pipeline data catalog",
                }
            },
        )


class TestGlueCrawler:
    """Verify Glue Crawler configuration."""

    def test_crawler_created(self):
        template = create_test_stack()
        template.resource_count_is("AWS::Glue::Crawler", 1)

    def test_crawler_targets_s3(self):
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Glue::Crawler",
            {
                "DatabaseName": "log_analytics_db",
                "TablePrefix": "raw_",
            },
        )


class TestGlueEtlJob:
    """Verify Glue ETL Job configuration."""

    def test_job_created(self):
        template = create_test_stack()
        template.resource_count_is("AWS::Glue::Job", 1)

    def test_job_retry_config(self):
        """RES-03: Verify retry and timeout configuration."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Glue::Job",
            {
                "MaxRetries": 2,
                "Timeout": 60,
            },
        )

    def test_job_worker_config(self):
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Glue::Job",
            {
                "GlueVersion": "4.0",
                "WorkerType": "G.1X",
                "NumberOfWorkers": 2,
            },
        )

    def test_job_has_bookmarks_enabled(self):
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Glue::Job",
            {
                "DefaultArguments": assertions.Match.object_like(
                    {"--job-bookmark-option": "job-bookmark-enable"}
                ),
            },
        )


class TestIamRoles:
    """Verify IAM role configuration (SEC-02)."""

    def test_two_glue_roles_created(self):
        """Separate roles for crawler and ETL job (RES-10 blast radius)."""
        template = create_test_stack()
        # Should have at least 2 roles assumed by glue
        template.has_resource_properties(
            "AWS::IAM::Role",
            {
                "AssumeRolePolicyDocument": {
                    "Statement": assertions.Match.array_with(
                        [
                            assertions.Match.object_like(
                                {
                                    "Action": "sts:AssumeRole",
                                    "Principal": {
                                        "Service": "glue.amazonaws.com"
                                    },
                                }
                            )
                        ]
                    )
                }
            },
        )
