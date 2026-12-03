"""Descriptor-table / type-id reconciliation probes (P0-4).

Reads the unpacked runtime image directly (``local/dump/ACU_dump.raw``, which is
``image_size`` bytes and whose RVA == file offset) so that no IDA round trip is
needed for byte-level probing.

Subcommands
-----------
  probe     Locate every known type id in the image, and dump aligned windows
            around the descriptor table so its record layout can be inferred.
  counts    Three-way counts: descriptor entries vs asset_index ``type_label``
            vs ``local/scan-paris/summary.json``.
  reconcile Write ``local/symbols/type_ids.jsonl`` once the layout is settled.

No hardware/IDA dependency; nothing is written to the IDB.
"""

import argparse
import json
import os
import sqlite3
import struct
import sys

# Known type ids and their proven meaning (docs/HANDOFF-FULL-RE.md §2.1).
KNOWN = {
    "ac2bbf68": "GridCellDataBlock",
    "0984415e": "Entity",
    "51dc6b80": "LODSelector",
    "415d9568": "WorldMesh",
    "85c817c3": "Material",
    "d70e6670": "TextureSet",
    "3f742d26": "EntityGroup",
    "ec658d29": "group boundary tag",
    "b22b3e61": "Havok collision component",
    "a2b7e917": "TextureMap",
    "651b5aa3": "ACU_Worlds",
    "6caecc37": "GameWorld_Tree",
}

TABLE_RVA = 0x4E9C800


def words(data, start, count):
    return struct.unpack_from("<%dI" % count, data, start)


def probe(image_path, table=TABLE_RVA, span=0x2000):
    data = open(image_path, "rb").read()
    print("image=%s size=%d (0x%x)" % (image_path, len(data), len(data)))

    print("\n== known type id occurrences in the whole image ==")
    for tid in KNOWN:
        needle = bytes.fromhex(tid)[::-1]  # u32 little-endian
        hits = []
        pos = 0
        while True:
            pos = data.find(needle, pos)
            if pos < 0:
                break
            hits.append(pos)
            pos += 1
        near = [h for h in hits if abs(h - table) <= 0x40000]
        print("%s  total=%3d  near_table=%s" % (tid, len(hits), [hex(h) for h in near]))

    print("\n== aligned window around the table head 0x%x ==" % table)
    for base in range(table, table + 0x100, 0x10):
        w4 = words(data, base, 4)
        w8 = struct.unpack_from("<2Q", data, base)
        print("%08x  u32:%08x %08x %08x %08x  u64:%016x %016x" % (
            base, w4[0], w4[1], w4[2], w4[3], w8[0], w8[1]))

    print("\n== masked search: u64 entries equal to 0x140000000+rva ==")
    for base in range(table, table + 0x400, 8):
        v = struct.unpack_from("<Q", data, base)[0]
        if 0x140000000 <= v < 0x140000000 + len(data):
            print("%08x  -> 0x%x (rva 0x%x, +%d bytes from table)" % (
                base, v, v - 0x140000000, base - table))


def dump(image_path, start, length):
    data = open(image_path, "rb").read()
    end = min(start + length, len(data))
    for base in range(start, end, 16):
        chunk = data[base:base + 16]
        ws = struct.unpack_from("<4I", chunk.ljust(16, b"\0"))
        ascii_ = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print("%08x  %08x %08x %08x %08x  %s" % (base, ws[0], ws[1], ws[2], ws[3], ascii_))


def load_ids(repo):
    db = os.path.join(repo, "local", "asset_index.sqlite")
    con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    labels = {r[0]: {"label": r[1], "category": r[2], "confidence": r[3]}
              for r in con.execute("SELECT type_id, label, category, confidence FROM type_label")}
    con.close()
    scan_path = os.path.join(repo, "local", "scan-paris", "summary.json")
    scan = set(json.load(open(scan_path))["types"])
    return labels, scan


def reconcile(image_path, repo):
    """Three-way type-id reconciliation by set membership, not record semantics.

    .data spans RVA 0x39c0000..0x527f000 (from the exe section table); the
    descriptor table base is 0x4ea3810 (pointer at qword_4E9C800 = 0x144ea3810).
    """
    data = open(image_path, "rb").read()
    data_start, data_end = 0x39C0000, 0x527F000
    labels, scan = load_ids(repo)
    ids = {int(k, 16) for k in labels}

    hits = []
    for off in range(data_start, min(data_end, len(data)), 4):
        v = struct.unpack_from("<I", data, off)[0]
        if v in ids:
            hits.append((off, v))
    hits.sort()

    deltas = [b[0] - a[0] for a, b in zip(hits, hits[1:])]
    from collections import Counter
    delta_hist = Counter(deltas).most_common(8)
    found = {v for _, v in hits}

    print(json.dumps({
        "type_label_ids": len(ids),
        "scan_paris_ids": len(scan),
        "scan_ids_in_index": len(scan & {k for k in labels}),
        "scan_ids_not_in_index": sorted(scan - set(labels))[:10],
        "index_ids_absent_from_scan": len(set(labels) - scan),
        "index_ids_found_in_data": len(found),
        "index_ids_missing_from_data": len(ids - found),
        "hits": len(hits),
        "first_hit": hex(hits[0][0]) if hits else None,
        "last_hit": hex(hits[-1][0]) if hits else None,
        "top_deltas": [["0x%x" % d, n] for d, n in delta_hist],
    }, indent=2))

    # Enumerate records at the modal stride, using the modal id offset.
    if hits:
        stride = delta_hist[0][0]
        modal_off = Counter(off % stride for off, _ in hits).most_common(1)[0][0]
        records = []
        for off in range(data_start + modal_off, min(data_end, len(data)), stride):
            v = struct.unpack_from("<I", data, off)[0]
            if v:
                records.append((off, v))
        rids = {v for _, v in records}
        print(json.dumps({
            "stride": hex(stride),
            "id_offset_in_record": hex(modal_off),
            "records_nonzero": len(records),
            "distinct_record_ids": len(rids),
            "record_ids_in_index": len(rids & ids),
            "record_ids_not_in_index": len(rids - ids),
            "record_ids_in_scan": len(rids & scan),
            "sample_unknown_ids": ["%08x" % v for v in list(sorted(rids - ids))[:15]],
        }, indent=2))


def table(image_path, repo, base=0x4EA3810, end=0x527F000):
    """Bound the 0x38-stride descriptor table at ``base`` and count its slots."""
    data = open(image_path, "rb").read()
    labels, scan = load_ids(repo)
    ids = {int(k, 16) for k in labels}
    stride = 0x38

    hits = []
    for off in range(base, min(end, len(data)), 4):
        if struct.unpack_from("<I", data, off)[0] in ids:
            hits.append(off)

    from collections import Counter
    mod_hist = Counter((off - base) % stride for off in hits).most_common(6)
    print("hits in region:", len(hits))
    print("offset-in-record histogram:", [["0x%x" % k, n] for k, n in mod_hist])

    for k, n in mod_hist[:3]:
        slots = sorted(off for off in hits if (off - base) % stride == k)
        runs, run = 0, 0
        prev = None
        for off in slots:
            run = run + 1 if prev is not None and off - prev == stride else 1
            runs = max(runs, run)
            prev = off
        print(json.dumps({
            "record_offset": hex(k),
            "matched_slots": len(slots),
            "first": hex(slots[0]),
            "last": hex(slots[-1]),
            "span": hex(slots[-1] - slots[0] + stride),
            "longest_consecutive_run": runs,
            "distinct_ids": len({struct.unpack_from("<I", data, o)[0] for o in slots}),
        }))

    # Enumerate every record of the modal layout and read the id field.
    k = mod_hist[0][0]
    recs = []
    for off in range(base + k, min(end, len(data)) - 3, stride):
        v = struct.unpack_from("<I", data, off)[0]
        recs.append((off, v))
    rids = {v for _, v in recs if v}
    print(json.dumps({
        "stride": hex(stride),
        "id_field_offset": hex(k),
        "records_scanned": len(recs),
        "records_nonzero": len(rids),
        "in_index_484": len(rids & ids),
        "in_scan_134": len(rids & scan),
        "not_in_index": len(rids - ids),
        "ids_missing_from_table": len(ids - rids),
    }))


def load(repo, db_path):
    """Populate the registry's type_id table from the asset index (P0-4).

    Only fields the index actually measures are written; ``size`` and
    ``reader_rva`` stay NULL because the descriptor layout is not decoded yet
    (ACU-RE-0040 §7). Writing a guess here would poison W1.
    """
    labels, scan = load_ids(repo)
    db = os.path.join(repo, "local", "asset_index.sqlite")
    con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    rows = con.execute("SELECT type_id, label, category, confidence, rows, named_rows "
                       "FROM type_label").fetchall()
    con.close()

    reg = sqlite3.connect(db_path)
    reg.execute("PRAGMA journal_mode=WAL")
    reg.execute("DELETE FROM type_id")
    n_scan = 0
    for tid, label, category, confidence, n_rows, named in rows:
        in_scan = tid in scan
        n_scan += in_scan
        reg.execute(
            "INSERT OR REPLACE INTO type_id (id_hex, name, size, reader_rva, index_count, "
            "scan_count, evidence) VALUES (?,?,?,?,?,?,?)",
            (tid, label, None, None, n_rows, 1 if in_scan else 0,
             "asset_index.sqlite type_label (confidence=%s, category=%s, named_rows=%s); "
             "scan_count from local/scan-paris/summary.json" % (confidence, category, named)))
    reg.commit()
    total = reg.execute("SELECT COUNT(*) FROM type_id").fetchone()[0]
    miss_ev = reg.execute("SELECT COUNT(*) FROM type_id WHERE evidence IS NULL").fetchone()[0]
    reg.close()
    print(json.dumps({
        "type_id_rows": total,
        "in_paris_scan": n_scan,
        "not_in_paris_scan": total - n_scan,
        "missing_evidence": miss_ev,
        "size_known": 0,
        "reader_known": 0,
        "note": "size/reader_rva are NULL: descriptor layout is not decoded (ACU-RE-0040 §7)",
    }, indent=2))


def counts(repo, image_path):
    db = os.path.join(repo, "local", "asset_index.sqlite")
    uri = "file:%s?mode=ro" % db.replace("\\", "/")
    con = sqlite3.connect(uri, uri=True)
    labels = con.execute("SELECT COUNT(*) FROM type_label").fetchone()[0]
    res_types = con.execute("SELECT COUNT(DISTINCT type_id) FROM resource").fetchone()[0]
    con.close()

    scan_path = os.path.join(repo, "local", "scan-paris", "summary.json")
    scan_types = json.load(open(scan_path))["types"]

    print(json.dumps({
        "type_label_rows": labels,
        "resource_distinct_type_ids": res_types,
        "scan_types": len(scan_types),
        "scan_serial_sha": os.path.getsize(image_path),
    }, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=r"C:\Users\Administrator\AU-RW")
    ap.add_argument("--image", default=None)
    ap.add_argument("--table", type=lambda x: int(x, 0), default=TABLE_RVA)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("probe")
    sub.add_parser("counts")
    sub.add_parser("reconcile")
    sub.add_parser("load")
    d = sub.add_parser("dump")
    d.add_argument("--start", type=lambda x: int(x, 0), required=True)
    d.add_argument("--len", type=lambda x: int(x, 0), default=0x100)
    args = ap.parse_args()
    image = args.image or os.path.join(args.repo, "local", "dump", "ACU_dump.raw")
    if args.cmd == "probe":
        probe(image, args.table)
    elif args.cmd == "counts":
        counts(args.repo, image)
    elif args.cmd == "reconcile":
        reconcile(image, args.repo)
    elif args.cmd == "load":
        load(args.repo, os.path.join(args.repo, "local", "symbols", "acu_symbols.sqlite"))
    elif args.cmd == "dump":
        dump(image, args.start, args.len)


if __name__ == "__main__":
    main()
