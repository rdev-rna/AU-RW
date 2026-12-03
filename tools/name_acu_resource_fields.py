"""Look up the u32 keys inside ACU resources in the AnvilNext name dictionary.

Hashes.hl covers class ids, property ids (PID_*), bone names, material params and tags.
If the 4-byte keys inside a Material/TextureSet payload resolve to names, resource fields
can be labelled and edited programmatically instead of by offset.

Read-only. Usage: py -3.14 tools/name_acu_resource_fields.py
"""
import struct
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\AU-RW")
HASHES = Path(r"D:\AC4-RE\ac4tweaker\hashes\Hashes.hl")
PARIS = Path(r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Assassin's Creed Unity\DataPC_ACU_Paris.forge")
EXE = ROOT / "acu-rs/target/debug/acu-resource.exe"
WORK = ROOT / "local/field-names"
WORK.mkdir(parents=True, exist_ok=True)

# Material, TextureSet, Entity, GridCellDataBlock, MeshShape
SAMPLES = [
    (8927, 0x000000101988F8AA, "Material FRV_F_StuccoStone_01"),
    (8927, 0x000000101988F82A, "TextureSet FRV_F_StuccoStone_01_Set"),
    (5311, 0x00000010AEA08064, "Entity FRV_CanalKit_RiverKit_26_008"),
    (5311, 0x0000000F18EC6055, "GridCellDataBlock Cell05201"),
]


def load_dict():
    data = HASHES.read_bytes()
    count = struct.unpack_from("<I", data, 0)[0]
    offset, table = 4, {}
    for _ in range(count):
        crc, length = struct.unpack_from("<IH", data, offset)
        name = data[offset + 6:offset + 6 + length].decode("utf-8", "replace")
        offset += 6 + length
        table.setdefault(crc, name)
    return table


def main():
    table = load_dict()
    print(f"dictionary: {len(table)} crc -> name")
    for entry, fid, label in SAMPLES:
        target = WORK / f"{fid:016x}.bin"
        if not target.exists():
            result = subprocess.run([str(EXE), str(PARIS), "--entry", str(entry), "--fid",
                                     f"{fid:016x}", "--len", "0", "--out", str(target)],
                                    capture_output=True, text=True)
            if result.returncode != 0:
                print(f"\n{label}: dump failed")
                continue
        payload = target.read_bytes()
        hits = []
        for offset in range(0, len(payload) - 3, 2):
            value = struct.unpack_from("<I", payload, offset)[0]
            name = table.get(value)
            if name:
                hits.append((offset, value, name))
        print(f"\n{label}  ({len(payload)} bytes)  named u32 keys: {len(hits)}")
        for offset, value, name in hits[:14]:
            print(f"   +{offset:5d} (mod4={offset % 4}) {value:08x}  {name}")


if __name__ == "__main__":
    main()
