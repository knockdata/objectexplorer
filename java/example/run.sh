#!/bin/bash
# The Python example, from any folder: ./run.sh
# Spark downloads com.objectexplorer:objectexplorer-spark from Maven Central by itself.
set -euo pipefail
cd "$(dirname "$0")"
source ./find_java.sh
if [ "$ready" = yes ]; then
	uv run --quiet --no-project --with 'pyspark>=4' python3 example.py
else
	exit 1
fi
