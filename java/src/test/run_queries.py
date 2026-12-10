# Runs the README's two queries through the jar on local files, with the stub program.
#   PATH=<venv>/bin:$PATH python run_queries.py <jar> <work folder> [program, default the stub]
import datetime
import os
import sys
import zipfile

import pandas
import pyreadstat
from pyspark.sql import SparkSession

jar = os.path.abspath(sys.argv[1])
work = os.path.abspath(sys.argv[2])
program = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "objectexplorer_stub.py")
fixture = os.path.join(work, "fixture")


def make_fixture():
	os.makedirs(os.path.join(fixture, "survey/2026"), exist_ok=True)
	os.makedirs(os.path.join(fixture, "sales"), exist_ok=True)
	os.makedirs(os.path.join(fixture, "crm"), exist_ok=True)
	survey = pandas.DataFrame({"region": ["north", "south", "north", "east", "south"], "income": [52000.0, 41000.0, 61000.0, 47000.0, 39000.0]})
	pyreadstat.write_sav(survey, os.path.join(fixture, "survey/2026/wave3.sav"))
	orders = "order_id,customer_id,amount,ordered_at\n1,10,250.5,2026-10-02T09:30:00Z\n2,11,99.0,2026-11-15T14:00:00Z\n3,10,12.25,2026-12-01T08:15:00Z\n"
	with zipfile.ZipFile(os.path.join(fixture, "sales/orders-2026.zip"), "w") as archive:
		archive.writestr("q4/orders.csv", orders)
	customers = pandas.DataFrame({"id": [10, 11, 12], "name": ["Alva", "Bo", "Cleo"]})
	customers.to_excel(os.path.join(fixture, "crm/customers.xlsx"), sheet_name="Customers", index=False)


make_fixture()
os.makedirs(os.path.join(fixture, "parts"), exist_ok=True)
for index in (1, 2):
	with open(os.path.join(fixture, f"parts/day{index}.csv"), "w") as file:
		file.write(f"day,amount\n{index},{index * 10}\n{index},{index * 100}\n")
spark = (SparkSession.builder.master("local[*]")
	.config("spark.jars", jar)
	.config("spark.sql.catalog.spark_catalog", "com.objectexplorer.ObjectExplorerCatalog")
	.config("spark.objectexplorer.program", program)
	.config("spark.objectexplorer.s3.region", "eu-north-1")
	.config("spark.local.dir", os.path.join(work, "local"))
	.config("spark.ui.enabled", "false")
	.getOrCreate())
spark.sparkContext.setLogLevel("ERROR")
print("Spark", spark.version, "with", program)

spark.sql(f"SELECT region, avg(income) FROM `{fixture}/survey/2026/wave3.sav` GROUP BY region ORDER BY region").show()
joined = spark.sql(f"""SELECT o.*, c.name
	FROM `{fixture}/sales/orders-2026.zip!/q4/orders.csv` o
	JOIN `file://{fixture}/crm/customers.xlsx!/Customers` c ON o.customer_id = c.id
	ORDER BY o.order_id""")
joined.show(truncate=False)
print("join columns:", joined.dtypes)
spark.sql(f"SELECT count(*) FROM `{fixture}/crm/customers.xlsx!/Customers`").show()
spark.sql(f"SELECT day, sum(amount) FROM `{fixture}/parts/*.csv` GROUP BY day ORDER BY day").show()
spark.sql("SHOW NAMESPACES").show()
try:
	spark.sql(f"SELECT * FROM `{fixture}/missing.csv`").show()
except Exception as error:
	print("missing file:", [line for line in str(error).splitlines() if "E_" in line][0])
calls = os.path.join(work, "local/objectexplorer/cache/calls.log")
if os.path.exists(calls):
	print(open(calls).read())
