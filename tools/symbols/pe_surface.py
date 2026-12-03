"""PE surface of the *on-disk* ACU.exe: exports, imports, and directory map (P0-6).

The runtime dump has no PE header, so IDA reports 0 imports and 0 entry points.
The packed on-disk file still carries its headers and data directories, even
though the four big sections have ``RawSize = 0``. This tool reads the
directories directly and reports, for each one, whether its bytes are
file-backed -- so "0 exports" can be stated as a measurement rather than an
assumption, and an import directory that lives only in virtual space is named
as such instead of silently reported empty.

Usage
-----
    py -3 tools/symbols/pe_surface.py [--image PATH] [--json]
"""

import argparse
import json
import struct

DEFAULT_IMAGE = (r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games"
                 r"\Assassin's Creed Unity\ACU.exe")

DIRS = ["export", "import", "resource", "exception", "certificate", "basereloc",
        "debug", "architecture", "globalptr", "tls", "load_config", "bound_import",
        "iat", "delay_import", "clr", "reserved"]


def parse(path):
    """Parse a PE image and return exports, imports, sections and directory map."""
    data = open(path, "rb").read()
    out = {"image": path, "size": len(data)}

    if data[:2] != b"MZ":
        raise SystemExit("not an MZ image")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise SystemExit("no PE signature at 0x%x" % pe)
    machine, nsec, _, _, _, opt_size, chars = struct.unpack_from("<HHIIIHH", data, pe + 4)
    opt = pe + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    pe32p = magic == 0x20B
    dd_off = opt + (112 if pe32p else 96)
    n_dirs = struct.unpack_from("<I", data, dd_off - 4)[0]

    out["pe_offset"] = hex(pe)
    out["machine"] = hex(machine)
    out["sections"] = nsec
    out["optional_magic"] = hex(magic)
    out["characteristics"] = hex(chars)
    out["number_of_rva_and_sizes"] = n_dirs

    sec_off = opt + opt_size
    sections = []
    for i in range(nsec):
        name, vsize, va, rawsize, rawptr = struct.unpack_from("<8sIIII", data, sec_off + i * 40)
        sections.append({"name": name.rstrip(b"\0").decode("latin-1"),
                         "vsize": vsize, "rva": va, "rawsize": rawsize, "rawptr": rawptr})
    out["section_table"] = sections

    def rva_to_off(rva, need=1):
        for s in sections:
            if s["rva"] <= rva < s["rva"] + max(s["vsize"], s["rawsize"]):
                delta = rva - s["rva"]
                if delta + need <= s["rawsize"]:
                    return s["rawptr"] + delta
                return None          # virtual-only in this section
        if rva < sections[0]["rva"]:
            return rva                # headers are file-backed
        return None

    dirs = {}
    for i in range(min(n_dirs, len(DIRS))):
        rva, size = struct.unpack_from("<II", data, dd_off + i * 8)
        dirs[DIRS[i]] = {"rva": "0x%x" % rva, "size": size,
                         "file_backed": rva_to_off(rva) is not None if (rva or size) else None}
    out["data_directories"] = {k: v for k, v in dirs.items() if v["size"] or v["rva"] != "0x0"}

    # ---- exports ---------------------------------------------------------
    er, es = struct.unpack_from("<II", data, dd_off)
    exports = {"rva": "0x%x" % er, "size": es, "count_functions": 0, "count_names": 0,
               "names": [], "entries": []}
    off = rva_to_off(er, 40) if es else None
    if off is not None:
        (_, _, _, _, name_rva, base, n_funcs, n_names,
         addr_funcs, addr_names, addr_ords) = struct.unpack_from("<IIHHIIIIIII", data, off)
        exports.update({"count_functions": n_funcs, "count_names": n_names,
                        "ordinal_base": base, "dll_name": _cstr(data, rva_to_off(name_rva))})
        for i in range(n_names):
            noff = rva_to_off(addr_names + 4 * i, 4)
            ooff = rva_to_off(addr_ords + 2 * i, 2)
            if noff is None or ooff is None:
                break
            nrva = struct.unpack_from("<I", data, noff)[0]
            ordn = struct.unpack_from("<H", data, ooff)[0]
            foff = rva_to_off(addr_funcs + 4 * ordn, 4)
            frva = struct.unpack_from("<I", data, foff)[0] if foff is not None else None
            name = _cstr(data, rva_to_off(nrva))
            exports["names"].append(name)
            exports["entries"].append({"name": name, "ordinal": base + ordn,
                                       "rva": "0x%x" % frva if frva is not None else None})
    elif es:
        exports["note"] = "export directory is not file-backed (packed section)"
    out["exports"] = exports

    # ---- imports ---------------------------------------------------------
    ir, isz = struct.unpack_from("<II", data, dd_off + 8)
    imports = {"rva": "0x%x" % ir, "size": isz, "modules": []}
    off = rva_to_off(ir, 20) if isz else None
    if off is not None:
        while True:
            desc = struct.unpack_from("<IIIII", data, off)
            if not any(desc):
                break
            oft, _, _, name_rva, first_thunk = desc
            mod = {"name": _cstr(data, rva_to_off(name_rva)), "functions": []}
            thunk_rva = oft or first_thunk
            toff = rva_to_off(thunk_rva, 8)
            n = 0
            while toff is not None and n < 400:
                val = struct.unpack_from("<Q", data, toff + n * 8)[0]
                if val == 0:
                    break
                if val & (1 << 63):
                    mod["functions"].append("#%d" % (val & 0xFFFF))
                else:
                    io = rva_to_off((val & 0x7FFFFFFF) + 2, 2)
                    mod["functions"].append(_cstr(data, io) if io is not None else "?")
                n += 1
            imports["modules"].append(mod)
            off += 20
            if len(imports["modules"]) > 200:
                break
    elif isz:
        imports["note"] = "import directory is not file-backed (packed section)"
    out["imports"] = imports
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=DEFAULT_IMAGE)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    out = parse(args.image)

    exports = out["exports"]
    imports = out["imports"]
    sections = out["section_table"]
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print("image %s (%d B), PE at %s, machine %s, %d sections, magic %s"
              % (out["image"], out["size"], out["pe_offset"], out["machine"],
                 out["sections"], out["optional_magic"]))
        print("\nsections:")
        for s in sections:
            print("  %-8s rva %08x vsize %9d raw %9d @ %08x%s"
                  % (s["name"], s["rva"], s["vsize"], s["rawsize"], s["rawptr"],
                     "   <-- virtual only" if s["rawsize"] == 0 else ""))
        print("\ndata directories (non-empty or non-zero):")
        for k, v in out["data_directories"].items():
            print("  %-14s rva %-10s size %-9d file_backed=%s"
                  % (k, v["rva"], v["size"], v["file_backed"]))
        print("\nexports: functions=%d names=%d %s"
              % (exports["count_functions"], exports["count_names"],
                 exports.get("note", "")))
        if exports["names"]:
            print("  first names:", exports["names"][:10])
        print("\nimports: %d modules %s" % (len(imports["modules"]), imports.get("note", "")))
        for m in imports["modules"]:
            print("  %-28s %4d functions  %s"
                  % (m["name"], len(m["functions"]), m["functions"][:6]))


def _cstr(data, off):
    if off is None or off < 0 or off >= len(data):
        return None
    end = data.find(b"\0", off)
    if end < 0:
        return None
    return data[off:end].decode("latin-1", "replace")


if __name__ == "__main__":
    main()
