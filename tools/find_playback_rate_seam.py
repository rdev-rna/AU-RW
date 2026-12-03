"""Find the animation playback-rate seam statically (AC4 project rule 13 + rule 11).

Rule 13: resolve every hash with the dictionary before calling it unknown. Rule 11: query
what is already extracted before commissioning RE. So: ask the 820k AnvilNext dictionary
which *names* look like a playback rate, then ask the 217,041-file pseudocode corpus which
functions reference those hashes as literals. A hit names the seam and its readers without
touching the game.
"""
import re
import struct
import sys
from pathlib import Path

DICT = Path(r"D:\AC4-RE\ac4tweaker\hashes\Hashes.hl")
CORPUS = Path(r"C:\Users\Administrator\acu-movement-rs\decomp_all")
PATTERN = re.compile(sys.argv[1] if len(sys.argv) > 1 else
                     r"playback|time_?scale|timescale|play_?speed|speed_?scale|anim.*rate|rate.*anim",
                     re.I)
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 12


def main():
    def load():
        data = DICT.read_bytes()
        count = struct.unpack_from("<I", data, 0)[0]
        offset = 4
        for _ in range(count):
            crc, length = struct.unpack_from("<IH", data, offset)
            name = data[offset + 6:offset + 6 + length].decode("utf-8", "replace")
            offset += 6 + length
            yield crc, name

    print(f"dictionary names matching {PATTERN.pattern!r}:")
    candidates = []
    for crc, name in load():
        if PATTERN.search(name):
            candidates.append((crc, name))
    print(f"  {len(candidates)} candidates")
    for crc, name in candidates[:40]:
        print(f"    {crc:08x}  {name}")

    # Which candidates are referenced as a literal by corpus code?
    if not candidates:
        return
    wanted = {}
    for crc, name in candidates[:60]:
        wanted[f"{crc:08x}"] = name
        wanted[str(crc)] = name          # decimal, how immediates often appear
    found = {}
    scanned = 0
    for path in CORPUS.glob("*.c"):
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        low = text.lower()
        for key, name in wanted.items():
            if key in low:
                found.setdefault(name, []).append((path.stem, key))
        if len(found) >= LIMIT:
            break
    print(f"\ncorpus files scanned: {scanned}")
    print(f"candidates referenced by code: {len(found)}")
    for name, hits in list(found.items())[:LIMIT]:
        print(f"  {name[:44]:44s} {len(hits)} hit(s): "
              + ", ".join(f"{va} ({key})" for va, key in hits[:3]))


if __name__ == "__main__":
    main()
