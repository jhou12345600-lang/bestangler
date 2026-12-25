import struct, zlib, numpy as np
def parse(path):
    d=open(path,'rb').read(); ver=struct.unpack('<I',d[23:27])[0]; big=ver>=7500
    def node(o):
        if big: end,np_,pl=struct.unpack('<QQQ',d[o:o+24]); o+=24
        else: end,np_,pl=struct.unpack('<III',d[o:o+12]); o+=12
        nl=d[o]; o+=1
        if end==0: return None,o
        name=d[o:o+nl].decode('latin1'); o+=nl
        props=[]
        for _ in range(np_):
            t=chr(d[o]); o+=1
            if t in 'YCILFD':
                f={'Y':'<h','C':'<?','I':'<i','L':'<q','F':'<f','D':'<d'}[t]; s=struct.calcsize(f); props.append(struct.unpack(f,d[o:o+s])[0]); o+=s
            elif t in 'fdlib':
                n,enc,cl=struct.unpack('<III',d[o:o+12]); o+=12; raw=d[o:o+cl]; o+=cl
                if enc: raw=zlib.decompress(raw)
                props.append(np.frombuffer(raw,{'f':'<f4','d':'<f8','l':'<i8','i':'<i4','b':'u1'}[t]))
            elif t in 'SR':
                n=struct.unpack('<I',d[o:o+4])[0]; o+=4; props.append(d[o:o+n]); o+=n
        ch=[]
        while o<end:
            c,o2=node(o)
            if c is None: o=o2; break
            ch.append(c); o=o2
        o=end
        return {'name':name,'props':props,'ch':ch},o
    o=27; top=[]
    while o<len(d)-200:
        n,o=node(o)
        if n is None: break
        top.append(n)
    return top
def find(n,name):
    out=[]
    for c in (n['ch'] if isinstance(n,dict) else n):
        if c['name']==name: out.append(c)
        out+=find(c,name)
    return out
