output "s3_buckets" {
  description = "Data lake S3 bucket names"
  value       = local.data_lake_bucket_names
}

output "scripts_bucket" {
  description = "Scripts S3 bucket name"
  value       = local.scripts_bucket_name
}

output "glue_jobs" {
  description = "Glue job names"
  value = {
    bronze = aws_glue_job.bronze_ingestion.name
    silver = aws_glue_job.silver_transform.name
    gold   = aws_glue_job.gold_aggregate.name
  }
}

output "step_function_arn" {
  description = "Step Functions state machine ARN"
  value       = aws_sfn_state_machine.data_pipeline.arn
}

output "athena_workgroup" {
  description = "Athena workgroup name"
  value       = aws_athena_workgroup.main.name
}

output "glue_databases" {
  description = "Glue Catalog database names"
  value = {
    bronze = aws_glue_catalog_database.bronze.name
    silver = aws_glue_catalog_database.silver.name
    gold   = aws_glue_catalog_database.gold.name
  }
}
