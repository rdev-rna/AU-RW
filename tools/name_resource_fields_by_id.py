"""Name the fields of a resource by file id, using a scan census plus the name dictionary.

Step 1 of the combat-tempo slice: turn `FightFeedbackState` / `FightStrategyManager` from
blobs into labelled fields, so a tempo edit targets a *named* field rather than an offset.
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\AU-RW")
DICT = Path(r"D:\AC4-RE\ac4tweaker\hashes\Hashes.hl")
EXE = ROOT / "acu-rs/target/debug/acu-resource.exe"
WORK = ROOT / "local/combat-fields"


def load_dict():
    data = DICT.read_bytes()
    count = struct.unpack_from("<I", data, 0)[0]
    offset, table = 4, {}
    for _ in range(count):
        crc, length = struct.unpack_from("<IH", data, offset)
        table.setdefault(crc, data[offset + 6:offset + 6 + length].decode("utf-8", "replace"))
        offset += 6 + length
    return table


def main():
    archive = Path(sys.argv[1])
    census = Path(sys.argv[2])
    wanted = [w.lower() for w in sys.argv[3:]]
    table = load_dict()
    WORK.mkdir(parents=True, exist_ok=True)

    found = {}
    with census.open(encoding="utf-8") as stream:
        for line in stream:
            if not any(w in line for w in wanted):
                continue
            record = json.loads(line)
            for resource in record.get("resources") or []:
                if resource["file_id"].lower() in wanted:
                    found[resource["file_id"].lower()] = (record["entry"]["index"], resource)
    print(f"resolved {len(found)} of {len(wanted)} id(s)")
    for key, (entry_index, resource) in found.items():
        target = WORK / f"{key}.bin"
        result = subprocess.run([str(EXE), str(archive), "--entry", str(entry_index),
                                 "--fid", key, "--len", "0", "--out", str(target)],
                                capture_output=True, text=True)
        if result.returncode != 0:
            print(f"  {key}: dump failed: {result.stderr.strip()[:120]}")
            continue
        payload = target.read_bytes()
        named = []
        for offset in range(0, len(payload) - 3):
            value = struct.unpack_from("<I", payload, offset)[0]
            name = table.get(value)
            if name:
                named.append((offset, value, name))
        print(f"\n{key}  {resource['name']}  (type {resource['type_id']}, entry {entry_index}, "
              f"{len(payload)} B)  named u32 keys: {len(named)}")
        for offset, value, name in named[:24]:
            print(f"   +{offset:4d} {value:08x}  {name}")


if __name__ == "__main__":
    main()
