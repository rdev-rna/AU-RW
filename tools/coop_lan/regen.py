"""regen.py <out.jsonl> <seconds> <pid>... : keep every health body at max life on the game that owns it
(data writes only: component +24 life and storage +16 local life), and log ticket/damage hooks.
Slot 0 = life getter sub_141206A80 (finds bodies), 1 = ticket master, 2 = ticket dispatch, 3 = NHI damage exec."""
import sys, os, json, time, struct, ctypes as C
sys.path.insert(0, os.path.join(os.getcwd(), "tools", "native_probe"))
from client import checked
IMG = os.environ.get("ACU_MAPPED_IMAGE", r"E:/ReverseEngineering/Projects/Unity/local/native-probe/motion-link-20261020/runtime-view/capture/main-image.mapped.bin")
img = open(IMG, "rb").read()
out = open(sys.argv[1], "a"); secs = float(sys.argv[2]); pids = [int(p) for p in sys.argv[3:]]
k = C.windll.kernel32
H = {p: k.OpenProcess(0x0010 | 0x0020 | 0x0008, False, p) for p in pids}  # VM_READ|VM_WRITE|VM_OPERATION
def rd(p, a, n):
    b = C.create_string_buffer(n); r = C.c_size_t()
    return b.raw if a and k.ReadProcessMemory(H[p], C.c_void_p(a), b, n, C.byref(r)) else None
def wr(p, a, data):
    r = C.c_size_t(); return bool(k.WriteProcessMemory(H[p], C.c_void_p(a), data, len(data), C.byref(r)))
def q(p, a):
    b = rd(p, a, 8); return struct.unpack("<Q", b)[0] if b else 0
def emit(**kw):
    kw["t"] = round(time.time(), 3); out.write(json.dumps(kw) + "\n"); out.flush()
HOOKS = [(0, 0x1206A80, "life_get", 0, 0, 8), (1, 0xA8C710, "ticket_master", 0, 0, 8),
         (2, 0xA8C460, "ticket_dispatch", 0, 0, 8), (3, 0x7346F0, "nhi_dmg_exec", 0, 0, 8)]
bodies = {p: set() for p in pids}
try:
    for p in pids:
        for s, rva, lab, reg, off, n in HOOKS:
            checked(p, f"HOOK {s} {rva:x} {img[rva:rva + 16].hex()} {lab} 1 {reg} {off} {n} regen")
        checked(p, "EVENTS 256")
    emit(event="armed", pids=pids)
    end = time.monotonic() + secs; refills = 0; last_report = 0
    while time.monotonic() < end:
        for p in pids:
            for e in checked(p, "EVENTS 256").get("events", []):
                regs = e.get("registers") or []
                rcx = int(regs[0], 16) if regs and isinstance(regs[0], str) else (regs[0] if regs else 0)
                if e["label"] == "life_get":
                    bodies[p].add(rcx)
                else:
                    emit(event="hit", pid=p, label=e["label"], ret=e.get("return_address"),
                         regs=[r if isinstance(r, str) else hex(r) for r in regs[:10]])
            for h in list(bodies[p]):
                st = h + 240; comp = q(p, st)
                if not comp: continue
                ent = q(p, comp + 16); rb = rd(p, ent + 212, 4) if ent else None
                if not rb: continue
                role = struct.unpack("<I", rb)[0]
                if (role & 0xC0000) == 0x80000: continue          # replica here: its owner keeps it alive
                lm = rd(p, comp + 24, 4)
                if not lm: continue
                life, mx = struct.unpack("<hh", lm)
                if 0 <= life < mx and mx > 0:                      # never touch the dead (-1)
                    v = struct.pack("<h", mx)
                    if wr(p, comp + 24, v): wr(p, st + 16, v); refills += 1
        if time.monotonic() - last_report > 10:
            last_report = time.monotonic(); emit(event="status", bodies={p: len(b) for p, b in bodies.items()}, refills=refills)
        time.sleep(0.1)
finally:
    for p in pids:
        for s, *_ in HOOKS:
            try: checked(p, f"UNHOOK {s}")
            except Exception: pass
    emit(event="end")
