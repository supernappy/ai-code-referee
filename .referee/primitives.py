"""Independent, narrow invoice evidence judge: no Eri or STRATA imports."""
import hashlib,json,re,subprocess,tempfile
from pathlib import Path
def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(o): return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def need(b,code):
    if not b: raise ValueError(code)
def parse(s):
    def pairs(ps):
        d={}
        for k,v in ps:
            need(k not in d,"DUPLICATE_JSON_KEY")
            d[k]=v
        return d
    return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda v: (_ for _ in ()).throw(ValueError("NONFINITE")))
def signed(pk,sig,msg):
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        (t/"pub").write_bytes(bytes.fromhex("302a300506032b6570032100"+pk))
        (t/"sig").write_bytes(bytes.fromhex(sig)); (t/"msg").write_bytes(msg)
        return subprocess.run(["openssl","pkeyutl","-verify","-pubin","-keyform","DER","-inkey",str(t/"pub"),"-rawin","-in",str(t/"msg"),"-sigfile",str(t/"sig")],capture_output=True).returncode==0
