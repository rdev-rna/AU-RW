"""Query everything this machine already knows about Assassin's Creed Unity.

The AC4 sibling project learned this the hard way (ops/RULES-RE.md rule 11): three
"impossible" verdicts were produced by searching the binary for a shape while the answer
sat in artifacts already extracted. For Unity the artifacts are:

  * a complete per-function pseudocode corpus: 217,041 files, `decomp_all/<VA>.c`
  * an 820,037-entry crc32(name) -> name dictionary (AnvilNext, shared with AC4/Rogue)
  * 54 findings docs and ~90 tools in the AU-RW repository
  * a local table of the 134 Paris resource type ids resolved against that dictionary

Query any of them before commissioning new reverse engineering or writing a negative.

Usage:
  py -3.14 tools/acu_known.py <term> [--limit N] [--json] [--no-corpus]
    <term> may be: a name / substring, a 0x-prefixed VA, a 16-digit file id,
    an 8-hex type id or a decimal hash.

Examples:
  py -3.14 tools/acu_known.py Parkour
  py -3.14 tools/acu_known.py 415d9568
  py -3.14 tools/acu_known.py 0x140177c40
  py -3.14 tools/acu_known.py NetProtocol --limit 30
"""
import argparse
import json
import re
import struct
import sys
import zlib
from pathlib import Path

AU = Path(r"C:\Users\Administrator\AU-RW")
DICT = Path(r"D:\AC4-RE\ac4tweaker\hashes\Hashes.hl")
CORPUS = Path(r"C:\Users\Administrator\acu-movement-rs\decomp_all")
TYPES = AU / "local/acu-types-named-from-dict.json"
FILE_LIST = AU / "local/acu-file-list.json"
FINDINGS = AU / "docs/findings"
STATUS = AU / "docs/status"

HEX = re.compile(r"^(?:0x)?[0-9a-fA-F]{1,16}$")
HEADER = re.compile(r"^//\s*(0x[0-9a-fA-F]+)\s+(\S+)\s+size=(\d+)")


def load_dictionary():
    """crc32 -> name, read once."""
    if not DICT.exists():
        return {}
    data = DICT.read_bytes()
    count = struct.unpack_from("<I", data, 0)[0]
    offset, table = 4, {}
    for _ in range(count):
        crc, length = struct.unpack_from("<IH", data, offset)
        name = data[offset + 6:offset + 6 + length].decode("utf-8", "replace")
        offset += 6 + length
        table.setdefault(f"{crc:08x}", []).append(name)
    return table


def load_types():
    if not TYPES.exists():
        return {}
    payload = json.loads(TYPES.read_text(encoding="utf-8"))
    out = {}
    for row in payload.get("named", []) + payload.get("unnamed", []):
        out[row["type_id"]] = {"names": row.get("names", []), "count": row["count"]}
    return out


def load_file_list():
    """AnvilToolkit's Unity.gfl, extracted by tools/acu_gfl_names.py: id -> name/type/cell."""
    if not FILE_LIST.exists():
        return {}
    return json.loads(FILE_LIST.read_text(encoding="utf-8"))


def classify(term):
    """What kind of thing did the user type?"""
    text = term.strip()
    if not HEX.match(text):
        return {}
    value = int(text, 16) if text.lower().startswith("0x") else None
    if text.lower().startswith("0x") and len(text) > 10:
        return {"va": text.lower()}
    if len(text) == 16:
        return {"file_id": text.lower()}
    if len(text) == 8:
        return {"type_id": text.lower()}
    if value is not None and value > 0xFFFFFFFF:
        return {"va": f"0x{value:x}"}
    return {"hash": f"{int(text, 16):08x}"}


def corpus_for_va(va, limit=1):
    """Read the pseudocode file for a VA, if it exists."""
    name = f"{va.lower().removeprefix('0x').lstrip('0') or '0'}.c"
    candidate = CORPUS / name
    if not candidate.exists():
        # corpus names are the VA without leading zeros beyond 8 digits
        for guess in {f"{int(va, 16):x}.c", f"{int(va, 16):08x}.c"}:
            if (CORPUS / guess).exists():
                candidate = CORPUS / guess
                break
    if not candidate.exists():
        return None
    text = candidate.read_text(encoding="utf-8", errors="replace").splitlines()
    return {"path": str(candidate), "lines": len(text),
            "head": text[:min(limit + 12, 24)]}


def grep_corpus(term, limit):
    """Find the term in the corpus. Names are VAs, so this is a content grep."""
    hits = []
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    files = 0
    for path in CORPUS.glob("*.c"):
        files += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if pattern.search(line):
                hits.append({"file": path.name, "line": number, "text": line.strip()[:180]})
                break
        if len(hits) >= limit:
            break
    return hits, files


def grep_docs(term, limit):
    hits = []
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    for root in (FINDINGS, STATUS):
        if not root.exists():
            continue
        for path in sorted(root.glob("*.md")):
            for number, line in enumerate(
                    path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if pattern.search(line):
                    hits.append({"file": path.name, "line": number, "text": line.strip()[:180]})
                    break
            if len(hits) >= limit:
                return hits
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("term")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-corpus", action="store_true")
    args = parser.parse_args()

    report = {"term": args.term, "kind": classify(args.term)}

    table = load_dictionary()
    types = load_types()
    files = load_file_list()
    report["dictionary_entries"] = sum(len(v) for v in table.values())
    report["types_known"] = len(types)
    report["named_resources"] = len(files)

    kind = report["kind"]
    if "type_id" in kind:
        tid = kind["type_id"]
        report["type_id"] = {"id": tid, "dictionary": table.get(tid, []),
                             "paris": types.get(tid)}
    if "file_id" in kind:
        fid = kind["file_id"]
        report["file_id"] = {"id": fid, "dictionary": table.get(fid[-8:], []),
                             "resource": files.get(fid),
                             "paris": types.get(fid[-8:])}
    if "hash" in kind:
        h = kind["hash"]
        report["hash"] = {"id": h, "dictionary": table.get(h, []), "paris": types.get(h)}
    if "va" in kind:
        report["va"] = {"address": kind["va"],
                        "crc_of_low32": table.get(f"{int(kind['va'], 16) & 0xFFFFFFFF:08x}", []),
                        "corpus": corpus_for_va(kind["va"])}
    if kind.get("type_id") is None and "va" not in kind:
        crc = f"{zlib.crc32(args.term.encode()) & 0xFFFFFFFF:08x}"
        report["crc32_of_term"] = {"crc32": crc, "dictionary": table.get(crc, []),
                                   "paris": types.get(crc)}

    report["docs"] = grep_docs(args.term, args.limit)
    if not args.no_corpus and "va" not in kind:
        hits, files = grep_corpus(args.term, args.limit)
        report["corpus"] = {"files_scanned": files, "hits": hits}

    if args.json:
        print(json.dumps(report, indent=1))
        return
    print(f"term: {args.term}   kind: {kind}")
    print(f"dictionary: {report['dictionary_entries']} entries | paris types known: {report['types_known']}")
    for key in ("type_id", "file_id", "hash", "va", "crc32_of_term"):
        if key in report:
            print(f"\n[{key}] {json.dumps(report[key], indent=1)[:1200]}")
    print(f"\n[docs] {len(report['docs'])} files")
    for hit in report["docs"][:args.limit]:
        print(f"   {hit['file']}:{hit['line']}  {hit['text'][:120]}")
    if "corpus" in report:
        print(f"\n[corpus] scanned {report['corpus']['files_scanned']} files, "
              f"{len(report['corpus']['hits'])} hits")
        for hit in report["corpus"]["hits"]:
            print(f"   {hit['file']}:{hit['line']}  {hit['text'][:120]}")


if __name__ == "__main__":
    main()
