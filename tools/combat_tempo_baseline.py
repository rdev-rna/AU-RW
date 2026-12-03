"""Baseline: measure combat animation clip durations from the census already on disk.

The tempo oracle needs numbers before anything is changed. This resolves named combat
clips to their archive entries (via the DataPC census), decodes them with
`acu-animation-audit`, and reports each clip's duration.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\AU-RW")
GAME = Path(r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Assassin's Creed Unity")
ARCHIVE = GAME / "DataPC.forge"
CENSUS = ROOT / "local/scan-datapc/entries.jsonl"
FILES = ROOT / "local/acu-file-list.json"
AUDIT = ROOT / "acu-rs/target/debug/acu-animation-audit.exe"
WORK = ROOT / "local/combat-tempo"
PATTERN = re.compile(sys.argv[1] if len(sys.argv) > 1 else r"attack|melee|parry|dodge|strike", re.I)
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 6


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    files = json.loads(FILES.read_text(encoding="utf-8"))
    wanted = {key: value for key, value in files.items()
              if int(value["tag"]) == 0x0FA3067F
              and value["forge"] == "DataPC"
              and PATTERN.search(value["name"])}
    print(f"combat clips in DataPC matching {PATTERN.pattern!r}: {len(wanted)}")

    # resource id -> entry, from the census
    entries = {}
    keys = set(wanted)
    with CENSUS.open(encoding="utf-8") as stream:
        for line in stream:
            if not any(k in line for k in keys):
                continue
            record = json.loads(line)
            for resource in record.get("resources") or []:
                if resource["file_id"] in wanted:
                    entries[resource["file_id"]] = record["entry"]["index"]
    print(f"resolved {len(entries)} of {len(wanted)} to entries")

    rows = []
    for key, entry in list(entries.items())[:LIMIT]:
        out = WORK / f"{key}.jsonl"
        result = subprocess.run([str(AUDIT), str(ARCHIVE), str(entry), str(out)],
                                capture_output=True, text=True)
        if result.returncode != 0:
            print(f"  {key} entry {entry}: audit failed: {result.stderr.strip()[:100]}")
            continue
        clips = []
        if out.exists():
            for line in out.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    clips.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        name = wanted[key]["name"]
        for clip in clips[:3]:
            rows.append((name, key, entry, clip))
    print(f"\n{'clip':52s} {'dur(s)':>9s} {'tracks':>7s} {'events':>7s}")
    durations = []
    for name, key, entry, clip in rows[:LIMIT]:
        duration = clip.get("duration")
        tracks = clip.get("tracks") or []
        events = sum(1 for t in tracks if t.get("channel") == "event")
        if isinstance(duration, (int, float)):
            durations.append(duration)
        print(f"{name[:52]:52s} {duration if duration is None else round(duration, 4)!s:>9s} "
              f"{len(tracks):>7d} {events:>7d}")
    if durations:
        ordered = sorted(durations)
        middle = ordered[len(ordered) // 2]
        print(f"\nclips measured: {len(durations)}  min {min(durations):.4f}s  "
              f"median {middle:.4f}s  max {max(durations):.4f}s  "
              f"mean {sum(durations) / len(durations):.4f}s")
        print("tempo oracle: these durations are the baseline; a change is proven by "
              "re-measuring the same clips and by a fixed-input in-game frame count.")


if __name__ == "__main__":
    main()
