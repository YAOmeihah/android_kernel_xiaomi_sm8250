# SUSFS 2.4.0 Port

## Global Constraints

- Target Xiaomi Mi 10 umi, Android 13 HyperOS, MIUI build path.
- Preserve APTKernel hardware base a8adb96703d64a427c99a1456e7fbcc95ede6313.
- Nova commit 5a3ec4145059ed2c4f22c70a16a28a616e104c33.
- Real SUSFS v2.4.0 from simonpunk commit
  d85ed77b9a7de1f345fef1b28c593d801715d714 (gki-android12-5.10).
- Official 2.2 comparison source d4c3914bc2e4b538d562193a65e5a11a0289d6ea.
- Disable KPM. Do not flash a device or create a release.
- Preserve real permission checks; no successful dummy API implementations.
- A successful cloud compile is not a hardware boot test.

## Task 1: Core And Nova Integration

Main agent owns fs/susfs.c, include/linux/susfs*.h, fs/exec.c, fs/open.c,
fs/read_write.c, block/ioprio.c, kernel/sys.c, kernel/kallsyms.c, mm/memory.c,
Nova compatibility patch, CI scripts and artifact verification.

Replace the actual implementation with the fixed official2.4 source, retain
necessary4.19 API adaptations, restore Nova's new SUSFS calls, and check compiled
symbol contracts against both SUSFS and SELinux objects.

## Task 2: Filesystem Hooks

Own only fs/namei.c, fs/namespace.c, fs/notify/fdinfo.c, fs/proc/fd.c,
fs/readdir.c, fs/stat.c, fs/statfs.c, fs/super.c, fs/proc_namespace.c.
Do not edit other files or commit shared work. Main handles commits after
reviewing all integrated changes.

Inputs are the official2.4 patch/core under /home/hrlni/susfs-upstream-510 and
the current4.19 APT source under /home/hrlni/codex-umi-nova. Read actual target
functions. Do not apply a5.10 patch wholesale. Shared header API is the official
2.4 susfs.h/susfs_def.h, with basic4.19 compatibility preserved by main.

Required behavior:

- Move inode flags from i_state to i_mapping->flags consistently.
- Add ordinary-mount lookup filtering and high-minor anonymous-device IDs.
- Update fdinfo/proc fd spoofing to SUS_KSTAT and retain real security checks.
- Replace obsolete readdir data-path handling with actual fd inode sb.
- Adapt stat spoofing using a local selector, avoiding unsupported4.19 mnt_id
  fields and leaking private bits in statx result_mask.
- Preserve Nova's const char __user ** stat-hook ABI; use the new NO_SU gate.
- Fix existing dentry use-after-dput and d_path error-pointer checks.
- Port OPEN_REDIRECT only with correct4.19 open semantics. do_last already opens
  or truncates, so it must not run twice on one file. Preserve nameidata filename
  lifetime, atomic_open behavior, and ECHILD/ESTALE retries. If a robust port
  cannot be established, report that constraint instead of claiming support.

Reference investigations:

- Official5.10 patch contains current SUSFS semantic requirements.
- sreeshankark/android_kernel_oneplus_avicii a4a0660f8ce6844da0885d1aa8a6c47c0a97ff67
  is4.19.325 but has incomplete SELinux and a broken type hash table. Do not copy
  its core/SELinux implementation.
- JackA1ltman/NonGKI_Kernel_Build_2nd mainline
  Patches/Patch/susfs_patch_to_4.19.patch has relevant legacy API examples but its
  normal redirect opens the original before redirecting.
- seriaTvT/kernel_mt6893 commit4d59d3e has a pre-open redirect design:
  nameidata open_redirect, signal EAGAIN before vfs_open, retry from do_filp_open
  with a fresh file. Verify its atomic_open corner before adapting.

Verification: inspect diff, run scoped whitespace checks, identify all actual
API/security/lifetime differences. Main will compile the changed filesystem
objects and perform the full cloud build. Report changed files and unresolved
risks, without declaring hardware compatibility.

## Task 3: SELinux Hooks

Main owns security/selinux and must implement official2.4 type/AV bookkeeping,
context/access/procattr filters and status/sequence handling using this4.19
tree's state->ss, policy_rwlock and context_struct_to_sid/context_add_hash APIs.
Do not introduce a fake modern selinux_policy structure. Preserve audit buffer
cleanup and ordinary security decisions.

## Task 4: Validation And Delivery

Update all version/config/manifest gates to2.4. Test missing-symbol detection
against compiled objects, run full GitHub Actions build, inspect failures,
validate AK3 payloads/checksums and download the result. Retain the old2.2 build
history as superseded, not as the requested deliverable.
