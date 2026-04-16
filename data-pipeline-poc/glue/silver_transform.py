"""
Silver Transform: Read Bronze Iceberg table, clean/deduplicate, write to Silver Iceberg table.
"""
import sys
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from pyspark.sql.functions import col, current_timestamp, trim, lower
from pyspark.sql.types import DoubleType, IntegerType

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

source_table = f"glue_catalog.{args['SOURCE_DATABASE']}.bronze_orders"
target_table = f"glue_catalog.{args['TARGET_DATABASE']}.silver_orders"

# Read from Bronze
df = spark.table(source_table)

# --- Transformations ---
# 1. Drop nulls on required fields
df = df.dropna(subset=["order_id", "customer_id", "order_date"])

# 2. Deduplicate by order_id (keep latest ingested)
df = df.orderBy(col("_ingested_at").desc()).dropDuplicates(["order_id"])

# 3. Cast types
df = df.withColumn("quantity", col("quantity").cast(IntegerType())) \
       .withColumn("unit_price", col("unit_price").cast(DoubleType())) \
       .withColumn("total_amount", col("quantity") * col("unit_price"))

# 4. Normalize strings
df = df.withColumn("product_name", trim(col("product_name"))) \
       .withColumn("customer_email", lower(trim(col("customer_email"))))

# 5. Add processing metadata
df = df.withColumn("_processed_at", current_timestamp())

# Write to Silver Iceberg table
df.writeTo(target_table) \
  .tableProperty("format-version", "2") \
  .tableProperty("write.format.default", "parquet") \
  .createOrReplace()

print(f"Silver transform complete. Rows written: {df.count()}")
