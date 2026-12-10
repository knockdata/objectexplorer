# Spark SQL on a workbook's sheet and a CSV inside a zip, through ObjectExplorer.
import os

from pyspark.sql import SparkSession

builder = (SparkSession.builder
	.config("spark.jars.packages", "com.objectexplorer:objectexplorer-spark:1.0.0")
	.config("spark.sql.catalog.spark_catalog", "com.objectexplorer.ObjectExplorerCatalog"))
if os.environ.get("OBJECTEXPLORER_PROGRAM"):
	builder = builder.config("spark.objectexplorer.program", os.environ["OBJECTEXPLORER_PROGRAM"])
spark = builder.getOrCreate()

spark.sql("SELECT * FROM `./data/customers.xlsx!/Customers`").show()
spark.sql("SELECT * FROM `./data/orders-2026.zip!/q4/orders.csv`").show()
spark.sql("""
	SELECT c.name, count(*) AS orders, sum(o.amount) AS total
	FROM `./data/orders-2026.zip!/q4/orders.csv` o
	JOIN `./data/customers.xlsx!/Customers` c ON o.customer_id = c.id
	GROUP BY c.name ORDER BY total DESC""").show()
