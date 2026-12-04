#!/usr/bin/env python3
"""Fail the build before uploading an incomplete or wrongly configured AK3."""

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import zipfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
BASE = "a8adb96703d64a427c99a1456e7fbcc95ede6313"
NOVA = "5a3ec4145059ed2c4f22c70a16a28a616e104c33"
SUSFS_SOURCE = "d85ed77b9a7de1f345fef1b28c593d801715d714"


def check_config(text):
    values = dict(re.findall(r"^(CONFIG_\w+)=(.*)$", text, re.MULTILINE))
    for key in (
        "CONFIG_KSU",
        "CONFIG_KSU_SUSFS",
        "CONFIG_KSU_SUSFS_INLINE_HOOK",
        "CONFIG_UMI_NOVA_SUSFS",
        "CONFIG_THREAD_INFO_IN_TASK",
        "CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER",
    ):
        if values.get(key) != "y":
            raise ValueError(f"{key} must resolve to y in the final .config")
    for key in (
        "CONFIG_KPM",
        "CONFIG_KSU_HACK_ARM64_BRANCH_LINK",
        "CONFIG_KSU_TAMPER_SYSCALL_TABLE",
    ):
        if values.get(key, "n") != "n":
            raise ValueError(f"{key} must be disabled")


def check_image(path, kind):
    with path.open("rb") as stream:
        header = stream.read(64)
    if kind == "Image":
        if len(header) < 64 or header[56:60] != b"ARM\x64":
            raise ValueError(f"{path}: missing ARM64 Image header")
    else:
        magic = {"dtb": b"\xd0\x0d\xfe\xed", "dtbo.img": b"\xd7\xb7\xab\x1e"}[kind]
        if header[:4] != magic:
            raise ValueError(f"{path}: invalid {kind} magic")


def check_susfs_symbols(undefined, exported):
    missing = {name for name in undefined if name.startswith("susfs_")} - exported
    if missing:
        raise ValueError("SUSFS ABI is missing: " + ", ".join(sorted(missing)))


def check_driver_abi(out_dir):
    nm = pathlib.Path.home() / "zyc-clang/bin/llvm-nm"
    driver = out_dir / "drivers/kernelsu/ksu.o"
    susfs_objects = [
        out_dir / "fs/susfs.o",
        out_dir / "security/selinux/ss/services.o",
        out_dir / "drivers/kernelsu/ksu.o",
        out_dir / "fs/namespace.o",
        out_dir / "fs/statfs.o",
    ]
    undefined = subprocess.check_output([nm, "--undefined-only", driver], text=True)
    exported = subprocess.check_output(
        [nm, "--defined-only", "--extern-only", *susfs_objects], text=True
    )
    check_susfs_symbols(
        {line.split()[-1] for line in undefined.splitlines() if line.split()},
        {line.split()[-1] for line in exported.splitlines() if line.split()},
    )
    print("Compiled Nova/SUSFS symbol contract verified.")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def revision(directory):
    return subprocess.check_output(
        ["git", "-C", str(directory), "rev-parse", "HEAD"], text=True
    ).strip()


def verify_package(out_dir, dist_dir):
    config = out_dir / ".config"
    check_config(config.read_text())
    images = out_dir / "arch/arm64/boot"
    for name in ("Image", "dtb", "dtbo.img"):
        check_image(images / name, name)
    if revision(ROOT / "KernelSU") != NOVA:
        raise ValueError("Nova source does not match the reviewed commit")
    if '#define SUSFS_VERSION "v2.4.0"' not in (ROOT / "include/linux/susfs.h").read_text():
        raise ValueError("The requested SUSFS 2.4.0 implementation is missing")
    archives = list(ROOT.glob("APTKernel_MIUI_umi_SukiSU-Nova-SuSFS_*.zip"))
    if len(archives) != 1:
        raise ValueError(f"Expected exactly one Nova AK3, found {len(archives)}")
    archive = archives[0]
    with zipfile.ZipFile(archive) as package:
        names = set(package.namelist())
        script = package.read("anykernel.sh").decode()
        devices = re.findall(r"^device\.name\d+=(.+)$", script, re.MULTILINE)
        if devices != ["umi"] or "do.devicecheck=1" not in script:
            raise ValueError("AK3 device checking must be restricted to umi")
        for name in ("Image", "dtb", "dtbo.img"):
            member = f"kernels/miui/{name}"
            if hashlib.sha256(package.read(member)).hexdigest() != digest(images / name):
                raise ValueError(f"Packaged {name} differs from the current build")
        if any(name.startswith("kernels/aosp/") for name in names):
            raise ValueError("Unexpected AOSP image in umi MIUI package")
        for member in ("META-INF/com/google/android/update-binary", "tools/ak3-core.sh"):
            if member not in names:
                raise ValueError(f"Missing AK3 installer: {member}")
        if package.testzip() is not None:
            raise ValueError("AK3 ZIP integrity check failed")

    dist_dir.mkdir(exist_ok=True)
    target = dist_dir / archive.name
    target.write_bytes(archive.read_bytes())
    (dist_dir / "kernel.config").write_bytes(config.read_bytes())
    manifest = {
        "device": "umi",
        "os_target": "miui",
        "validation": "compiled and packaged; not boot-tested",
        "kernel_base": BASE,
        "build_commit": revision(ROOT),
        "nova_commit": revision(ROOT / "KernelSU"),
        "baseband_guard_commit": revision(ROOT / "Baseband-guard"),
        "susfs": "2.4.0",
        "susfs_upstream_commit": SUSFS_SOURCE,
        "susfs_newer_api_extensions": True,
        "kpm": False,
        "writes_partitions": ["boot", "dtbo"],
        "sha256": {
            archive.name: digest(target),
            "kernel.config": digest(config),
            **{name: digest(images / name) for name in ("Image", "dtb", "dtbo.img")},
        },
    }
    (dist_dir / "build-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    checksum_files = sorted(path for path in dist_dir.iterdir() if path.is_file())
    (dist_dir / "SHA256SUMS").write_text(
        "".join(f"{digest(path)}  {path.name}\n" for path in checksum_files)
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=pathlib.Path)
    parser.add_argument("--package", action="store_true")
    parser.add_argument("--driver-abi", action="store_true")
    args = parser.parse_args()
    if args.config:
        check_config(args.config.read_text())
        print("Resolved Nova/SUSFS configuration verified; KPM is disabled.")
    if args.package:
        verify_package(ROOT / "out_miui", ROOT / "dist")
    if args.driver_abi:
        check_driver_abi(ROOT / "out_miui")
    if not args.config and not args.package and not args.driver_abi:
        parser.error("Choose --config, --driver-abi or --package")
