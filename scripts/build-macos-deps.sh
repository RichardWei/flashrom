#!/usr/bin/env bash
# Build the runtime library used by the macOS Intel release ZIPs.
set -euo pipefail

prefix=${1:?Usage: build-macos-deps.sh /absolute/install/prefix}
[[ "$prefix" == /* && "$(uname -m)" == x86_64 ]]
export MACOSX_DEPLOYMENT_TARGET=13.0
export CFLAGS="-mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET"
export CXXFLAGS="$CFLAGS" LDFLAGS="$CFLAGS"
export CC="$(xcrun --find clang)" CXX="$(xcrun --find clang++)"

version=1.0.30
archive="libusb-$version.tar.bz2"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
curl -fL --retry 3 "https://github.com/libusb/libusb/releases/download/v$version/$archive" -o "$archive"
printf '%s  %s\n' fea36f34f9156400209595e300840767ab1a385ede1dc7ee893015aea9c6dbaf "$archive" | shasum -a 256 -c -
tar -xf "$archive"

cd "libusb-$version"
./configure --prefix="$prefix" --enable-shared --disable-static
make -j"$(sysctl -n hw.logicalcpu)"
make install
mkdir -p "$prefix/share/libusb-release"
cp COPYING "../$archive" "$prefix/share/libusb-release/"
