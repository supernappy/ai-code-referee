"""Scope and trusted policy for report-only CI."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def expected_hashes():
    o=(ROOT/"original.ts").read_bytes()
    old=b"highCents: fee.highCents,"
    assert o.count(old)==1
    return sha(o),sha(o.replace(old,b"highCents: Math.max(fee.highCents, lowCents),"))
def slices(body):
    ranges=json.loads((ROOT/"provenance.json").read_text())["ranges"]
    lines=body.decode().split("\n")
    return ("\n\n".join("\n".join(lines[a-1:b]) for a,b in ranges)+"\n").encode()
def git_read(repo,commit,path):
    # Git object bytes only, not working-tree files/symlinks or candidate scripts.
    assert re.fullmatch(r"[0-9a-f]{40}",commit)
    p=subprocess.run(["git","-C",str(repo),"ls-tree",commit,"--",path],capture_output=True,check=True)
    if not p.stdout:return None
    line=p.stdout.decode().split("\t")[0].split()
    if len(line)!=3 or line[0] not in ("100644","100755") or line[1]!="blob":return None
    size=int(subprocess.run(["git","-C",str(repo),"cat-file","-s",line[2]],capture_output=True,check=True).stdout)
    if size>1_000_000:return None
    return subprocess.run(["git","-C",str(repo),"cat-file","blob",line[2]],capture_output=True,check=True).stdout
def classify(d):
    if d["protection_changes"]:return "REVIEW_REQUIRED_POLICY_CHANGE"
    if not d["source_available"] or d["slice_sha256"] not in (d["original_sha256"],d["patch_sha256"]):return "REVIEW_REQUIRED_SOURCE_CHANGE"
    if not d["proof_ok"]:return "CHECK_ERROR"
    return "FINDING" if d["violations"] else "PASS_BOUNDED"
def collect(repo,head):
    policy=json.loads((ROOT/"protected.json").read_text())
    policy[".referee/protected.json"]=sha((ROOT/"protected.json").read_bytes())
    checks={}
    for path,h in policy.items():
        local=(ROOT/path.removeprefix(".referee/")).read_bytes() if path.startswith(".referee/") else (ROOT/"workflow.yml").read_bytes()
        if sha(local)!=h:raise ValueError("TRUSTED_BASE_PIN_MISMATCH:"+path)
        v=git_read(repo,head,path);checks[path]=sha(v) if v is not None else None
    body=git_read(repo,head,"src/actions.ts")
    try: sliced=sha(slices(body)) if body is not None else None
    except UnicodeDecodeError: sliced=None
    orig,patch=expected_hashes()
    return {"head":head,"source_available":body is not None,"source_sha256":sha(body) if body is not None else None,
      "source_git_blob":hashlib.sha1(f"blob {len(body)}\0".encode()+body).hexdigest() if body is not None else None,
      "slice_sha256":sliced,"original_sha256":orig,"patch_sha256":patch,
      "protected":checks,"protection_changes":sum(checks[k]!=h for k,h in policy.items()),
      "proof_ok":False,"violations":0,"proof_manifest_sha256":None}
