# Xiaomi Mi 10: Nova + SUSFS

This branch builds an experimental kernel package for Xiaomi Mi 10 (`umi`) using
the MIUI/HyperOS configuration. The selected device environment is Android 13,
HyperOS OS1.0.3.0.TJBCNXM. There is no AOSP or other-device build option in this
workflow.

## Run on GitHub

Open Actions, select **Build Mi 10 Nova SUSFS**, and run it using branch
`codex/umi-nova-susfs`. A push to that branch also starts the workflow.

The workflow preserves the APTKernel 20260821 hardware tree and SUSFS 2.2.0,
fetches a fixed Nova builtin-new commit, and builds with KPM disabled. See
[build-plan.md](build-plan.md) for the fixed source references.

The compatibility patch preserves the existing 4.19 userspace-path ABI for stat
and access hooks. Unsupported newer SUSFS commands are excluded. The exec hook
installs Nova's su-session fd only after a handled exec succeeds. Consumed Nova
supercalls return before ordinary reboot handling.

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
