#!/usr/bin/env python3
"""Exercise the checks which gate creation of a flashable artifact."""

import importlib.util
import pathlib
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
MODULE_FILE = pathlib.Path(__file__).with_name("verify.py")


class ArtifactGate(unittest.TestCase):
    def setUp(self):
        self.assertTrue(MODULE_FILE.is_file(), "The artifact gate is not implemented")
        spec = importlib.util.spec_from_file_location("nova_verify", MODULE_FILE)
        self.verify = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.verify)

    def test_accepts_builtin_susfs_without_kpm(self):
        self.verify.check_config(
            "CONFIG_KSU=y\nCONFIG_KSU_SUSFS=y\n"
            "CONFIG_KSU_SUSFS_INLINE_HOOK=y\nCONFIG_THREAD_INFO_IN_TASK=y\n"
            "CONFIG_UMI_NOVA_SUSFS=y\n"
            "CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER=y\n"
            "# CONFIG_KPM is not set\n"
        )

    def test_rejects_root_discarded_by_olddefconfig(self):
        with self.assertRaisesRegex(ValueError, "CONFIG_KSU"):
            self.verify.check_config("CONFIG_KSU=m\n")

    def test_rejects_kpm_even_when_root_is_enabled(self):
        with self.assertRaisesRegex(ValueError, "KPM"):
            self.verify.check_config(
                "CONFIG_KSU=y\nCONFIG_KSU_SUSFS=y\n"
                "CONFIG_KSU_SUSFS_INLINE_HOOK=y\nCONFIG_THREAD_INFO_IN_TASK=y\n"
                "CONFIG_UMI_NOVA_SUSFS=y\n"
                "CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER=y\n"
                "CONFIG_KPM=y\n"
            )

    def test_rejects_conflicting_hook_backends(self):
        with self.assertRaisesRegex(ValueError, "BRANCH_LINK"):
            self.verify.check_config(
                "CONFIG_KSU=y\nCONFIG_KSU_SUSFS=y\n"
                "CONFIG_KSU_SUSFS_INLINE_HOOK=y\nCONFIG_THREAD_INFO_IN_TASK=y\n"
                "CONFIG_UMI_NOVA_SUSFS=y\n"
                "CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER=y\n"
                "CONFIG_KSU_HACK_ARM64_BRANCH_LINK=y\n"
            )

    def test_requires_an_arm64_kernel_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "Image"
            path.write_bytes(b"not an arm64 kernel")
            with self.assertRaisesRegex(ValueError, "ARM64"):
                self.verify.check_image(path, "Image")

    def test_requires_a_device_tree_blob(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "dtb"
            path.write_bytes(b"not a device tree")
            with self.assertRaisesRegex(ValueError, "dtb"):
                self.verify.check_image(path, "dtb")

    def test_susfs_abi_gate_allows_ordinary_kernel_dependencies(self):
        self.assertTrue(
            hasattr(self.verify, "check_susfs_symbols"),
            "The driver must be checked against the actual SUSFS object",
        )
        self.verify.check_susfs_symbols(
            {"susfs_init", "kmalloc"}, {"susfs_init"}
        )

    def test_susfs_abi_gate_rejects_apis_absent_from_the_kernel(self):
        self.assertTrue(
            hasattr(self.verify, "check_susfs_symbols"),
            "The driver must be checked against the actual SUSFS object",
        )
        with self.assertRaisesRegex(ValueError, "susfs_set_current_proc_no_su"):
            self.verify.check_susfs_symbols(
                {"susfs_init", "susfs_set_current_proc_no_su"},
                {"susfs_init"},
            )


if __name__ == "__main__":
    unittest.main()
