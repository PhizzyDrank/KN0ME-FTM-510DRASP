#!/usr/bin/env python3
"""FTM-510D SFL decoder (reverse-engineered independently; NOT the FT-710 tool).
Cipher: position-additive, period N=43 over the record stream (record stride 2064=48*43,
so every record is key-aligned). Key recovered by forcing each residue class into the
Motorola S-record charset. Usage: python3 sfl510d.py <in.SFL> <out_prefix>"""
import re,sys
BANNER=512
IDENT=re.compile(rb'\AAH[0-9]{3}M(?:AIN|SUB).. {5}(?=S)',re.S)  # 16 bytes before the first record; its version byte can be 0x0A
RECORD=re.compile(rb'S[0-9](?:[0-9A-F]{2})+')
SREC=set(b"0123456789ABCDEF")|{0x0d,0x0a,ord('S')}
def decode(path):
    d=open(path,"rb").read(); b=d[BANNER:]; nl=b.find(b'\r\n'); hdr=b[:nl]; body=b[nl+2:]
    N=43; key=[0]*N
    for r in range(N):
        col=body[r::N]; best=(-1,0)
        for k in range(256):
            c=sum(((x-k)&0xff) in SREC for x in col)
            if c>best[0]: best=(c,k)
        key[r]=best[1]
    dec=bytes((body[i]-key[i%N])&0xff for i in range(len(body)))
    return hdr,key,dec,sum(x in SREC for x in dec)/len(dec)
def check(ln):
    """The record's bytes (count, address, data, checksum); ValueError if it is malformed, cut short or its checksum is wrong"""
    if not RECORD.fullmatch(ln): raise ValueError("not an S-record")
    rec=bytes.fromhex(ln[2:].decode())
    if rec[0]!=len(rec)-1: raise ValueError(f"count says {rec[0]} bytes, found {len(rec)-1}")
    if ln.startswith(b'S3') and rec[0]<5: raise ValueError("too short for an S3 record")
    want=~sum(rec[:-1])&0xff
    if rec[-1]!=want: raise ValueError(f"checksum is {rec[-1]:02X}, should be {want:02X}")
    return rec
def to_bin(dec):
    """-> lo, hi, image; ValueError at the first bad record"""
    lo=1<<32; recs=[]; hi=0
    for n,ln in enumerate(IDENT.sub(b'',dec).split(b'\n'),1):
        ln=ln.strip(b'\r ')
        if not ln: continue
        try: rec=check(ln)
        except ValueError as e: raise ValueError(f"record line {n}: {e}: {ln[:60]!r}") from None
        if not ln.startswith(b'S3'): continue
        a=int.from_bytes(rec[1:5],'big'); dat=rec[5:-1]
        recs.append((a,dat)); lo=min(lo,a); hi=max(hi,a+len(dat))
    buf=bytearray(b'\xff'*(hi-lo))
    for a,dat in recs: buf[a-lo:a-lo+len(dat)]=dat
    return lo,hi,buf
if __name__=="__main__":
    hdr,key,dec,frac=decode(sys.argv[1])
    print("hdr:",hdr[:40]); print("key:",key); print(f"decode frac={frac*100:.2f}%")
    open(sys.argv[2]+".srec","wb").write(dec)
    try: lo,hi,buf=to_bin(dec)
    except ValueError as e: sys.exit(f"error: {e}\nno .bin written")
    open(sys.argv[2]+".bin","wb").write(buf)
    print(f"image 0x{lo:08X}..0x{hi:08X} ({len(buf)} bytes) -> {sys.argv[2]}.bin")
