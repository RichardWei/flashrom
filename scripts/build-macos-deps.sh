#!/usr/bin/env bash
# Build the runtime library used by the macOS Intel release ZIPs.
set -euo pipefail

prefix=${1:?Usage: build-macos-deps.sh /absolute/install/prefix}
[[ "$prefix" == /* && "$(uname -m)" == x86_64 ]]
export MACOSX_DEPLOYMENT_TARGET=13.0
export CFLAGS="-mmacosx-version-min=$MACOSX_DEPLOYMENT_TARGET"
export CXXFLAGS="$CFLAGS" LDFLAGS="$CFLAGS"
# Calling the compiler binary directly does not guarantee SDK discovery.
SDKROOT=$(xcrun --sdk macosx --show-sdk-path)
CC=$(xcrun --sdk macosx --find clang)
CXX=$(xcrun --sdk macosx --find clang++)
export SDKROOT CC CXX
test -d "$SDKROOT"
printf 'macOS SDK: %s\n' "$SDKROOT"
"$CC" --version

version=1.0.30
archive="libusb-$version.tar.bz2"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
curl -fL --retry 3 "https://github.com/libusb/libusb/releases/download/v$version/$archive" -o "$archive"
printf '%s  %s\n' fea36f34f9156400209595e300840767ab1a385ede1dc7ee893015aea9c6dbaf "$archive" | shasum -a 256 -c -
tar -xf "$archive"

cd "libusb-$version"
if ./configure --prefix="$prefix" --disable-shared --enable-static --with-pic; then
    :
else
    status=$?
    if [[ -f config.log ]]; then
        cat config.log >&2
        if [[ -n ${MACOS_DEPS_LOG_DIR:-} ]]; then
            mkdir -p "$MACOS_DEPS_LOG_DIR"
            cp config.log "$MACOS_DEPS_LOG_DIR/libusb-config.log"
        fi
    fi
    exit "$status"
fi
make -j"$(sysctl -n hw.logicalcpu)"
make install
mkdir -p "$prefix/share/libusb-release"
cp COPYING "../$archive" "$prefix/share/libusb-release/"
