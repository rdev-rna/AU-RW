"""Land the PE export table + the exported vtable into the registry, then emit the IDA batch.

The on-disk `ACU.exe` exports 12 real symbols (a 13th name entry decodes into
packed bytes and has function RVA 0). Every non-zero export RVA is an IDB
function start except the vftable, which is a data symbol. The export table is
the binary's own symbol table, so it is a *self-identifying* name source for
this exact build.

Order of operations (the registry is the source of truth, IDA is a mirror):

    ingest.py            # census -> registry (canonical, features)
    names_exports.py     # this tool: names, confidence, evidence, symbols
    rename (MCP)         # apply the emitted batch, dry-run first
    force_recompile      # then re-decompile so pseudocode uses the names
    idb_save             # then re-export the census and diff

Idempotent: re-running after a re-ingest restores the same rows.

Usage
-----
    py -3 tools/symbols/names_exports.py [--dry-run] [--batch PATH]
"""

import argparse
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pe_surface  # noqa: E402

IMAGE = pe_surface.DEFAULT_IMAGE
EXE_SHA256 = "748abdc6456397fe7d8080f975f2a5ed3123bce548e7bf1c68b23f47e8b27e40"
FINDING = "ACU-RE-0041"
FUNCS = r"local\symbols\functions.jsonl"
DB = r"local\symbols\acu_symbols.sqlite"

# Mangled MSVC export -> (registry name, role). Anything absent keeps its export
# spelling verbatim (the rest are C-linkage free functions).
CPP = {
    "??0GraphicLibFacade@scimitar@@QEAA@AEBV01@@Z":
        ("scimitar::GraphicLibFacade::GraphicLibFacade", "ctor"),
    "??0GraphicLibFacade@scimitar@@QEAA@XZ":
        ("scimitar::GraphicLibFacade::GraphicLibFacade", "ctor"),
    "??1GraphicLibFacade@scimitar@@UEAA@XZ":
        ("scimitar::GraphicLibFacade::~GraphicLibFacade", "dtor"),
    "??4GraphicLibFacade@scimitar@@QEAAAEAV01@AEBV01@@Z":
        ("scimitar::GraphicLibFacade::operator=", "operator"),
    "??_7GraphicLibFacade@scimitar@@6B@":
        ("scimitar::GraphicLibFacade::vftable", "vtable"),
}

VFTABLE_RVA = 0x30188B0
VFTABLE_ALIAS = "??_7GraphicLibFacade@scimitar@@6B@"
VFTABLE_EVIDENCE = ("export %s @ RVA 0x%08x (PE export dir RVA 0x7549148, ACU.exe sha256 %s); "
                    "acu_gfx_facade_impl_deleting_destructor (sub_1CBC660) stores &vftable at "
                    "0x1cbc6c0. No RTTI: the qword at vf-8 is a .text code pointer (ACU-RE-0042 O5)")

# slot offset -> (target rva, note). Read from the image: 3 slots then a null.
SLOTS = [
    (0x00, 0x1CBC660, "slot 0 is the MSVC deleting destructor: it tests the delete flag, "
                      "re-stores &vftable and returns object-1"),
    (0x08, 0x28F566C, "virtual method; slot 0x10 is folded to the same target"),
    (0x10, 0x28F566C, "same target as slot 0x08"),
]


def census_rows(path, wanted):
    found = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            rva = int(row["rva"], 16)
            if rva in wanted:
                found[rva] = row
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=IMAGE)
    ap.add_argument("--functions", default=FUNCS)
    ap.add_argument("--db", default=DB)
    ap.add_argument("--batch", default=r"local\symbols\rename-batch.txt")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pe = pe_surface.parse(args.image)
    export_dir_rva = int(pe["exports"]["rva"], 16)
    entries = [e for e in pe["exports"]["entries"] if e["rva"] and int(e["rva"], 16)]

    slot_targets = sorted({t for _, t, _ in SLOTS})
    rows = census_rows(args.functions, {int(e["rva"], 16) for e in entries} | set(slot_targets))

    functions = []          # rows to write into `function`
    symbols = []            # rows to write into `symbol`
    for e in entries:
        rva = int(e["rva"], 16)
        if rva == VFTABLE_RVA:
            continue                                     # data symbol, handled below
        name, role = CPP.get(e["name"], (e["name"], "export"))
        functions.append({
            "rva": rva, "name": name, "role": role, "alias": e["name"],
            "evidence": ("PE export table of ACU.exe sha256 %s (export dir RVA 0x%x): "
                         "ordinal %d name %s; RVA 0x%08x is an IDB function start"
                         % (EXE_SHA256, export_dir_rva, e["ordinal"], e["name"], rva)),
            "ida_name": e["name"] if e["name"].startswith("??") else name,
        })
        symbols.append({"kind": "export", "rva": rva, "name": name, "alias": e["name"],
                        "evidence": functions[-1]["evidence"]})

    for off, target, note in SLOTS:
        slot_name = "scimitar::GraphicLibFacade::virtual_0x%02x" % off
        ev = ("vftable RVA 0x%08x slot +0x%02x -> RVA 0x%08x; %s; corroborated by the "
              "decompile of 0x1cbc660" % (VFTABLE_RVA, off, target, note))
        if all(f["rva"] != target for f in functions):
            # first (lowest) slot offset owns the function name; later slots alias it
            functions.append({"rva": target, "name": slot_name, "role": "virtual",
                              "alias": None, "evidence": ev, "ida_name": slot_name})
        symbols.append({"kind": "slot", "rva": target, "name": slot_name,
                        "alias": "vftable+0x%02x" % off, "evidence": ev})

    print("exports: %d functions, %d names, %d with a non-zero RVA"
          % (pe["exports"]["count_functions"], pe["exports"]["count_names"], len(entries)))
    for f in functions:
        row = rows.get(f["rva"])
        state = ("IDB start, size %s" % row["size"]) if row else "** NOT AN IDB FUNCTION START **"
        print("  %08x  %-46s %s" % (f["rva"], f["name"], state))
    print("vftable %08x (data): %s" % (VFTABLE_RVA, VFTABLE_ALIAS))

    if args.dry_run:
        print("\n[dry-run] no registry writes")
    else:
        con = sqlite3.connect(args.db)
        con.execute("PRAGMA journal_mode=WAL")
        for f in functions:
            con.execute(
                "UPDATE function SET name=?, confidence=?, role=?, evidence=?, "
                "subsystem='W7' WHERE rva=?",
                (f["name"], "observed", f["role"], f["evidence"], f["rva"]))
        con.execute("DELETE FROM symbol WHERE finding_id=?", (FINDING,))
        for s in symbols:
            con.execute(
                "INSERT INTO symbol (kind, rva, name, alias, confidence, evidence, finding_id) "
                "VALUES (?,?,?,?,?,?,?)",
                (s["kind"], s["rva"], s["name"], s["alias"], "observed", s["evidence"], FINDING))
        con.execute(
            "INSERT INTO symbol (kind, rva, name, alias, confidence, evidence, finding_id) "
            "VALUES ('vtable',?,?,?,?,?,?)",
            (VFTABLE_RVA, CPP[VFTABLE_ALIAS][0], VFTABLE_ALIAS, "corroborated",
             VFTABLE_EVIDENCE % (VFTABLE_ALIAS, VFTABLE_RVA, EXE_SHA256), FINDING))
        con.commit()
        n_named = con.execute("select count(*) from function where name is not null").fetchone()[0]
        con.close()
        print("\nregistry: %d function rows updated, %d symbols, %d named functions total"
              % (len(functions), len(symbols) + 1, n_named))

    # IDA batch: dedupe by address (the two ctors share one folded address).
    batch, seen = [], set()
    for f in functions:
        if f["rva"] in seen:
            continue
        seen.add(f["rva"])
        batch.append("0x%08x %s" % (f["rva"], f["ida_name"]))
    batch.append("0x%08x %s" % (VFTABLE_RVA, VFTABLE_ALIAS))
    os.makedirs(os.path.dirname(args.batch) or ".", exist_ok=True)
    with open(args.batch, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# IDA batch from the PE export table (%s). Apply with MCP rename:\n" % FINDING)
        fh.write("# dry_run first, then apply, then force_recompile, then idb_save.\n")
        fh.write("# 'data' entry: 0x%08x old=unk_30188B0 new=%s\n" % (VFTABLE_RVA, VFTABLE_ALIAS))
        fh.write("\n".join(batch) + "\n")
    print("rename batch -> %s (%d entries)" % (args.batch, len(batch)))


if __name__ == "__main__":
    main()
