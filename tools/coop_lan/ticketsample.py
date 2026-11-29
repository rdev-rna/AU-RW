import ctypes as C, struct, sys, time, json
k=C.windll.kernel32
def rd(h,a,n):
    b=C.create_string_buffer(n); r=C.c_size_t()
    return b.raw if k.ReadProcessMemory(h,C.c_void_p(a),b,n,C.byref(r)) else b'\0'*n
q=lambda h,a: struct.unpack('<Q',rd(h,a,8))[0]
out=open(sys.argv[1],'a'); dirs=[(int(x.split(':')[0]),int(x.split(':')[1],16)) for x in sys.argv[3:]]
end=time.time()+float(sys.argv[2]); last={}
hs={pid:k.OpenProcess(0x10,False,pid) for pid,_ in dirs}
while time.time()<end:
    for pid,d in dirs:
        h=hs[pid]; pools=q(h,d+32); cnt=struct.unpack('<H',rd(h,d+42,2))[0]; snap=[]
        for i in range(min(cnt,8)):
            p=q(h,pools+8*i); pid_=struct.unpack('<I',rd(h,p+28,4))[0]; tk=q(h,p+16); tc=struct.unpack('<H',rd(h,p+26,2))[0]
            for j in range(min(tc,16)):
                t=q(h,tk+8*j)&~3; hl=q(h,t+40); hc,cap=struct.unpack('<HH',rd(h,t+50,4))
                holders=[]
                for m in range(min(hc,16)):
                    e=q(h,hl+8*m)&~3; cd=struct.unpack('<I',rd(h,e+44,4))[0]; sec=struct.unpack('<f',rd(h,e+40,4))[0]
                    holders.append((hex(q(h,e+16)),cd,round(sec,2)))
                snap.append({"pool":pid_,"target":hex(q(h,t+16)),"cap":cap,"holders":holders})
        key=json.dumps(snap,sort_keys=True)
        if last.get(pid)!=key:
            last[pid]=key; out.write(json.dumps({"t":round(time.time(),2),"pid":pid,"tickets":snap})+"\n"); out.flush()
    time.sleep(0.25)
