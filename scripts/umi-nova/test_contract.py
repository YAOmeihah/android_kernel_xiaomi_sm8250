#!/usr/bin/env python3
"""Check the kernel/driver ABI before spending time on a full build."""

import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class NovaKernelContract(unittest.TestCase):
    def test_consumed_supercall_returns_before_normal_reboot(self):
        source = (ROOT / "kernel/reboot.c").read_text()
        self.assertTrue(
            re.search(
            r"if\s*\(!ksu_handle_sys_reboot\(magic1,\s*magic2,\s*cmd,\s*&arg\)\)"
            r"\s*return 0;",
            source,
            ),
            "Consumed Nova supercalls must return before normal reboot handling",
        )

    def test_successful_su_exec_installs_nova_session_fd(self):
        source = (ROOT / "fs/exec.c").read_text()
        self.assertTrue(
            "ksu_handle_post_execveat_sucompat" in source,
            "Nova needs an exec completion hook to install its session fd",
        )
        successful_exec = source.index("/* execve succeeded */")
        cleanup = source.index("free_bprm(bprm);", successful_exec)
        self.assertIn(
            "ksu_handle_post_execveat_sucompat", source[successful_exec:cleanup]
        )

    def test_read_hook_uses_the_driver_return_type(self):
        source = (ROOT / "fs/read_write.c").read_text()
        self.assertTrue(
            re.search(r"extern void ksu_handle_sys_read\(unsigned int fd\);", source),
            "The read hook must match Nova's void return type",
        )

    def test_userspace_stat_pointer_abi_is_preserved(self):
        for filename, symbol in (
            ("fs/open.c", "ksu_handle_faccessat"),
            ("fs/stat.c", "ksu_handle_stat"),
        ):
            source = (ROOT / filename).read_text()
            self.assertRegex(
                source,
                rf"extern int {symbol}\(int \*dfd, const char __user \*\*filename_user",
            )

    def test_requested_susfs_version_is_present(self):
        source = (ROOT / "include/linux/susfs.h").read_text()
        self.assertTrue(
            '#define SUSFS_VERSION "v2.4.0"' in source,
            "The requested SUSFS 2.4.0 implementation must be present",
        )

    def test_preinit_runs_before_the_process_exclusion_gate(self):
        source = (ROOT / "fs/exec.c").read_text()
        start = source.index("static int __do_execve_file(")
        body = source[start:]
        self.assertTrue(
            "ksu_setup_preinit_file(&filename, &argv)" in body,
            "PID1 preinit runner must be staged independently of sucompat",
        )
        self.assertLess(
            body.index("ksu_setup_preinit_file(&filename, &argv)"),
            body.index("susfs_is_current_proc_no_su()"),
        )

    def test_preinit_retry_requires_the_original_address_space(self):
        source = (ROOT / "fs/exec.c").read_text()
        self.assertTrue(
            "current->mm == ksu_preinit_mm" in source,
            "Preinit fallback must not reuse argv after replacing the old mm",
        )
        self.assertTrue(
            "ksu_preinit_handle_post_execveat" in source,
            "A failed preinit runner must have an init fallback",
        )


if __name__ == "__main__":
    unittest.main()
