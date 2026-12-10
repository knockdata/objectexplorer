#!/bin/bash
# Sends the jar to Maven Central, signed, as com.objectexplorer:objectexplorer-spark:<version in pom.xml>.
# Published at once, the build waiting until Central says published; a published version can
# never be taken back or replaced. Run by foldone's tools/publish-release.sh.
set -euo pipefail
cd "$(dirname "$0")"

settings="$HOME/.m2/settings.xml"
version=$(sed -n 's#^\t<version>\(.*\)</version>#\1#p' pom.xml | head -1)

echo "… checking $settings has a server named central with a token, and a GPG secret key to sign with"
if ! grep -q '<id>central</id>' "$settings" 2>/dev/null; then
	echo "missing: a 'central' server in $settings. Make a token on https://central.sonatype.com/account (Generate User Token), then write:"
	echo "  <settings><servers><server><id>central</id><username>TOKEN USER</username><password>TOKEN PASSWORD</password></server></servers></settings>"
	exit 1
elif ! gpg --list-secret-keys --with-colons 2>/dev/null | grep -q '^sec'; then
	echo "missing: a GPG secret key. Make one and send its public half to a key server Central reads:"
	echo "  gpg --quick-generate-key 'Knock Data AB <your address>' ed25519 sign 3y"
	echo "  gpg --keyserver keys.openpgp.org --send-keys <the key's id from gpg --list-secret-keys>"
	exit 1
else
	echo "… building, signing and sending $version (mvn -P release deploy)"
	mvn -B -q -P release deploy
	echo "✓ published $version: https://central.sonatype.com/artifact/com.objectexplorer/objectexplorer-spark/$version"
fi
