#!/usr/bin/env bash
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
NOVA_COMMIT=5a3ec4145059ed2c4f22c70a16a28a616e104c33
BBG_COMMIT=48d9fdea643bcb41d204541400e9d8656b97a54f

fetch_fixed() {
    local url=$1 directory=$2 commit=$3
    if [[ -e "$directory" ]]; then
        printf 'Refusing to overwrite existing dependency: %s\n' "$directory" >&2
        exit 1
    fi
    git init -q "$directory"
    git -C "$directory" remote add origin "$url"
    git -C "$directory" fetch --depth=1 origin "$commit"
    git -C "$directory" checkout --detach FETCH_HEAD
    test "$(git -C "$directory" rev-parse HEAD)" = "$commit"
}

fetch_fixed https://github.com/SukiSU-Nova/SukiSU-Nova.git KernelSU "$NOVA_COMMIT"
git -C KernelSU apply --check ../scripts/umi-nova/nova-susfs22.patch
git -C KernelSU apply ../scripts/umi-nova/nova-susfs22.patch
test ! -e drivers/kernelsu
ln -s ../KernelSU/kernel drivers/kernelsu
printf '\nobj-$(CONFIG_KSU) += kernelsu/\n' >> drivers/Makefile
printf '\nsource "drivers/kernelsu/Kconfig"\n' >> drivers/Kconfig
cat >> drivers/Kconfig <<'KCONFIG'

config UMI_NOVA_SUSFS
    bool "Mi 10 Nova SUSFS ABI"
    depends on KSU = y && KSU_SUSFS
    default n
KCONFIG

fetch_fixed https://github.com/vc-teahouse/Baseband-guard.git Baseband-guard "$BBG_COMMIT"
bash Baseband-guard/setup.sh "$BBG_COMMIT"
python3 -m unittest discover -s scripts/umi-nova -p 'test_*.py'
printf '%s\n' "$NOVA_COMMIT" > .umi-nova-prepared
