#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Stage PiPiGaui/NativeHexagon userland, Hexagon v73 HTP binary, and launchd daemon for the macOS Data addon."""
import argparse
import json
import os
import plistlib
import shutil
from pathlib import Path

DEVICE = Path(__file__).resolve().parents[1]

BIN_FILES = (
    'out/ane-userspace/baldur-aned',
    'out/ane-userspace/baldur-ane-compare',
    'out/cdsp-userspace/cdsp-smoke',
    'out/cdsp-userspace/htp-smoke',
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


def write_daemon_plist(out: Path) -> None:
    daemons_dir = out / 'Library/LaunchDaemons'
    daemons_dir.mkdir(parents=True, exist_ok=True)
    plist_path = daemons_dir / 'com.baldur.aned.plist'
    plist_data = {
        'Label': 'com.baldur.aned',
        'ProgramArguments': [
            '/Library/UniXNU/baldur-aned',
            '--enable-services',
            '--idle-release', '5.0',
            '--quiet',
        ],
        'EnvironmentVariables': {
            'NATIVE_HEXAGON_DIR': '/Library/UniXNU/hexagon',
            'NATIVE_HEXAGON_LIBCDSPRPC': '/Library/UniXNU/libcdsprpc.dylib',
        },
        'RunAtLoad': True,
        'KeepAlive': {'SuccessfulExit': False},
        'ThrottleInterval': 10,
        'StandardErrorPath': '/var/log/baldur-aned.log',
    }
    plist_path.write_bytes(plistlib.dumps(plist_data, fmt=plistlib.FMT_XML))
    os.chmod(plist_path, 0o644)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='runtime addon tool output directory')
    args = parser.parse_args()

    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)

    nh_dir = Path(os.environ.get('NATIVE_HEXAGON_DIR') or (DEVICE.parent / 'NativeHexagon'))
    directories: dict[str, str] = {}

    if nh_dir.is_dir():
        staged_unixnu = stage_group(nh_dir, BIN_FILES, out / 'Library/UniXNU')
        staged_htp = stage_group(nh_dir, HTP_V73_FILES, out / 'Library/UniXNU/hexagon/v73')
        if staged_unixnu or staged_htp:
            directories['Library/UniXNU'] = 'Library/UniXNU'
        if (out / 'Library/UniXNU/baldur-aned').is_file():
            write_daemon_plist(out)
            directories['Library/LaunchDaemons'] = 'Library/LaunchDaemons'
        print(f'Staged NativeHexagon from {nh_dir}: {sorted(directories.keys())}')
    else:
        print(f'NativeHexagon not found at {nh_dir}; skipping NPU userland staging')

    (out / 'report.json').write_text(json.dumps({'directories': directories}, indent=2) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
