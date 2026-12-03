"""Name ACU resource type ids using the AnvilNext CRC-32 name dictionary.

`D:\AC4-RE\ac4tweaker\hashes\Hashes.hl` holds 820k names where hash == zlib.crc32(name).
ACU type ids follow the same rule (ACU-RE-0034: Material 85c817c3, TextureSet d70e6670).
So the dictionary can name ACU types that the ACU binary's own string table did not.

Read-only. Usage: py -3.14 tools/name_acu_types_from_dict.py [summary.json]
"""
import json
import struct
import sys
import zlib
from pathlib import Path

HASHES = Path(r"D:\AC4-RE\ac4tweaker\hashes\Hashes.hl")
AU = Path(r"C:\Users\Administrator\AU-RW")
SUMMARY = Path(sys.argv[1]) if len(sys.argv) > 1 else AU / "local/scan-paris/summary.json"
OUT = AU / "local/acu-types-named-from-dict.json"

ANCHORS = {"85c817c3": "Material", "d70e6670": "TextureSet", "df5d6c0e": "Mask",
           "92b95f74": "Mask16", "7d08460d": "TextureSelector", "c52e2125": "UVTransform"}


def load_dict():
    data = HASHES.read_bytes()
    count = struct.unpack_from("<I", data, 0)[0]
    offset = 4
    table = {}
    names = []
    for _ in range(count):
        crc = struct.unpack_from("<I", data, offset)[0]
        length = struct.unpack_from("<H", data, offset + 4)[0]
        name = data[offset + 6:offset + 6 + length].decode("utf-8", "replace")
        offset += 6 + length
        table.setdefault(f"{crc:08x}", []).append(name)
        names.append((crc, name))
    return table, names, offset, len(data)


def main():
    table, names, consumed, total = load_dict()
    print(f"Hashes.hl: {len(names)} names, {len(table)} distinct crc, consumed {consumed}/{total} bytes")

    ok = sum(1 for crc, name in names if (zlib.crc32(name.encode()) & 0xFFFFFFFF) == crc)
    print(f"self-check crc32(name)==hash: {ok}/{len(names)}")

    print("\nanchors:")
    for crc, expected in ANCHORS.items():
        print(f"  {crc} {expected:16s} -> {table.get(crc, ['<absent>'])[:3]}")

    if not SUMMARY.exists():
        print(f"\nsummary not found at {SUMMARY}; anchors above still apply")
        return
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    types = summary.get("types") or {}
    named, unnamed = [], []
    for type_id, fields in types.items():
        hits = table.get(type_id)
        count = fields.get("count", 0)
        (named if hits else unnamed).append((count, type_id, hits or []))
    named.sort(reverse=True)
    unnamed.sort(reverse=True)

    print(f"\nACU Paris types: {len(types)}  named by dictionary: {len(named)}  unnamed: {len(unnamed)}")
    print("\ntop 20 by envelope count:")
    for count, type_id, hits in named[:20]:
        print(f"  {count:8d}  {type_id}  {', '.join(hits[:3])}")
    print("\nthe previously unnamed ones:")
    for count, type_id, _ in unnamed:
        print(f"  {count:8d}  {type_id}")

    OUT.write_text(json.dumps({"named": [{"type_id": t, "count": c, "names": h}
                                         for c, t, h in named],
                               "unnamed": [{"type_id": t, "count": c} for c, t, _ in unnamed]},
                              indent=1), encoding="utf-8")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
