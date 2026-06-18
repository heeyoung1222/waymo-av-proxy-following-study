"""Check whether Waymo Motion TFRecord files are present and readable.

This script does not require TensorFlow. It validates the outer TFRecord
container by reading record lengths. If Waymo dependencies are installed, the
extraction script will do the deeper Scenario proto parsing later.
"""

from __future__ import annotations

import argparse
import glob
import struct
from pathlib import Path


def iter_tfrecord_lengths(path: Path, max_records: int | None = None):
    with path.open("rb") as f:
        count = 0
        while True:
            header = f.read(8)
            if not header:
                return
            if len(header) != 8:
                raise ValueError("Truncated TFRecord length header.")
            (length,) = struct.unpack("<Q", header)
            length_crc = f.read(4)
            if len(length_crc) != 4:
                raise ValueError("Truncated TFRecord length CRC.")
            payload = f.read(length)
            if len(payload) != length:
                raise ValueError("Truncated TFRecord payload.")
            payload_crc = f.read(4)
            if len(payload_crc) != 4:
                raise ValueError("Truncated TFRecord payload CRC.")
            count += 1
            yield int(length)
            if max_records is not None and count >= max_records:
                return


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Glob for TFRecord files.")
    parser.add_argument("--max-records", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = [Path(p) for p in sorted(glob.glob(args.input))]
    if not paths:
        raise SystemExit(f"No files matched: {args.input}")

    for path in paths:
        try:
            lengths = list(iter_tfrecord_lengths(path, max_records=args.max_records))
            print(f"{path}")
            print(f"  size_mb: {path.stat().st_size / (1024 * 1024):.2f}")
            print(f"  records_checked: {len(lengths)}")
            if lengths:
                print(f"  first_record_bytes: {lengths[0]}")
                print(f"  min_record_bytes: {min(lengths)}")
                print(f"  max_record_bytes: {max(lengths)}")
        except Exception as exc:
            print(f"{path}")
            print(f"  ERROR: {exc}")


if __name__ == "__main__":
    main()
