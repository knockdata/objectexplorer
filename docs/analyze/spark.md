# Apache Spark

Spark SQL reads any file ObjectExplorer opens, on S3, Google Cloud Storage, Azure or a local disk: a sheet of a workbook, a CSV inside a zip, an SPSS survey, a table of a database file.

## Quick start

In Spark's own SQL shell (`pip install pyspark` brings it):

```sh
spark-sql --packages com.objectexplorer:objectexplorer-spark:1.0.0 \
  --conf spark.sql.catalog.spark_catalog=com.objectexplorer.ObjectExplorerCatalog
```

```sql
SELECT * FROM `~/Downloads/sales.xlsx!/Sheet1`;
```

Spark fetches the jar from Maven Central by itself. In Python:

```python
from pyspark.sql import SparkSession

spark = (SparkSession.builder
	.config("spark.jars.packages", "com.objectexplorer:objectexplorer-spark:1.0.0")
	.config("spark.sql.catalog.spark_catalog", "com.objectexplorer.ObjectExplorerCatalog")
	.getOrCreate())
spark.sql("SELECT * FROM `s3://sales/orders-2026.zip!/q4/orders.csv`").show()
```

A job of your own takes the same two settings: `spark-submit --packages com.objectexplorer:objectexplorer-spark:1.0.0 --conf spark.sql.catalog.spark_catalog=com.objectexplorer.ObjectExplorerCatalog …`.

## Examples

Two examples query a workbook's sheet and a CSV inside a zip, then join them: [example.py](https://github.com/knockdata/objectexplorer/tree/main/java/example/example.py) in Python and [example.sql](https://github.com/knockdata/objectexplorer/tree/main/java/example/example.sql) in Spark SQL, on the small files in [data](https://github.com/knockdata/objectexplorer/tree/main/java/example/data). Each runs with one command from any folder, with Java 17 or 21 and [uv](https://docs.astral.sh/uv/) installed (uv brings Spark):

```sh
java/example/run.sh     # Python
java/example/sql.sh     # spark-sql
```

```
+----+------+------+
|name|orders| total|
+----+------+------+
|Cleo|     1| 480.0|
|Alva|     2|262.75|
|  Bo|     2|132.75|
+----+------+------+
```

## Two lines of configuration

```properties
spark.jars.packages              com.objectexplorer:objectexplorer-spark:1.0.0
spark.sql.catalog.spark_catalog  com.objectexplorer.ObjectExplorerCatalog
```

In Python:

```python
spark = (SparkSession.builder
	.config("spark.jars.packages", "com.objectexplorer:objectexplorer-spark:1.0.0")
	.config("spark.sql.catalog.spark_catalog", "com.objectexplorer.ObjectExplorerCatalog")
	.getOrCreate())
```

On a cluster with no network, download the jar once ([Maven Central](https://central.sonatype.com/artifact/com.objectexplorer/objectexplorer-spark)) and give it as a file instead: `spark.jars /path/to/objectexplorer-spark-1.0.0.jar` (`--jars` on the command line).

```python
spark.sql("""
	SELECT region, avg(income) FROM `gcs://survey/2026/wave3.sav`
	GROUP BY region""").show()

# CSV inside a zip on S3, joined with an Excel sheet on Azure
spark.sql("""
	SELECT o.*, c.name
	FROM `s3://sales/orders-2026.zip!/q4/orders.csv` o
	JOIN `abfs://crm/customers.xlsx!/Customers` c ON o.customer_id = c.id""").show()
```

## Paths and `!/`

A name in backquotes is read by ObjectExplorer when it starts with `s3://`, `gs://`, `gcs://`, `az://`, `abfs://`, `abfss://` or `file://`, or is a local path: absolute (`/data/survey.sav`), in the home folder (`~/Downloads/sales.xlsx`) or relative to the driver's working folder (`./data/sales.xlsx`, `../sales.xlsx`). Every other name, such as a bare `orders`, is Spark's own table as before.

`!/` reaches inside a file:

| Name                                        | Reads                                                  |
|---------------------------------------------|--------------------------------------------------------|
| `s3://sales/orders-2026.zip!/q4/orders.csv` | a file inside an archive                               |
| `abfs://crm/customers.xlsx!/Customers`      | a sheet of a workbook                                  |
| `/data/shop.sqlite!/orders`                 | a table of a database file                             |
| `s3://logs/2026/*.parquet`                  | every file the pattern names, one Spark partition each |

Each file is read on a Spark executor, by the `objectexplorer` program as a child process streaming Arrow columns, only the columns the query uses.

## Credentials

By default each machine's own: for S3 the environment, `~/.aws` profiles and SSO, an assumed role or the instance role; for Google Cloud Storage `GOOGLE_APPLICATION_CREDENTIALS`, gcloud's login or the metadata server; for Azure the `AZURE_*` variables or the `az` login. Or set them by hand with the options below.

## How the program is found

The driver decides once per query, and every executor does the same:

1. `spark.objectexplorer.program`, when set.
2. `objectexplorer` (or `ObjectExplorer`) on the driver's PATH; on a Mac also the installed app in `/Applications` or `~/Applications`.
3. Else, on Linux x64 and arm64, a release downloaded once per machine into `<spark.local.dir>/objectexplorer/<version>/`: `spark.objectexplorer.version`, or the latest, looked up once per query so every executor runs the same one.

For a cluster with no network, `java/download-objectexplorer.sh` fetches it ahead and prints the path to set as `spark.objectexplorer.program`. Downloaded files are cached in `<spark.local.dir>/objectexplorer/cache`.

## Options

As Spark configuration (`--conf`, `spark-defaults.conf`, `SparkSession.builder.config`, `spark.conf.set`):

| Option                                      | Meaning                                               |
|---------------------------------------------|-------------------------------------------------------|
| `spark.objectexplorer.program`              | path of the objectexplorer program on every machine   |
| `spark.objectexplorer.version`              | the release to download (`1.0.10`); unset: the latest |
| `spark.objectexplorer.s3.profile`           | the AWS profile to use                                |
| `spark.objectexplorer.s3.region`            | the S3 region                                         |
| `spark.objectexplorer.s3.endpoint`          | an S3-compatible endpoint (MinIO, R2 …)               |
| `spark.objectexplorer.s3.access_key_id`     | an access key, with the secret below                  |
| `spark.objectexplorer.s3.secret_access_key` | its secret                                            |
| `spark.objectexplorer.s3.session_token`     | a session token for temporary keys                    |
| `spark.objectexplorer.gcs.key_file`         | a service account's JSON key file                     |
| `spark.objectexplorer.azure.account_key`    | a storage account key                                 |
| `spark.objectexplorer.azure.sas`            | a shared access signature                             |
| `spark.objectexplorer.azure.tenant_id`      | a service principal's tenant, with the two below      |
| `spark.objectexplorer.azure.client_id`      | its client id                                         |
| `spark.objectexplorer.azure.client_secret`  | its secret                                            |

One jar runs on Spark 3.5 with Java 17, and on Spark 4 with Java 17 or 21.
