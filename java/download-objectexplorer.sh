#!/bin/bash
# Fetches the objectexplorer program ahead, for a Spark cluster with no network.
#   ./download-objectexplorer.sh [version|latest] [linux-x64|linux-arm64] [folder]
# Copy the folder to the same place on every machine, then set the printed path as
# spark.objectexplorer.program.
set -euo pipefail

version="${1:-latest}"
platform="${2:-linux-x64}"
folder="${3:-objectexplorer}"
mkdir -p "$folder"
folder=$(cd "$folder" && pwd)

if [ "$version" = "latest" ]; then
	echo "… finding the latest release"
	location=$(curl -sI "https://objectexplorer.com/download/$platform.tar.gz" | tr -d '\r' | awk 'tolower($1) == "location:" { print $2 }')
	version=$(echo "$location" | sed -E 's#.*/download/v([^/]+)/.*#\1#')
fi

release="$folder/$version"
echo "… downloading ObjectExplorer $version for $platform into $release"
mkdir -p "$release"
curl -fsSL "https://github.com/knockdata/objectexplorer/releases/download/v$version/objectexplorer-$platform.tar.gz" | tar -xz -C "$release"

echo "spark.objectexplorer.program $release/objectexplorer"
