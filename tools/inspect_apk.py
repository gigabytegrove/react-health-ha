#!/usr/bin/env python3
"""Offline inventory of Flutter AOT binaries; does not execute or contact vendor."""
import argparse
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path

MAX_LIBRARY = 64 * 1024 * 1024
MAX_SPLIT = 200 * 1024 * 1024
MAGIC = bytes.fromhex('f5f5dcdc')
MARKERS = (
    '/devices', '/devices/', '/reports', '/profile/login',
    'ReportServer', 'environmentReportServer', 'EnvironmentConfig',
    'ReportApiService', 'DevicesApiService', 'PatientApiService',
    'TokenInterceptor', 'getDevices', 'getReports', 'getDailyStats',
    'apiUrl', 'baseUrl', 'x-api-key',
    'https://ohgh20rrb9.execute-api.us-east-1.amazonaws.com/prod/v1',
    'https://bca4wi2iei.execute-api.us-east-1.amazonaws.com/Prod/',
    'https://3b2go.com/api/patient',
)


def inspect_library(data):
    if len(data) < 20 or data[:4] != b'\x7fELF' or data[5] != 1:
        raise ValueError('Expected little-endian ELF library')
    bits = {1: 32, 2: 64}.get(data[4])
    if bits is None:
        raise ValueError('Unsupported ELF class')
    machine = struct.unpack_from('<H', data, 18)[0]
    snapshots = []
    for match in re.finditer(MAGIC, data):
        start = match.start()
        # Dart split snapshot header: magic, length, kind, 32-byte hash.
        if start + 52 > len(data):
            continue
        length, kind = struct.unpack_from('<QQ', data, start + 4)
        fingerprint = data[start + 20:start + 52]
        if not re.fullmatch(rb'[0-9a-f]{32}', fingerprint):
            continue
        if not 32 <= length <= len(data) - start or kind not in range(1, 10):
            continue
        end = data.find(b'\0', start + 52, min(start + 564, len(data)))
        if end == -1:
            continue
        features = data[start + 52:end]
        if not re.fullmatch(rb'[a-zA-Z0-9 _-]+', features):
            continue
        snapshots.append({'offset': hex(start), 'kind': kind,
                          'hash': fingerprint.decode(), 'features': features.decode()})
    # Do not dump arbitrary binary strings or credentials. Match only known markers.
    markers = {}
    for name in MARKERS:
        value = name.encode()
        offsets = []
        for match in re.finditer(re.escape(value), data):
            p = match.start()
            # ARM32 OneByteString layout observed in the supplied snapshot:
            # the word immediately before the string is the Smi length.
            # For other architectures report only bounded literal matches.
            if bits == 32:
                if p < 4 or struct.unpack_from('<I', data, p - 4)[0] != len(value) * 2:
                    continue
            elif p + len(value) < len(data) and data[p + len(value)] in b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_/-':
                continue
            offsets.append(hex(p))
        if offsets:
            markers[name] = offsets[:50]
    return {'sha256': hashlib.sha256(data).hexdigest(), 'elf_bits': bits,
            'machine': {40: 'ARM', 183: 'AArch64'}.get(machine, str(machine)),
            'snapshots': snapshots, 'markers': markers,
            'marker_method': 'ARM32 Smi length check' if bits == 32 else 'literal candidates only'}


def inspect_archive(archive):
    results = []
    def scan(apk, label):
        for item in apk.infolist():
            if not re.fullmatch(r'lib/[^/]+/libapp\.so', item.filename):
                continue
            if item.file_size > MAX_LIBRARY:
                raise ValueError('Application library exceeds size limit')
            results.append({'archive': label, 'member': item.filename,
                            **inspect_library(apk.read(item))})
    with zipfile.ZipFile(archive) as outer:
        scan(outer, Path(archive).name)
        for item in outer.infolist():
            if not item.filename.endswith('.apk'):
                continue
            if item.file_size > MAX_SPLIT:
                raise ValueError('APK split exceeds size limit')
            with zipfile.ZipFile(io.BytesIO(outer.read(item))) as inner:
                scan(inner, item.filename)
    if not results:
        raise ValueError('No Flutter libapp.so found')
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_archive(args.archive), indent=2))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.exit(1, f'Inspection failed: {exc}\n')


if __name__ == '__main__':
    main()
