# --- Athena Workgroup ---

resource "aws_athena_workgroup" "main" {
  name = "${var.project_name}-${var.environment}"
  tags = local.mandatory_tags

  configuration {
    result_configuration {
      output_location = "s3://${local.athena_results_bucket_name}/results/"

      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
    enforce_workgroup_configuration = true
    bytes_scanned_cutoff_per_query  = 10737418240 # 10 GB limit for POC
  }
}

# --- Sample Athena Named Queries ---

resource "aws_athena_named_query" "gold_orders_summary" {
  name      = "gold-orders-daily-summary"
  workgroup = aws_athena_workgroup.main.id
  database  = aws_glue_catalog_database.gold.name
  query     = <<-EOQ
    SELECT order_date, 
           COUNT(*) as total_orders, 
           SUM(total_amount) as revenue
    FROM gold_orders
    GROUP BY order_date
    ORDER BY order_date DESC
    LIMIT 30
  EOQ
}

resource "aws_athena_named_query" "iceberg_snapshots" {
  name      = "iceberg-table-snapshots"
  workgroup = aws_athena_workgroup.main.id
  database  = aws_glue_catalog_database.gold.name
  query     = <<-EOQ
    SELECT * FROM "gold_orders$snapshots"
    ORDER BY committed_at DESC
    LIMIT 10
  EOQ
}
