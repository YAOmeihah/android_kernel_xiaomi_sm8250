# Xiaomi Mi 10: Nova + SUSFS

This branch builds an experimental kernel package for Xiaomi Mi 10 (`umi`) using
the MIUI/HyperOS configuration. The selected device environment is Android 13,
HyperOS OS1.0.3.0.TJBCNXM. There is no AOSP or other-device build option in this
workflow.

## Run on GitHub

Open Actions, select the existing **Build Mi 10 Nova SUSFS** run, and use
**Re-run all jobs** to build the same revision again. A push to branch
`codex/umi-nova-susfs` starts a build of the new revision.

After the workflow's first run, it can also be dispatched through GitHub CLI:

```bash
gh workflow run umi-nova.yml \
  --repo YAOmeihah/android_kernel_xiaomi_sm8250 \
  --ref codex/umi-nova-susfs
```

GitHub's web **Run workflow** button requires the workflow file on the default
branch. This change keeps the fork's default branch intact.

The workflow preserves the APTKernel 20260821 hardware tree, ports the official
SUSFS v2.4.0 implementation to Linux 4.19, fetches a fixed Nova builtin-new commit,
and builds with KPM disabled. See [susfs24-port.md](susfs24-port.md) for the
current source references and port requirements. The earlier
[build-plan.md](build-plan.md) records the superseded 2.2 build investigation.

The compatibility patch preserves the existing 4.19 userspace-path ABI for stat
and access hooks. Unsupported newer SUSFS commands are excluded. The exec hook
installs Nova's su-session fd only after a handled exec succeeds. Consumed Nova
supercalls return before ordinary reboot handling. PID1 preinit runs before the
sucompat exclusion gate; failed runner execution falls back to the original init
only while its filename and original address space remain valid.

The port includes the 2.4 NO_SU/zygote-next flags, per-type SELinux bookkeeping,
per-app sus-path UID filters, priority UID filtering and revised KSTAT/statfs
spoofing. SELinux context, access and status handling uses the actual 4.19 policy
structures and locking; it does not replace the hardware tree with a GKI kernel.
The compiled driver's SUSFS references are checked against the real SUSFS and
SELinux objects before building the rest of the kernel.

Normal open redirection is resolved before opening or truncating the original.
Redirect-enabled opens use the filesystem's lookup/create route instead of an
atomic-open callback. Filesystems without a supported create route return
`EOPNOTSUPP`; remote concurrent creation can return `EEXIST`. Hardware and runtime
filesystem validation is still required.

## Outputs

- `APTKernel_MIUI_umi_SukiSU-Nova-SuSFS_*.zip`: the inner AK3 installation ZIP.
- `build-manifest.json`: source commits, configuration and payload checksums.
- `kernel.config`: the final configuration after `olddefconfig`.
- `SHA256SUMS`: checksums of the downloaded build files.
- A separate diagnostics artifact containing preparation/build logs and config,
  including when compilation fails.

GitHub wraps uploaded artifacts in a ZIP. The flashable file is the inner
`APTKernel_...zip`, not GitHub's artifact wrapper.

The installer checks `umi` and replaces boot and dtbo. Its provenance and license
are included under [packaging/umi-ak3](../../packaging/umi-ak3/SOURCE.md). The
original ReSukiSU kernel payload is not included in the template.

A successful run proves source compilation, linking and packaging checks only.
It does not prove that the phone boots or that modules, camera, Wi-Fi, charging,
SELinux and application compatibility work. Keep the existing working kernel and
partition backups for any later device test. This workflow does not flash a phone
or publish a release.
