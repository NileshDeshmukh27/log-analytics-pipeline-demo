"""
Bronze Ingestion: Read raw CSV/JSON from landing zone, write as Iceberg table.
No transformations — just format conversion and partitioning.
"""
import sys
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from pyspark.sql.functions import current_timestamp, input_file_name, lit

args = getResolvedOptions(sys.argv, [
    "JOB_NAME", "SOURCE_BUCKET", "TARGET_BUCKET", "TARGET_DATABASE"
])

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session

# Configure Iceberg catalog
spark.conf.set("spark.sql.catalog.glue_catalog", "org.apache.iceberg.spark.SparkCatalog")
spark.conf.set("spark.sql.catalog.glue_catalog.catalog-impl", "org.apache.iceberg.aws.glue.GlueCatalog")
spark.conf.set("spark.sql.catalog.glue_catalog.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
spark.conf.set("spark.sql.catalog.glue_catalog.warehouse", f"s3://{args['TARGET_BUCKET']}/")

source_path = f"s3://{args['SOURCE_BUCKET']}/orders/"
database = args["TARGET_DATABASE"]
table_name = "bronze_orders"
full_table = f"glue_catalog.{database}.{table_name}"

# Read raw data (CSV with headers)
df = spark.read.option("header", "true").option("inferSchema", "true").csv(source_path)

# Add ingestion metadata
df = df.withColumn("_ingested_at", current_timestamp()) \
       .withColumn("_source_file", input_file_name())

# Create Iceberg table if not exists, then append
df.writeTo(full_table) \
  .tableProperty("format-version", "2") \
  .tableProperty("write.format.default", "parquet") \
  .createOrReplace()

print(f"Bronze ingestion complete. Rows written: {df.count()}")
