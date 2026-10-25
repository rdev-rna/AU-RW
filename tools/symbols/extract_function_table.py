"""Extract a function's literal table (and optional switch case->name pairs) exactly.

Two modes, both authoritative for the function (not host-attributed):

  strings  walk the function's instructions and collect the string literals it
           references -- the same test the census uses, but scoped to one
           function, so shared literals are not attributed to a neighbour.
  switch   decompile and parse `case N: ... "Literal"` blocks, giving the
           id -> name mapping a dispatcher implements.

Runs headless inside IDA on a *copy* of the IDB (the live one may be held open by
the MCP server, ACU-RE-0043 O7):

    $env:ACU_TABLE_TARGETS = '[{"rva":"0x22f8420","mode":"strings","out":"..."}]'
    & idat.exe -A -S"<repo>\\tools\\symbols\\extract_function_table.py" -L"log" "<copy>.i64"
"""

import json
import os
import re
import time

import ida_auto
import ida_bytes
import ida_funcs
import ida_hexrays
import ida_nalt
import idautils

TARGETS = os.environ.get("ACU_TABLE_TARGETS")
SUMMARY = os.environ.get("ACU_TABLE_SUMMARY") or r"E:\acu-census\table-summary.json"

_is_strlit = getattr(ida_nalt, "is_strlit", None) or getattr(ida_bytes, "is_strlit")


def function_strings(start):
    rows = []
    seen = set()
    for head in idautils.FuncItems(start):
        for tgt in idautils.DataRefsFrom(head):
            if tgt in seen:
                continue
            try:
                if not _is_strlit(ida_bytes.get_full_flags(tgt)):
                    continue
            except Exception:
                continue
            seen.add(tgt)
            try:
                length = ida_bytes.get_item_size(tgt)
                strtype = ida_nalt.get_str_type(tgt)
                si = ida_bytes.get_strlit_contents(tgt, length, strtype)
            except Exception:
                si = None
            text = None
            if si is not None:
                try:
                    text = si.decode("utf-8", "backslashreplace")
                except Exception:
                    text = repr(si)
            rows.append({"index": len(rows), "rva": "%08x" % tgt, "name": text})
    return rows


CASE_RE = re.compile(r"\bcase\s+(0x[0-9A-Fa-f]+|\d+)u?\s*:")
STR_RE = re.compile(r'"((?:[^"\\]|\\.){2,})"')


def call_rows_any(start):
    """Every `<callee>(a1, a2, <int>, <ptr>, '<name>'` call, with its callee."""
    if not ida_hexrays.init_hexrays_plugin():
        return [], "hexrays unavailable"
    try:
        cf = ida_hexrays.decompile(start)
    except Exception as exc:
        return [], "decompile failed: %s" % exc
    if cf is None:
        return [], "decompile returned None"
    text = str(cf)
    pat = re.compile(
        r"([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*a1\s*,\s*a2\s*,\s*(\d+)\s*,"
        r"\s*(?:\(unsigned int\))?\s*&?\s*([0-9A-Za-z_]+)\s*,"
        r"\s*(?:\(unsigned int\))?\s*['\"]([^'\"]+)['\"]")
    rows = []
    for i, m in enumerate(pat.finditer(text)):
        rows.append({"index": i, "callee": m.group(1), "size": int(m.group(2)),
                     "ptr": m.group(3), "name": m.group(4)})
    return rows, "%d registration-shaped calls" % len(rows)


def call_rows(start, callee):
    """Extract `<callee>(a1, a2, <int>, <ptr>, '<name>', ...)` rows.

    This is the shape of a static registration chain (ACU-RE-0043: the shader
    technique table). Returns the int operand, the pointer operand and the
    quoted name, in code order.
    """
    if not ida_hexrays.init_hexrays_plugin():
        return [], "hexrays unavailable"
    try:
        cf = ida_hexrays.decompile(start)
    except Exception as exc:
        return [], "decompile failed: %s" % exc
    if cf is None:
        return [], "decompile returned None"
    text = str(cf)
    pat = re.compile(
        re.escape(callee) +
        r"\(\s*a1\s*,\s*a2\s*,\s*(\d+)\s*,\s*(?:\(unsigned int\))?\s*&?\s*([0-9A-Za-z_]+)\s*,"
        r"\s*(?:\(unsigned int\))?\s*['\"]([^'\"]+)['\"]")
    rows = []
    for i, m in enumerate(pat.finditer(text)):
        rows.append({"index": i, "size": int(m.group(1)), "ptr": m.group(2), "name": m.group(3)})
    return rows, "%d calls matched" % len(rows)


def switch_pairs(start):
    """Parse `case N:` blocks of the decompiled function; first string wins."""
    if not ida_hexrays.init_hexrays_plugin():
        return [], "hexrays unavailable"
    try:
        cf = ida_hexrays.decompile(start)
    except Exception as exc:
        return [], "decompile failed: %s" % exc
    if cf is None:
        return [], "decompile returned None"
    text = str(cf)
    hits = list(CASE_RE.finditer(text))
    rows = []
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        block = text[m.end():end]
        sm = STR_RE.search(block)
        if not sm:
            continue
        raw = sm.group(1).replace('\\"', '"').replace("\\\\", "\\")
        cid = int(m.group(1), 0)
        rows.append({"case": cid, "name": raw})
    return rows, "%d case labels, %d with a string" % (len(hits), len(rows))


def main():
    ida_auto.auto_wait()
    targets = json.loads(TARGETS)
    summary = {"targets": [], "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    for t in targets:
        start = int(t["rva"], 16)
        f = ida_funcs.get_func(start)
        entry = {"rva": t["rva"], "mode": t["mode"], "exists": f is not None,
                 "size": (f.end_ea - f.start_ea) if f else 0}
        if f is None:
            summary["targets"].append(entry)
            continue
        if t["mode"] == "strings":
            rows = function_strings(start)
            entry["literals"] = len(rows)
            entry["unique"] = len({r["name"] for r in rows})
        elif t["mode"] == "calls":
            rows, note = call_rows(start, t["callee"])
            entry["rows"] = len(rows)
            entry["note"] = note
        elif t["mode"] == "calls_any":
            rows, note = call_rows_any(start)
            entry["rows"] = len(rows)
            entry["note"] = note
        else:
            rows, note = switch_pairs(start)
            entry["pairs"] = len(rows)
            entry["note"] = note
        with open(t["out"], "w", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        entry["out"] = t["out"]
        summary["targets"].append(entry)
        print("TABLE %s %s -> %s" % (t["rva"], t["mode"], json.dumps(entry)))
    with open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print("TABLE_DONE " + json.dumps(summary["targets"]))


main()
