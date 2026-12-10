#!/bin/bash
# The spark-sql example, from any folder: ./sql.sh
# Spark downloads com.objectexplorer:objectexplorer-spark from Maven Central by itself.
set -euo pipefail
cd "$(dirname "$0")"
source ./find_java.sh
if [ "$ready" = yes ]; then
	program=()
	if [ -n "${OBJECTEXPLORER_PROGRAM:-}" ]; then
		program=(--conf "spark.objectexplorer.program=$OBJECTEXPLORER_PROGRAM")
	fi
	uv run --quiet --no-project --with 'pyspark>=4' spark-sql \
		--packages com.objectexplorer:objectexplorer-spark:1.0.0 \
		--conf spark.sql.catalog.spark_catalog=com.objectexplorer.ObjectExplorerCatalog \
		"${program[@]}" \
		-f example.sql
else
	exit 1
fi
