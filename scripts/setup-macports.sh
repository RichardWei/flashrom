#!/usr/bin/env bash
# Bootstrap MacPorts on the macOS 15 GitHub-hosted runners.
set -euo pipefail

version=2.12.7
name="MacPorts-$version-15-Sequoia.pkg"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fL --retry 3 "https://github.com/macports/macports-base/releases/download/v$version/$name" -o "$work/$name"
printf '%s  %s\n' 87b2e87ed7adc4aca947b42eb7ff991614cc0edfccb486237f2bbc75f28aae63 "$work/$name" | shasum -a 256 -c -
sudo installer -pkg "$work/$name" -target /
sudo /opt/local/bin/port -N selfupdate
printf '%s\n' /opt/local/bin /opt/local/sbin >> "$GITHUB_PATH"
