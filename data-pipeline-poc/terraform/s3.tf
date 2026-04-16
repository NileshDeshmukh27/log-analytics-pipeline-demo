# --- S3 Buckets via CloudFormation (SCP requires tags at creation time) ---
# S3 CreateBucket API doesn't support inline tags, so we use CFN stacks
# which send tags atomically with resource creation.

locals {
  s3_zones = ["landing", "bronze", "silver", "gold"]

  cfn_tags = [
    { Key = "project", Value = var.tag_project },
    { Key = "owner", Value = var.tag_owner },
    { Key = "env", Value = var.tag_env },
    { Key = "client", Value = var.tag_client },
    { Key = "retain", Value = var.tag_retain }
  ]
}

# Data lake buckets (landing, bronze, silver, gold)
resource "aws_cloudformation_stack" "data_lake" {
  for_each = toset(local.s3_zones)
  name     = "${var.project_name}-${each.key}-${var.environment}-stack"

  template_body = jsonencode({
    AWSTemplateFormatVersion = "2010-09-09"
    Resources = {
      S3Bucket = {
        Type = "AWS::S3::Bucket"
        Properties = {
          BucketName = "${var.project_name}-${each.key}-${var.environment}-${data.aws_caller_identity.current.account_id}"
          Tags       = local.cfn_tags
          PublicAccessBlockConfiguration = {
            BlockPublicAcls       = true
            BlockPublicPolicy     = true
            IgnorePublicAcls      = true
            RestrictPublicBuckets = true
          }
          VersioningConfiguration = {
            Status = "Enabled"
          }
          BucketEncryption = {
            ServerSideEncryptionConfiguration = [{
              ServerSideEncryptionByDefault = {
                SSEAlgorithm = "AES256"
              }
            }]
          }
        }
      }
    }
    Outputs = {
      BucketName = { Value = { Ref = "S3Bucket" } }
      BucketArn  = { Value = { "Fn::GetAtt" = ["S3Bucket", "Arn"] } }
    }
  })

  tags = local.mandatory_tags
}

# Scripts bucket
resource "aws_cloudformation_stack" "scripts" {
  name = "${var.project_name}-scripts-${var.environment}-stack"

  template_body = jsonencode({
    AWSTemplateFormatVersion = "2010-09-09"
    Resources = {
      S3Bucket = {
        Type = "AWS::S3::Bucket"
        Properties = {
          BucketName = "${var.project_name}-scripts-${var.environment}-${data.aws_caller_identity.current.account_id}"
          Tags       = local.cfn_tags
          PublicAccessBlockConfiguration = {
            BlockPublicAcls       = true
            BlockPublicPolicy     = true
            IgnorePublicAcls      = true
            RestrictPublicBuckets = true
          }
          BucketEncryption = {
            ServerSideEncryptionConfiguration = [{
              ServerSideEncryptionByDefault = {
                SSEAlgorithm = "AES256"
              }
            }]
          }
        }
      }
    }
    Outputs = {
      BucketName = { Value = { Ref = "S3Bucket" } }
      BucketArn  = { Value = { "Fn::GetAtt" = ["S3Bucket", "Arn"] } }
    }
  })

  tags = local.mandatory_tags
}

# Athena results bucket
resource "aws_cloudformation_stack" "athena_results" {
  name = "${var.project_name}-athena-results-${var.environment}-stack"

  template_body = jsonencode({
    AWSTemplateFormatVersion = "2010-09-09"
    Resources = {
      S3Bucket = {
        Type = "AWS::S3::Bucket"
        Properties = {
          BucketName = "${var.project_name}-athena-results-${var.environment}-${data.aws_caller_identity.current.account_id}"
          Tags       = local.cfn_tags
          PublicAccessBlockConfiguration = {
            BlockPublicAcls       = true
            BlockPublicPolicy     = true
            IgnorePublicAcls      = true
            RestrictPublicBuckets = true
          }
          BucketEncryption = {
            ServerSideEncryptionConfiguration = [{
              ServerSideEncryptionByDefault = {
                SSEAlgorithm = "AES256"
              }
            }]
          }
        }
      }
    }
    Outputs = {
      BucketName = { Value = { Ref = "S3Bucket" } }
      BucketArn  = { Value = { "Fn::GetAtt" = ["S3Bucket", "Arn"] } }
    }
  })

  tags = local.mandatory_tags
}

# --- Locals to extract bucket names/ARNs from CFN outputs ---

locals {
  data_lake_bucket_names = {
    for zone in local.s3_zones :
    zone => aws_cloudformation_stack.data_lake[zone].outputs["BucketName"]
  }
  data_lake_bucket_arns = {
    for zone in local.s3_zones :
    zone => aws_cloudformation_stack.data_lake[zone].outputs["BucketArn"]
  }
  scripts_bucket_name        = aws_cloudformation_stack.scripts.outputs["BucketName"]
  scripts_bucket_arn         = aws_cloudformation_stack.scripts.outputs["BucketArn"]
  athena_results_bucket_name = aws_cloudformation_stack.athena_results.outputs["BucketName"]
}

# Upload Glue scripts to S3 (s3_object supports tags natively)
resource "aws_s3_object" "glue_scripts" {
  for_each = fileset("${path.module}/../glue/", "*.py")
  bucket   = local.scripts_bucket_name
  key      = "glue-scripts/${each.value}"
  source   = "${path.module}/../glue/${each.value}"
  etag     = filemd5("${path.module}/../glue/${each.value}")
  tags     = local.mandatory_tags
}

data "aws_caller_identity" "current" {}
