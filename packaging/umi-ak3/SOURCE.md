# Installation template provenance

These installer scripts, tools, license and placeholder files were extracted,
without kernel images, from:

`APTKernel_MIUI_umi_ReSukiSU-SuSFS_20260821_104153_anykernel3_a8adb967.zip`

Original release:
`https://github.com/AstideLabs/android_kernel_xiaomi_sm8250/releases/tag/v20260821-a8adb967`

Original ZIP SHA256:
`24dcef3c3cdcefbf1ce375db6ce1625d94cdb263316da6e323d8c001c7200da8`

The original build script's `AstideLabs/AnyKernel3` repository returned HTTP 404
when this build was prepared on 2026-12-04. Keeping this template in the fork
retains the installer used by the known device package instead of silently
substituting a different installer.

The installer checks for `umi` and replaces boot and dtbo. Its kernel payloads
must come from the current build. They are deliberately absent from this folder.
The displayed kernel name has been changed to identify the Nova build.
