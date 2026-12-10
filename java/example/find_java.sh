# Sourced by the examples: finds Java 17 or 21 and uv, or says how to install them.
if [ -z "${JAVA_HOME:-}" ]; then
	for candidate in "$(/usr/libexec/java_home -v 17 2>/dev/null)" "$(/usr/libexec/java_home -v 21 2>/dev/null)" /opt/homebrew/opt/openjdk@21 /opt/homebrew/opt/openjdk@17; do
		if [ -z "${JAVA_HOME:-}" ] && [ -n "$candidate" ] && [ -x "$candidate/bin/java" ]; then
			export JAVA_HOME="$candidate"
		fi
	done
fi
ready=yes
if [ -z "${JAVA_HOME:-}" ] && ! command -v java > /dev/null; then
	echo "Spark needs Java 17 or 21. Install it with: brew install openjdk@21 (macOS) or apt install openjdk-21-jdk (Linux)"
	ready=no
elif ! command -v uv > /dev/null; then
	echo "The examples get Spark through uv. Install it with: curl -LsSf https://astral.sh/uv/install.sh | sh"
	ready=no
fi
export SPARK_CONF_DIR="$PWD/conf"
