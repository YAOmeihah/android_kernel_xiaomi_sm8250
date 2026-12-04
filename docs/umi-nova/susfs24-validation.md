# SUSFS 2.4.0 Validation

## Source And Integration

- Official SUSFS source:
  `d85ed77b9a7de1f345fef1b28c593d801715d714`.
- APTKernel hardware base:
  `a8adb96703d64a427c99a1456e7fbcc95ede6313`.
- Nova builtin-new source:
  `5a3ec4145059ed2c4f22c70a16a28a616e104c33`.
- Build target: umi, MIUI/HyperOS, ARM64, KPM disabled.

The official implementation was ported to the actual 4.19 filesystem, fsnotify
and SELinux APIs. Inode flags use mapping flags. KSTAT uses a local selector
instead of exporting private bits in the statx result mask. SELinux context
insertion keeps this tree's context hashing and policy locks.

## Review Corrections

- Preserve the official false-default mount-hiding key and its exact key type.
- Redirect before opening or truncating the original, with a fresh file for
  retries and balanced nameidata ownership.
- Add exact inode equality in all nine inode-keyed metadata/redirect readers.
- Limit KSTAT maps spoofing to application UIDs and registered inodes.
- Provide the required fsnotify mark-free callback and balance mark, group,
  inode and path references on successful and failed watch setup.
- Use atomic allocations and spinlocks for bookkeeping called under this
  tree's legacy SELinux policy writer lock.

Independent source review and its scoped follow-up found no remaining
actionable source blockers after these corrections. This is source inspection,
not a hardware or detection-efficacy test.

## Checks

The 15 local kernel-contract/artifact-gate tests pass, along with Bash syntax,
workflow YAML and scoped whitespace checks. A compiled C harness using the
actual nine reader predicates reproduced wrong-file acceptance for inode
numbers 1 and 17712 in the same hash bucket before correction; all nine reject
that collision after correction.

The GitHub Actions run and generated manifest are the authority for the exact
build commit, full compiler/link result and artifact checksums.

Build `47336813286` for source `98f83df5b8e843a3f2e029f91745d48f058b7b01`
completed successfully on 2026-12-04 at 20:49:48 Asia/Shanghai. The full build,
link, compiled-symbol gate and artifact checks passed. Local download checks
also verified the ZIP CRC, umi guard and all manifest/config/image hashes.
The resulting AK3 SHA256 is:

`ab73df99a3a0fb60120339d96e678eeeac14d3d83e8ab49f59efa11d17932a08`

## Remaining Runtime Validation

No phone has been flashed. Boot, module migration, camera, Wi-Fi, charging,
SELinux runtime behavior and application compatibility still need device tests.
Redirect-enabled opens use lookup/create instead of atomic-open callbacks.
Remote concurrent creation can return EEXIST; unsupported create callbacks
return EOPNOTSUPP. Keep the existing working kernel and partition backups.
