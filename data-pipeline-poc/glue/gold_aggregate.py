"""
Gold Aggregate: Read Silver Iceberg table, apply business aggregations, write to Gold Iceberg table.
"""
import sys
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from pyspark.sql.functions import col, sum as _sum, count, avg, current_timestamp

args = getResolvedOptions(sys.argv, [
    "JOB_NAME", "SOURCE_DATABASE", "TARGET_BUCKET", "TARGET_DATABASE"
])

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

# Configure Iceberg catalog
spark.conf.set("spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog")
spark.conf.set("spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog")
spark.conf.set("spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
spark.conf.set("spark.sql.catalog.glue_catalog.warehouse", f"s3://{args['TARGET_BUCKET']}/")

source_table = f"glue_catalog.{args['SOURCE_DATABASE']}.silver_orders"
target_table = f"glue_catalog.{args['TARGET_DATABASE']}.gold_orders"

# Read from Silver
df = spark.table(source_table)

# --- Business Aggregations ---
# Daily order summary
gold_df = df.groupBy("order_date").agg(
    count("order_id").alias("total_orders"),
    _sum("total_amount").alias("revenue"),
    avg("total_amount").alias("avg_order_value"),
    _sum("quantity").alias("total_units_sold")
)

gold_df = gold_df.withColumn("_aggregated_at", current_timestamp())

# Write to Gold Iceberg table
gold_df.writeTo(target_table) \
  .tableProperty("format-version", "2") \
  .tableProperty("write.format.default", "parquet") \
  .createOrReplace()

print(f"Gold aggregation complete. Rows written: {gold_df.count()}")
