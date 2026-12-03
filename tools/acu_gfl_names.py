"""Extract AnvilToolkit's Unity.gfl full game file list: resource id -> name.

Format (read from AnvilToolkit's own decompiled source, `GameFileList.CheckStrings`):

    u32 magic 541869639 ("GFL "), i32 version (>=4),
    u8 flag, u8 compressor (1 = LZMA, 2 = Oodle), u8, u8,
    i32 forgeFileCount, i32 uncompressedSize, i32 compressedLength, bytes[compressedLength]

    payload, per forge file:
      null-terminated forge path, u64, i32 blockLength, bytes[blockLength]
      block, repeating: u32 tag; if tag == 1 -> null-terminated data subfolder name
                        else -> u64 file id, null-terminated name (tag is the extension hash)

Oodle is decompressed through the shipped `oo2core_*_win64.dll` (ATK's own Libs folder).
Read-only: nothing is written except the optional JSON/TSV under local/.

Usage:
  py -3.14 tools/acu_gfl_names.py                      # summary + samples
  py -3.14 tools/acu_gfl_names.py --extract OUT.json   # write id -> name for every entry
  py -3.14 tools/acu_gfl_names.py --check 00000010aea08064 [more ids...]
"""
import argparse
import ctypes
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\AU-RW")
GFL_CANDIDATES = [
    Path(r"F:\Digital Library\Video Game Mods\Lists\Unity.gfl"),
    Path(r"F:\AnvilToolKit\Lists\Unity.gfl"),
]
OODLE_CANDIDATES = [
    Path(r"F:\Digital Library\Video Game Mods\Libs\oo2core_9_win64.dll"),
    Path(r"C:\Users\Administrator\AnvilToolkit\Libs\oo2core_9_win64.dll"),
    Path(r"D:\ac4work\tools\AnvilToolkit\Libs\oo2core_9_win64.dll"),
]
MAGIC = 541869639


def oodle_decompress(source: bytes, output_size: int) -> bytes:
    dll = next((p for p in OODLE_CANDIDATES if p.exists()), None)
    if dll is None:
        raise SystemExit("no oo2core_*_win64.dll found")
    lib = ctypes.CDLL(str(dll))
    fn = lib.OodleLZ_Decompress
    fn.restype = ctypes.c_long
    fn.argtypes = [ctypes.c_void_p, ctypes.c_longlong, ctypes.c_void_p, ctypes.c_longlong,
                   ctypes.c_int, ctypes.c_int, ctypes.c_int,
                   ctypes.c_void_p, ctypes.c_longlong, ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.c_void_p, ctypes.c_longlong, ctypes.c_int]
    dst = ctypes.create_string_buffer(output_size)
    written = fn(source, len(source), dst, output_size,
                 1, 0, 0, None, 0, None, None, None, 0, 3)
    if written != output_size:
        raise SystemExit(f"oodle decompress returned {written}, expected {output_size}")
    return dst.raw[:output_size]


def read_cstring(buf: bytes, offset: int):
    end = buf.index(b"\x00", offset)
    return buf[offset:end].decode("utf-8", "replace"), end + 1


def parse(payload: bytes, forge_count: int):
    """Return (list of (forge, data, id, name, tag))."""
    entries = []
    offset = 0
    forges = []
    for _ in range(forge_count):
        forge, offset = read_cstring(payload, offset)
        offset += 8                       # u64, purpose unknown
        (block_length,) = struct.unpack_from("<i", payload, offset)
        offset += 4
        block = payload[offset:offset + block_length]
        offset += block_length
        forges.append(forge)
        data_name = ""
        inner = 0
        while inner < len(block):
            (tag,) = struct.unpack_from("<I", block, inner)
            inner += 4
            if tag == 1:
                data_name, inner = read_cstring(block, inner)
                continue
            (file_id,) = struct.unpack_from("<Q", block, inner)
            inner += 8
            name, inner = read_cstring(block, inner)
            entries.append((forge, data_name, file_id, name, tag))
    return forges, entries


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gfl", type=Path)
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--check", nargs="*", default=[])
    args = parser.parse_args()

    gfl = args.gfl or next((p for p in GFL_CANDIDATES if p.exists()), None)
    if gfl is None or not gfl.exists():
        raise SystemExit("Unity.gfl not found")
    data = gfl.read_bytes()
    magic, version = struct.unpack_from("<Ii", data, 0)
    flag, compressor = data[8], data[9]
    forge_count, uncompressed, compressed = struct.unpack_from("<iii", data, 12)
    print(f"{gfl}")
    print(f"  magic={magic} version={version} compressed={bool(flag)} compressor={compressor} "
          f"forges={forge_count} uncompressed={uncompressed} stored={compressed}")
    if magic != MAGIC:
        raise SystemExit("unexpected magic")

    body = data[24:24 + compressed]
    if flag and compressor == 2:
        payload = oodle_decompress(body, uncompressed)
    elif flag and compressor == 1:
        import lzma
        payload = lzma.decompress(body)
    else:
        payload = body
    print(f"  payload {len(payload)} bytes")

    forges, entries = parse(payload, forge_count)
    print(f"  forge files: {len(forges)}")
    for forge in sorted(set(forges))[:12]:
        print(f"    {forge}")
    print(f"  entries: {len(entries)}")
    print("  samples:")
    for forge, data_name, file_id, name, tag in entries[:8]:
        print(f"    {file_id:016x}  {name}.{tag:08x}   ({Path(forge).name}/{data_name})")

    if args.extract:
        table = {f"{file_id:016x}": {"name": name, "tag": tag, "forge": Path(forge).name,
                                     "data": data_name}
                 for forge, data_name, file_id, name, tag in entries}
        args.extract.parent.mkdir(parents=True, exist_ok=True)
        args.extract.write_text(json.dumps(table), encoding="utf-8")
        print(f"  wrote {args.extract} ({len(table)} ids)")

    if args.check:
        table = {f"{file_id:016x}": (name, tag, Path(forge).name, data_name)
                 for forge, data_name, file_id, name, tag in entries}
        print("  lookups:")
        for key in args.check:
            hit = table.get(key)
            print(f"    {key}: {hit if hit else 'NOT IN LIST'}")


if __name__ == "__main__":
    main()
