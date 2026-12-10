# ObjectExplorer for Apache Spark

Query any file ObjectExplorer reads, on S3, Google Cloud Storage, Azure or a local disk, straight from Spark SQL: a CSV inside a zip, a sheet of a workbook, an SPSS survey, a table of a database file. One jar, two lines of configuration.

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

Two examples query a workbook's sheet and a CSV inside a zip, then join them: [example.py](example/example.py) in Python and [example.sql](example/example.sql) in Spark SQL, on the small files in [data](example/data). Each runs with one command from any folder, with Java 17 or 21 and [uv](https://docs.astral.sh/uv/) installed (uv brings Spark):

```sh
example/run.sh     # Python
example/sql.sh     # spark-sql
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

## Setting it up

Two lines of Spark configuration:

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

Then any file is a table:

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

## Table names

A table name in backquotes is read by ObjectExplorer when it starts with `s3://`, `gs://`, `gcs://`, `az://`, `abfs://`, `abfss://` or `file://`, or is a local path: absolute (`/data/survey.sav`), in the home folder (`~/Downloads/sales.xlsx`), or relative to the driver's working folder (`./data/sales.xlsx`, `../sales.xlsx`). Every other name, such as a bare `orders`, goes to Spark's own catalog, as before.

`!/` reaches inside a file:

| Name                                        | Reads                                                  |
|---------------------------------------------|--------------------------------------------------------|
| `s3://sales/orders-2026.zip!/q4/orders.csv` | a file inside an archive                               |
| `abfs://crm/customers.xlsx!/Customers`      | a sheet of a workbook                                  |
| `/data/shop.sqlite!/orders`                 | a table of a database file                             |
| `s3://logs/2026/*.parquet`                  | every file the pattern names, one Spark partition each |

## How it works

On the driver, the catalog runs `objectexplorer read <name> --schema` for the columns and the files (parts) the name covers. Each part becomes one Spark partition; on an executor it is read by `objectexplorer read <part> --arrow --columns …`, a child process streaming Arrow columns into Spark, only the columns the query uses. A reader that fails ends its child process, never the executor.

Column types: string, long, double, boolean, date, timestamp (UTC) and binary.

## Where the objectexplorer program comes from

The driver decides once per query, and every executor of that query does the same:

1. `spark.objectexplorer.program` set: that path, on every machine.
2. Else `objectexplorer` (or `ObjectExplorer`) on the driver's PATH: run by that name on every machine. On a Mac, also the installed app, in `/Applications` or `~/Applications`.
3. Else downloaded, on Linux x64 and arm64, into `<spark.local.dir>/objectexplorer/<version>/` on each machine, once: the version in `spark.objectexplorer.version`, or else the latest release, which the driver looks up once per query so that all executors run the same one. Two executors on one machine do not collide: each unpacks into a folder of its own and renames it into place.

On macOS and Windows nothing is downloaded: install ObjectExplorer (on Windows, put `objectexplorer` on PATH), or set `spark.objectexplorer.program`.

### A cluster with no network

Fetch the program ahead and copy the folder to the same place on every machine:

```sh
./download-objectexplorer.sh latest linux-x64 /opt/objectexplorer
# … prints: spark.objectexplorer.program /opt/objectexplorer/1.0.10/objectexplorer
```

The arguments are a version (or `latest`), a platform (`linux-x64`, `linux-arm64`) and a folder.

## Credentials

By default the machine's own, as the cloud's command line tools find them on each machine:

- S3: environment variables, `~/.aws` profiles and SSO, an assumed role, web identity, the instance or container role.
- Google Cloud Storage: `GOOGLE_APPLICATION_CREDENTIALS`, gcloud's application default login, the metadata server of a Google VM.
- Azure: `AZURE_*` client secret variables, the `az` login.

Or set them by hand (below), which every machine then uses.

## Options

Set as Spark configuration (`--conf`, `spark-defaults.conf`, `SparkSession.builder.config`, or `spark.conf.set` in the session), or as options of the catalog without the prefix (`spark.sql.catalog.spark_catalog.s3.region`). The session's value wins.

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

Every `spark.objectexplorer.<name>` other than `program` and `version` is handed to the program as `--set <name>=<value>`.

## Cache

Downloaded files are kept in `<spark.local.dir>/objectexplorer/cache` on each machine (`SPARK_LOCAL_DIRS` when the cluster manager sets it, the first folder when several are listed, the system's temporary folder when none is), so a file read twice is fetched once.

## Errors

A read that fails fails the query with the program's own message, its error code first:

```
java.lang.RuntimeException: E_FILE_NOT_FOUND: /data/missing.csv: it is not there
```

## Spark versions

One jar for Spark 3.5 on Java 17, and Spark 4 on Java 17 or 21, Scala 2.12 or 2.13: it uses only Spark's public catalog and data source API and the Arrow library Spark ships.

## Building

```sh
mvn package        # target/objectexplorer-spark.jar
./publish.sh       # signs it and sends it to Maven Central, left there to be published by hand
```
