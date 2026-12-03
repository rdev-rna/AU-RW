"""Inventory ACU's combat-related resources from the extracted game file list.

Before promising a combat mod, establish what combat is made of: which assets exist, how
many, under which type ids, and which containers hold them. Names come from
AnvilToolkit's Unity.gfl (tools/acu_gfl_names.py); type ids are the entry's extension tag.
"""
import collections
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\AU-RW")
FILES = ROOT / "local/acu-file-list.json"

GROUPS = {
    "combat": r"combat|fight|melee|brawl",
    "attack": r"attack|strike|swing|slash|stab|thrust",
    "defence": r"parry|block|dodge|evade|counter|guard|riposte",
    "hit-reaction": r"hit|damage|impact|stagger|knock|flinch|recoil",
    "finisher": r"finisher|takedown|assassinat|execution|ground_kill|killmove",
    "weapon": r"weapon|sword|blade|axe|spear|rifle|pistol|musket",
    "sync-blend": r"sync|blend|transition|additive|layer_",
}


def main():
    files = json.loads(FILES.read_text(encoding="utf-8"))
    print(f"named resources: {len(files)}\n")
    for label, pattern in GROUPS.items():
        rx = re.compile(pattern, re.I)
        hits = [(key, value) for key, value in files.items() if rx.search(value["name"])]
        types = collections.Counter(value["tag"] for _, value in hits)
        containers = collections.Counter(value["data"] for _, value in hits)
        print(f"{label:13s} {len(hits):6d} resources")
        for type_id, count in types.most_common(6):
            print(f"    type {type_id:>11} ({int(type_id) & 0xFFFFFFFF:08x})  x{count}")
        for container, count in containers.most_common(4):
            print(f"    under {container[:44]:44s} x{count}")
        for key, value in hits[:5]:
            print(f"      {key}  {value['name'][:56]}  [{value['forge'][:26]}/{value['data'][:20]}]")
        print()


if __name__ == "__main__":
    main()
