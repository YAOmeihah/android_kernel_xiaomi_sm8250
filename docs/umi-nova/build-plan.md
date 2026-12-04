# Mi 10 Nova build

This document records the original SUSFS 2.2 investigation. The user changed the
target to SUSFS v2.4.0; [susfs24-port.md](susfs24-port.md) is the active scope.

## Agreed scope

Build an experimental AnyKernel3 artifact for Xiaomi Mi 10 (`umi`) using the
MIUI/HyperOS build path. Preserve APTKernel's hardware configuration and SUSFS
2.2.0. Replace ReSukiSU with SukiSU Nova. Disable KPM. Do not flash a device or
publish a release automatically.

The user selected GitHub Actions and approved APTKernel as the base. The existing
fork is `YAOmeihah/android_kernel_xiaomi_sm8250`; existing branches stay intact.

## Fixed inputs

- Kernel base: `a8adb96703d64a427c99a1456e7fbcc95ede6313`
- Nova builtin-new: `5a3ec4145059ed2c4f22c70a16a28a616e104c33`
- Compiler: ZyC Clang `16.0.6-20260807`
- Compiler archive SHA256:
  `c11341a58e15cebc4e25472291791ae6a5dceb3675c9dfde2cb035ad893b6ae0`
- SUSFS: the kernel base's existing 2.2.0 implementation

## Implementation

1. Add contract checks for the existing SUSFS ABI and package contents.
2. Adapt the kernel's exec/reboot/read hooks and Nova's user-path hooks. Guard
   Nova commands which require a newer SUSFS API instead of inventing support.
3. Add a preparation script which fetches the fixed Nova commit, checks the
   compatibility patch, and integrates it without executing a moving setup URL.
4. Add a dedicated umi/MIUI Actions workflow. Pin third-party inputs, compile the
   Nova object first, verify the resolved kernel configuration, then build the
   full kernel.
5. Package with the installation template from the known APTKernel ZIP. Preserve
   the original license and tools. Generate source/config/image checksums and
   upload artifacts without creating a release.
6. Run local contract checks, review the complete diff, push the isolated branch,
   run Actions, inspect failures, and download a successful artifact.

## Verification

- Contract tests must reject missing Nova exec completion and consumed-reboot
  handling, an incompatible path-pointer ABI, and KPM-enabled configurations.
- Shell syntax and workflow structure checks run before pushing.
- The cloud build must compile and link the actual Nova driver and kernel.
- Packaging must require nonempty Image, dtb and dtbo.img, limit device checking
  to umi, and include no stale prebuilt kernel files.
- A successful compile is not an on-device boot or compatibility test.

## Execution record

- Inspected the user's existing fork and confirmed Actions is enabled.
- Created an isolated Linux checkout and branch `codex/umi-nova-susfs`.
- Ruling: use WSL's Linux filesystem for source inspection because Windows
  rejects Linux kernel paths such as `aux.c`.
- Ruling: vendor the known installation template because the original
  `AstideLabs/AnyKernel3` download currently returns HTTP 404.
- Kernel contract checks: 3 failures reproduced before adapting exec/reboot/read
  hooks, then 5 checks passed.
- Artifact gate checks: 6 failures reproduced before implementation, then all
  11 checks passed.
- Cloud run 47321000251 reproduced a missing generated `flask.h` when compiling
  the driver in isolation. Build SELinux first, then the driver.
- Review found that Nova's PID1 preinit runner needed explicit exec integration.
  Added staging and a failure retry before releasing filename, conditional on
  the original mm remaining installed and no irreversible exec transition.
  Two regression contract checks failed before this change.
- Independent source review of follow-up commit d83c513654c38fb9f08e63a50fd9a2643a701649:
  no remaining actionable blockers; all 13 checks and Bash syntax passed.
- Ruling: preserve the fork's default branch. Branch pushes, run retries, and
  CLI dispatch after initial registration provide repeat builds; the web manual
  dispatch button requires the workflow on the default branch.
- Cloud run 47322392681 compiled the driver and hardware tree but failed final
  linking on five APIs from a later SUSFS revision. Keep the agreed SUSFS 2.2
  implementation; exclude optional calls requiring newer per-process flags,
  SELinux type bookkeeping and app-path UID parsing. Root permission checks and
  existing process-unmounted marking remain in place.
- Add an object-symbol contract check before the expensive full build. Two new
  tests reproduced the missing gate before implementation.
- Save compiler cache on failed builds as well as successful builds.
