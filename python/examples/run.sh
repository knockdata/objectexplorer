#!/bin/bash
# The example, from any folder: ./run.sh (uv brings Python, pyarrow and pandas; the objectexplorer
# program is found on PATH, in the installed app, or downloaded once on Linux). OBJECTEXPLORER_PACKAGE
# runs it with another copy of the package: a wheel, or the python folder itself
set -euo pipefail
cd "$(dirname "$0")"
uv run --quiet --no-project --with "${OBJECTEXPLORER_PACKAGE:-objectexplorer}" --with pandas python3 example.py
