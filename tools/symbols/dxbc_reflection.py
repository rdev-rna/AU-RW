"""Decode the RDEF (reflection) chunk of the game's DXBC shaders (W7).

`RDEF` is D3D11's shader-reflection data. It lists, by name:
  * constant buffers (name, size, variable count) -- the material's uniform blocks
  * bound resources (name, type, dimension, bind point, count) -- textures,
    samplers, UAVs

So the union of these names is the shader-side material schema: what the engine
must bind for a technique to render. This tool parses every blob referenced by
`docs/references/acu-shaders.csv` and writes:

  docs/references/acu-shader-bindings.csv  one row per (shader, binding)
  docs/references/acu-shader-cbuffers.csv  one row per (shader, constant buffer)

Structure (all offsets relative to the start of the RDEF payload):

    u32 cb_count, cb_offset
    u32 res_count, res_offset
    u8 minor, u8 major, u16 shader_type
    u32 flags, u32 creator_offset
    CB:   {name_off, var_count, var_off, size, flags, type}
    RES:  {name_off, type, return_type, dimension, sample_count,
           bind_point, bind_count, flags}

Usage
-----
    py -3 tools/symbols/dxbc_reflection.py
"""

import csv
import hashlib
import json
import struct
from collections import Counter

IMAGE = r"local\dump\ACU_dump.raw"
SHADERS = r"docs\references\acu-shaders.csv"
OUT_BIND = r"docs\references\acu-shader-bindings.csv"
OUT_CB = r"docs\references\acu-shader-cbuffers.csv"

RES_TYPES = {0: "cbuffer", 1: "tbuffer", 2: "texture", 3: "sampler", 4: "uav", 5: "structured",
             6: "byteaddress", 7: "rasterizer", 8: "depthstencil", 9: "blend"}
DIMS = {0: "", 1: "buffer", 2: "texture1d", 3: "texture2d", 4: "texture3d", 5: "texturecube",
        6: "texture1darray", 7: "texture2darray", 8: "texture2dms", 9: "texture2dmsarray",
        10: "texturecubearray"}


def cstr(d, base, off):
    p = base + off
    if not (0 <= p < len(d)):
        return None
    e = d.find(b"\0", p, min(len(d), p + 256))
    if e < 0:
        return None
    return d[p:e].decode("latin-1", "replace")


def parse(d, rva, total):
    """Return (cbuffers, resources) for the blob at rva with header size total."""
    n_chunks = struct.unpack_from("<I", d, rva + 28)[0]
    if n_chunks > 64:
        return None
    offs = struct.unpack_from("<%dI" % n_chunks, d, rva + 32)
    for off in offs:
        if d[rva + off:rva + off + 4] != b"RDEF":
            continue
        base = rva + off + 8
        cb_count, cb_off = struct.unpack_from("<II", d, base)
        res_count, res_off = struct.unpack_from("<II", d, base + 8)
        cbs, ress = [], []
        if 0 < cb_count < 64:
            for i in range(cb_count):
                p = base + cb_off + i * 24
                if p + 24 > len(d):
                    break
                name_off, var_count, var_off, size, flags, ctype = struct.unpack_from("<6I", d, p)
                cbs.append({"name": cstr(d, base, name_off), "size": size, "vars": var_count,
                            "type": ctype})
        if 0 < res_count < 256:
            for i in range(res_count):
                p = base + res_off + i * 32
                if p + 32 > len(d):
                    break
                (name_off, rtype, ret, dim, samples, bind_point, bind_count,
                 flags) = struct.unpack_from("<8I", d, p)
                ress.append({"name": cstr(d, base, name_off),
                             "type": RES_TYPES.get(rtype, "type%d" % rtype),
                             "dim": DIMS.get(dim, "dim%d" % dim),
                             "bind_point": bind_point, "bind_count": bind_count})
        return cbs, ress
    return None


def main():
    d = open(IMAGE, "rb").read()
    rows = list(csv.DictReader(open(SHADERS, encoding="utf-8")))
    seen = set()
    bind_rows, cb_rows = [], []
    cb_names, res_names = Counter(), Counter()
    parsed = 0
    for r in rows:
        if r["stage"] in ("code",) or not r.get("content_sha16"):
            continue
        key = r["content_sha16"]
        if key in seen:
            continue
        seen.add(key)
        rva = int(r["pointer"].split("_")[1], 16)
        total = struct.unpack_from("<I", d, rva + 24)[0]
        got = parse(d, rva, total)
        if got is None:
            continue
        cbs, ress = got
        parsed += 1
        for cb in cbs:
            if not cb["name"]:
                continue
            cb_names[cb["name"]] += 1
            cb_rows.append([key, r["stage"], cb["name"], cb["size"], cb["vars"]])
        for res in ress:
            if not res["name"]:
                continue
            res_names["%s(%s)" % (res["name"], res["type"])] += 1
            bind_rows.append([key, r["stage"], res["name"], res["type"], res["dim"],
                              res["bind_point"], res["bind_count"]])

    with open(OUT_BIND, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["content_sha16", "stage", "binding", "type", "dimension", "bind_point", "count"])
        w.writerows(bind_rows)
    with open(OUT_CB, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["content_sha16", "stage", "cbuffer", "size", "vars"])
        w.writerows(cb_rows)

    print(json.dumps({
        "distinct_shaders_parsed": parsed,
        "bindings": len(bind_rows),
        "distinct_binding_names": len(res_names),
        "cbuffers": len(cb_rows),
        "distinct_cbuffer_names": len(cb_names),
        "top_cbuffers": cb_names.most_common(12),
        "top_bindings": res_names.most_common(15),
        "out": [OUT_BIND, OUT_CB],
    }, indent=2))


if __name__ == "__main__":
    main()
