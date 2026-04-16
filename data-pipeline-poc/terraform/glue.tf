# --- Glue Catalog Databases ---

resource "aws_glue_catalog_database" "bronze" {
  name = "${replace(var.project_name, "-", "_")}_bronze_${var.environment}"
}

resource "aws_glue_catalog_database" "silver" {
  name = "${replace(var.project_name, "-", "_")}_silver_${var.environment}"
}

resource "aws_glue_catalog_database" "gold" {
  name = "${replace(var.project_name, "-", "_")}_gold_${var.environment}"
}

# --- Glue Jobs ---

resource "aws_glue_job" "bronze_ingestion" {
  name     = "${var.project_name}-bronze-ingestion-${var.environment}"
  role_arn = aws_iam_role.glue_role.arn
  tags     = local.mandatory_tags

  command {
    name            = "glueetl"
    script_location = "s3://${local.scripts_bucket_name}/glue-scripts/bronze_ingestion.py"
    python_version  = "3"
  }

  glue_version      = "4.0"
  number_of_workers = var.glue_worker_count
  worker_type       = "G.1X"

  default_arguments = {
    "--job-language"                     = "python"
    "--enable-glue-datacatalog"          = "true"
    "--datalake-formats"                 = "iceberg"
    "--conf"                             = "spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://${local.data_lake_bucket_names["bronze"]}/ --conf spark.sql.catalog.glue_catalog.catalog-impl=org.apache.iceberg.aws.glue.GlueCatalog --conf spark.sql.catalog.glue_catalog.io-impl=org.apache.iceberg.aws.s3.S3FileIO"
    "--SOURCE_BUCKET"                    = local.data_lake_bucket_names["landing"]
    "--TARGET_BUCKET"                    = local.data_lake_bucket_names["bronze"]
    "--TARGET_DATABASE"                  = aws_glue_catalog_database.bronze.name
    "--TempDir"                          = "s3://${local.scripts_bucket_name}/glue-temp/"
    "--enable-continuous-cloudwatch-log"  = "true"
  }
}

resource "aws_glue_job" "silver_transform" {
  name     = "${var.project_name}-silver-transform-${var.environment}"
  role_arn = aws_iam_role.glue_role.arn
  tags     = local.mandatory_tags

  command {
    name            = "glueetl"
    script_location = "s3://${local.scripts_bucket_name}/glue-scripts/silver_transform.py"
    python_version  = "3"
  }

  glue_version      = "4.0"
  number_of_workers = var.glue_worker_count
  worker_type       = "G.1X"

  default_arguments = {
    "--job-language"                     = "python"
    "--enable-glue-datacatalog"          = "true"
    "--datalake-formats"                 = "iceberg"
    "--conf"                             = "spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://${local.data_lake_bucket_names["silver"]}/ --conf spark.sql.catalog.glue_catalog.catalog-impl=org.apache.iceberg.aws.glue.GlueCatalog --conf spark.sql.catalog.glue_catalog.io-impl=org.apache.iceberg.aws.s3.S3FileIO"
    "--SOURCE_DATABASE"                  = aws_glue_catalog_database.bronze.name
    "--TARGET_BUCKET"                    = local.data_lake_bucket_names["silver"]
    "--TARGET_DATABASE"                  = aws_glue_catalog_database.silver.name
    "--TempDir"                          = "s3://${local.scripts_bucket_name}/glue-temp/"
    "--enable-continuous-cloudwatch-log"  = "true"
  }
}

resource "aws_glue_job" "gold_aggregate" {
  name     = "${var.project_name}-gold-aggregate-${var.environment}"
  role_arn = aws_iam_role.glue_role.arn
  tags     = local.mandatory_tags

  command {
    name            = "glueetl"
    script_location = "s3://${local.scripts_bucket_name}/glue-scripts/gold_aggregate.py"
    python_version  = "3"
  }

  glue_version      = "4.0"
  number_of_workers = var.glue_worker_count
  worker_type       = "G.1X"

  default_arguments = {
    "--job-language"                     = "python"
    "--enable-glue-datacatalog"          = "true"
    "--datalake-formats"                 = "iceberg"
    "--conf"                             = "spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.warehouse=s3://${local.data_lake_bucket_names["gold"]}/ --conf spark.sql.catalog.glue_catalog.catalog-impl=org.apache.iceberg.aws.glue.GlueCatalog --conf spark.sql.catalog.glue_catalog.io-impl=org.apache.iceberg.aws.s3.S3FileIO"
    "--SOURCE_DATABASE"                  = aws_glue_catalog_database.silver.name
    "--TARGET_BUCKET"                    = local.data_lake_bucket_names["gold"]
    "--TARGET_DATABASE"                  = aws_glue_catalog_database.gold.name
    "--TempDir"                          = "s3://${local.scripts_bucket_name}/glue-temp/"
    "--enable-continuous-cloudwatch-log"  = "true"
  }
}
