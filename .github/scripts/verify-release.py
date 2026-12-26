#!/usr/bin/env python3
"""Check packaged release binaries without accessing programmer hardware."""

import argparse
import ctypes
import os
from pathlib import Path
import re
import subprocess


PUBLIC_SYMBOLS = (
    "flashrom_version_info", "flashrom_init", "flashrom_shutdown",
    "flashrom_create_context", "flashrom_programmer_init",
    "flashrom_programmer_shutdown", "flashrom_flash_probe_v2",
    "flashrom_flash_getsize", "flashrom_image_read", "flashrom_data_free",
    "flashrom_flash_release",
)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def verify_library(path):
    path = path.resolve(strict=True)
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        raise RuntimeError("Release smoke check requires a 64-bit Python")
    dll_directory = os.add_dll_directory(str(path.parent)) if os.name == "nt" else None
    try:
        library = ctypes.CDLL(str(path))
        for name in PUBLIC_SYMBOLS:
            getattr(library, name)
        library.flashrom_version_info.argtypes = []
        library.flashrom_version_info.restype = ctypes.c_char_p
        library.flashrom_init.argtypes = [ctypes.c_int]
        library.flashrom_init.restype = ctypes.c_int
        library.flashrom_shutdown.argtypes = []
        library.flashrom_shutdown.restype = ctypes.c_int
        print(f"Loaded {path}: {library.flashrom_version_info()!r}", flush=True)
        if library.flashrom_init(1) != 0:
            raise RuntimeError("flashrom_init failed")
        if library.flashrom_shutdown() != 0:
            raise RuntimeError("flashrom_shutdown failed")
    finally:
        if dll_directory is not None:
            dll_directory.close()


def dependencies(path):
    lines = output("otool", "-L", str(path)).splitlines()[1:]
    return [line.strip().split(" (compatibility version", 1)[0] for line in lines]


def deployment_version(value):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", value):
        raise ValueError(f"Invalid deployment version: {value}")
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (3 - len(parts))


def verify_deployment_target(path, maximum):
    commands = output("vtool", "-show-build", str(path))
    versions = []
    for command in re.split(r"(?m)^Load command \d+\s*$", commands):
        if re.search(r"(?m)^\s*cmd LC_BUILD_VERSION\s*$", command):
            if not re.search(r"(?m)^\s*platform MACOS\s*$", command):
                raise RuntimeError(f"Non-macOS build platform: {path}")
            field = "minos"
        elif re.search(r"(?m)^\s*cmd LC_VERSION_MIN_MACOSX\s*$", command):
            field = "version"
        else:
            continue
        match = re.search(rf"(?m)^\s*{field} (\S+)\s*$", command)
        if not match:
            raise RuntimeError(f"Missing deployment target: {path}")
        versions.append(match[1])
    if not versions:
        raise RuntimeError(f"Missing macOS deployment target: {path}")
    for version in versions:
        print(f"macOS deployment target: {path}: {version}", flush=True)
        if deployment_version(version) > maximum:
            raise RuntimeError(f"Incompatible macOS deployment target: {path}: {version}")


def verify_macos(paths, maximum):
    """Check the staged Mach-O files, remove build rpaths, and ad-hoc sign them."""
    paths = [path.resolve(strict=True) for path in paths]
    for path in paths:
        if output("lipo", "-archs", str(path)) != "x86_64":
            raise RuntimeError(f"Expected an Intel x64 binary: {path}")
        verify_deployment_target(path, maximum)
        load_commands = output("otool", "-l", str(path))
        rpaths = re.findall(
            r"cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset \d+\)",
            load_commands,
        )
        for rpath in dict.fromkeys(rpaths):
            subprocess.run(
                ["install_name_tool", "-delete_rpath", rpath, str(path)], check=True
            )

    usb_name = "libusb-1.0.0.dylib"
    flashrom_name = "libflashrom.1.dylib"
    usb_ref = f"@loader_path/{usb_name}"
    flashrom_ref = f"@executable_path/{flashrom_name}"
    for path in paths:
        print(output("otool", "-L", str(path)), flush=True)
        imports = dependencies(path)
        if path.name in (usb_name, flashrom_name):
            if not imports or imports.pop(0) != f"@rpath/{path.name}":
                raise RuntimeError(f"Unexpected dylib install ID: {path}")
        expected = {
            usb_name: None,
            flashrom_name: usb_ref,
            "flashrom": flashrom_ref,
        }.get(path.name, usb_ref)
        if expected and expected not in imports:
            raise RuntimeError(f"Missing required runtime import: {path}: {expected}")
        for dependency in imports:
            if dependency.startswith(("/usr/lib/", "/System/Library/")):
                continue
            if dependency == expected and path.with_name(dependency.split("/")[-1]) in paths:
                continue
            raise RuntimeError(f"Unexpected or missing runtime dependency: {path}: {dependency}")

    for path in paths:
        subprocess.run(["codesign", "--force", "--sign", "-", str(path)], check=True)
        subprocess.run(["codesign", "--verify", "--strict", str(path)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("library").add_argument("path", type=Path)
    macos = commands.add_parser("macos")
    macos.add_argument("--max-deployment-target", required=True, type=deployment_version)
    macos.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    if args.command == "library":
        verify_library(args.path)
    else:
        verify_macos(args.paths, args.max_deployment_target)


if __name__ == "__main__":
    main()
