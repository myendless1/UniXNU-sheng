#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Stage PiPiGaui/NativeHexagon userland & Hexagon v73 HTP binaries for the macOS Data addon."""
import argparse
import json
import os
import shutil
from pathlib import Path

DEVICE = Path(__file__).resolve().parents[1]

BIN_FILES = (
    'out/ane-userspace/baldur-aned',
    'out/ane-userspace/baldur-ane-compare',
    'out/cdsp-userspace/cdsp-smoke',
    'out/cdsp-userspace/htp-smoke',
)
LIB_FILES = (
    'out/cdsp-userspace/libcdsprpc.dylib',
)
HTP_V73_FILES = (
    'out/htp-v73/libbaldur_htp_skel.so',
)


def stage_group(src_root: Path, rel_paths: tuple[str, ...], dst_dir: Path) -> bool:
    copied = False
    for rel in rel_paths:
        src = src_root / rel
        if src.is_file():
            dst_dir.mkdir(parents=True, exist_ok=True)
            dst = dst_dir / src.name
            shutil.copy2(src, dst)
            os.chmod(dst, 0o755)
            copied = True
    return copied


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='runtime addon tool output directory')
    args = parser.parse_args()

    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)

    nh_dir = Path(os.environ.get('NATIVE_HEXAGON_DIR') or (DEVICE.parent / 'NativeHexagon'))
    directories: dict[str, str] = {}

    if nh_dir.is_dir():
        if stage_group(nh_dir, BIN_FILES, out / 'usr/local/bin'):
            directories['usr/local/bin'] = 'usr/local/bin'
        if stage_group(nh_dir, LIB_FILES, out / 'usr/local/lib'):
            directories['usr/local/lib'] = 'usr/local/lib'
        if stage_group(nh_dir, HTP_V73_FILES, out / 'usr/local/lib/hexagon/v73'):
            directories['usr/local/lib/hexagon/v73'] = 'usr/local/lib/hexagon/v73'
        print(f'Staged NativeHexagon from {nh_dir}: {sorted(directories.keys())}')
    else:
        print(f'NativeHexagon not found at {nh_dir}; skipping NPU userland staging')

    (out / 'report.json').write_text(json.dumps({'directories': directories}, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
