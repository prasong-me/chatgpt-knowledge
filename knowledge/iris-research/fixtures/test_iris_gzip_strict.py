"""Build: cc -std=c11 -O2 -Wall -Wextra -fPIC -shared iris_gzip_strict.c -lz -o libirisgzip.so
Run: python test_iris_gzip_strict.py
"""
import base64,ctypes,gzip,hashlib,json
from pathlib import Path
p=Path(__file__).resolve().parent
f=json.loads((p/"golden-corpus-r17.json").read_text())
coded=base64.b64decode(f["http_representation"]["gzip_representation_b64"])
digest=lambda b:"sha-256=:"+base64.b64encode(hashlib.sha256(b).digest()).decode()+":"
assert digest(coded)==f["http_representation"]["gzip_repr_and_content_digest"]
lib=ctypes.CDLL(str(p/"libirisgzip.so"))
fn=lib.iris_gunzip_strict
fn.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
fn.restype=ctypes.c_int
def run(data,cap,expected):
    buf=ctypes.create_string_buffer(b"X"*max(cap,1),max(cap,1))
    n=ctypes.c_size_t(999)
    status=fn(data,len(data),buf,cap,ctypes.byref(n))
    assert status==expected,(status,expected)
    if status: assert n.value==0 and buf.raw==b"X"*max(cap,1)
    return {"status":status,"decoded_bytes":n.value,"output_untouched_on_error":bool(status)}
report={}
for name,data,cap,status in [
    ("valid",coded,1024,0),("exact_cap",coded,80,0),("size_bound",coded,79,4),
    ("trailing",coded+b"x",1024,5),("concatenated",coded+coded,1024,5),
    ("bad_crc",coded[:-8]+bytes([coded[-8]^1])+coded[-7:],1024,6),
    ("truncated",coded[:-1],1024,3),("zero_cap_empty",gzip.compress(b"",mtime=0),0,0),
    ("zero_cap_nonempty",coded,0,4)]:
    report[name]=run(data,cap,status)
n=ctypes.c_size_t();out=ctypes.create_string_buffer(80)
assert fn(coded,len(coded),out,80,ctypes.byref(n))==0
assert n.value==80 and digest(out.raw)==f["http_representation"]["decoded_artifact_digest"]
print(json.dumps({"suite":"C_MEMORY_GZIP_R22","status":"PASS","input_bytes":len(coded),
                  "decoded_artifact_digest":digest(out.raw),"cases":report},indent=2))
