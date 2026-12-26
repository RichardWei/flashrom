#!/usr/bin/env bash
set -euo pipefail

package=${1:?Usage: bundle-macos-libusb.sh package consumer}
consumer=${2:?Missing executable or dylib that imports libusb}
source_lib="${MACOS_DEPS_PREFIX:?Missing dependency prefix}/lib/libusb-1.0.0.dylib"
library="${source_lib##*/}"
install_id=$(otool -D "$source_lib" | tail -n +2)
test -n "$install_id"
cp -L "$source_lib" "$package/$library"
chmod u+w "$package/$library"
install_name_tool -id "@rpath/$library" "$package/$library"
install_name_tool -change "$install_id" "@loader_path/$library" "$consumer"
mkdir -p "$package/licenses/libusb"
cp "$MACOS_DEPS_PREFIX/share/libusb-release/"* "$package/licenses/libusb/"
