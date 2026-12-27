"""Optional independent comparison of signed report's data to a retained Git revision."""
import sys,json
from pathlib import Path
from ci_verifier import verify
from review_model import collect
p=Path(sys.argv[1]);repo=Path(sys.argv[2]);r=verify(p);claimed=json.loads((p/"report.json").read_text())["input"];derived=collect(repo,r["head"])
for k,v in derived.items():
    if k in ("proof_ok","violations","proof_manifest_sha256"):continue
    if claimed.get(k)!=v:raise ValueError("GIT_HEAD_MISMATCH:"+k)
print("Signed report agrees with independently retrieved Git revision: "+r["head"])
