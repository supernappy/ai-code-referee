#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
repo="$work/repo"
mkdir -p "$repo/.referee" "$repo/.github/workflows" "$repo/src"
# Copy only explicitly pinned source files (no local runtime or secret material).
python3 - "$root" "$repo" <<'PY'
import json,shutil,sys,hashlib
from pathlib import Path
s,d=map(Path,sys.argv[1:])
policy=json.loads((s/".referee/protected.json").read_text())
for k,h in policy.items():
    p=s/k if k.startswith(".referee/") else s/".github/workflows/referee.yml.example"
    if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise SystemExit("Release policy pin mismatch: "+k)
    shutil.copyfile(p,d/k)
shutil.copyfile(s/".referee/protected.json",d/".referee/protected.json")
shutil.copyfile(s/"src/actions.ts",d/"src/actions.ts")
PY
cd "$repo"; git init -q; git config user.name 'Local Demo'; git config user.email demo@example.invalid
git add .; git commit -qm 'Synthetic review baseline'; base="$(git rev-parse HEAD)"
python3 - <<'PY'
from pathlib import Path
p=Path("src/actions.ts");s=p.read_text()
assert s.count("highCents: fee.highCents,")==1
p.write_text(s.replace("highCents: fee.highCents,","highCents: Math.max(fee.highCents, lowCents),"))
PY
git add src/actions.ts;git commit -qm 'Proposed quote correction';patch="$(git rev-parse HEAD)"
git checkout -q --detach "$patch"
echo '-- intentionally changed specification' >> .referee/contract.lean
git add .referee/contract.lean;git commit -qm 'Policy change probe';policy="$(git rev-parse HEAD)"
git checkout -q --detach "$base"
bash .referee/setup.sh
for name in base patch policy; do
  head="${!name}"
  .referee/venv/bin/python .referee/review.py --repo "$repo" --head "$head" --base "$base" --out "$work/reports/$name"
  .referee/venv/bin/python .referee/verify_external_head.py "$work/reports/$name" "$repo"
done
python3 - "$work" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
expected={"base":"FINDING","patch":"PASS_BOUNDED","policy":"REVIEW_REQUIRED_POLICY_CHANGE"}
for n,x in expected.items():
    r=json.loads((p/"reports"/n/"report.json").read_text())
    if r["status"]!=x:raise SystemExit("Unexpected "+n+" verdict: "+r["status"])
print("All demonstration outcomes matched. Reports: "+str(p/"reports"))
PY
