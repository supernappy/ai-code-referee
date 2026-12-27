"""Offline judge of exact observed TypeScript outputs + Lean finite-domain checks."""
from primitives import *
ROOT=Path(__file__).resolve().parent
FILES=("original.ts","harness-prefix.ts","harness-suffix.ts","driver.mjs","contract.lean","verify.eri","provenance.json")
def candidate(variant):
    orig=(ROOT/"original.ts").read_text()
    if variant=="patch":
        old="highCents: fee.highCents,"
        need(orig.count(old)==1,"PATCH_TARGET");orig=orig.replace(old,"highCents: Math.max(fee.highCents, lowCents),")
    else:need(variant=="original","UNKNOWN_VARIANT")
    return (ROOT/"harness-prefix.ts").read_text()+orig+(ROOT/"harness-suffix.ts").read_text()
def raw_fixture(mode):return json.dumps({"mode":mode},separators=(",",":"))+"\n"
def lean_src(rows):
    out=(ROOT/"contract.lean").read_text()
    for i in range(0,len(rows),12):
        n=i//12;table=",\n".join("  ⟨"+", ".join(str(r[k]).lower() if type(r[k]) is bool else str(r[k]) for k in ("d","floor","located","status","hasAmounts","noAmounts","low","high","fee"))+"⟩" for r in rows[i:i+12])
        out+=f"\ndef rows{n} : List Row := [\n{table}\n]\n#eval (rows{n}.filter fun r => !(valid r)).length\ntheorem tested_contract{n} : rows{n}.all valid = true := by decide\n#print axioms tested_contract{n}\n"
    return out
def oracle(d,located,floor):
    if not located:return [0,False,True,0,0,0]
    if d>200:return [2,False,True,0,0,0]
    if d<=50:base=(1000,1500)
    elif d<=100:base=(1500,2000)
    else:base=(1500+(d-100)*5,2000+(d-100)*10)
    low=max(base[0],floor);high=max(base[1],low)
    return [1,True,False,low,high,low]
def compare(rows,mode):
    need(len(rows)==252,"GRID_LENGTH")
    failures=[];counts=[0]*21
    for i,r in enumerate(rows):
        d=i if i<=250 else 0;located=i<=250;floor=4000 if mode=="override" else 0
        need(r["d"]==d and r["located"] is located and r["floor"]==floor,"GRID_SCOPE")
        actual=[r[k] for k in ("status","hasAmounts","noAmounts","low","high","fee")]
        expect=oracle(d,located,floor)
        if actual!=expect: failures.append({"d":d,"located":located,"actual":actual,"expected":expect});counts[i//12]+=1
    return counts,failures
def verify_event(e,t):
    for f in FILES:need(sha((ROOT/f).read_bytes())==t["files"][f],"TRUSTED_FILE_PIN")
    need(e["case"] in t["cases"] and t["cases"][e["case"]]==[e["variant"],e["mode"]],"CASE_SCOPE")
    need(e["candidate"]==candidate(e["variant"]),"CANDIDATE_NOT_FROM_PINNED_SOURCE")
    need(e["fixture"]==raw_fixture(e["mode"]),"FIXTURE_PIN")
    rows=parse(e["observations"]);need(e["lean_source"]==lean_src(rows),"LEAN_TABLE_NOT_FROM_OBSERVATIONS")
    counts,fail=compare(rows,e["mode"])
    rs=e["chain"];side=e["sidecar"];prev="GENESIS"
    need(side["pubkey"]==t["eri_public"],"ERI_SIGNER")
    for i,r in enumerate(rs):
        need(r["i"]==i and r["prev"]==prev,"ERI_LINK")
        data=f"{i}|{r['kind']}|{r['detail']}|{prev}"+("|"+r["data"] if "data" in r else "")
        need(sha(data.encode())==r["hash"],"ERI_HASH");prev=r["hash"]
    need(side["head"]==prev and (signed(side["pubkey"],side["signature"],("receipt-chain-v1:"+prev).encode()) or signed(side["pubkey"],side["signature"],prev.encode())),"ERI_SIGNATURE")
    g=parse(rs[0]["detail"]);b=g["bindings"]
    need(g["eri"]=="2.9.3" and g["source_sha256"]==t["files"]["verify.eri"] and b["deps"]==[] and b["check"]["verdict"]=="pass" and b["check"]["source_sha256"]==g["source_sha256"] and b["check"]["deps"]==[] and g["grants"]==["bridge"] and g["budgets"]=={"bridge":2},"PROGRAM_PIN")
    need(g["bridge"]=={"root":".","engines":{"node":"node","lean":"lean-4.8.0-linux/bin/lean"},"excerpt":0} and set(g["ceilings"]["bridge_allow"])=={"node","lean"},"BRIDGE_POLICY")
    calls=[parse(r["data"]) for r in rs if r["kind"]=="power"];need(len(calls)==2,"BRIDGE_CALLS");n,l=calls
    def entry(path,h):return {"path":path,"sha256":h}
    need(n["engine"]=="node" and n["engine_sha256"]==t["node_sha256"] and n["argv"]==["--no-warnings","driver.mjs"] and n["exit"]==0 and n["stdout"]=="Observed 252 actual TypeScript quote outcomes\n","NODE_RUN")
    need(n["inputs"]==[entry("candidate.ts",sha(e["candidate"].encode())),entry("driver.mjs",t["files"]["driver.mjs"]),entry("fixture.json",sha(e["fixture"].encode())),entry("contract.lean",t["files"]["contract.lean"])],"NODE_INPUT_BINDING")
    need(n["outputs"]==[entry("observations.json",sha(e["observations"].encode())),entry("Candidate.lean",sha(e["lean_source"].encode()))],"NODE_OUTPUT_BINDING")
    need(l["engine"]=="lean" and l["engine_sha256"]==t["lean_sha256"] and l["argv"]==["--trust=0","-DwarningAsError=true","Candidate.lean"] and l["inputs"]==[n["outputs"][1]] and l["outputs"]==[],"LEAN_HANDOFF")
    for c in calls:need(c["stdout_sha256"]==sha(c["stdout"].encode()) and c["stderr_sha256"]==sha(c["stderr"].encode()),"STREAM_HASH")
    nums=[int(x) for x in re.findall(r"^\d+$",l["stdout"],re.M)]
    need(nums==counts,"LEAN_COUNTS_DIVERGENCE")
    need((l["exit"]==0)==(not fail),"LEAN_VERDICT_DIVERGENCE")
    if not fail:need(len(re.findall(r"^'tested_contract\d+' does not depend on any axioms$",l["stdout"],re.M))==21,"AXIOM_REPORT")
    out=(str(l["exit"])+"\n").encode()
    need([r["detail"] for r in rs if r["kind"]=="output"]==[f"output commitment sha256={sha(out)} bytes={len(out)} lines=1"] and rs[-1]["detail"]=="program finished clean","OUTPUT_BINDING")
    expected={"observations":252,"violations":len(fail),"first_counterexample":fail[0] if fail else None,"lean_exit":l["exit"],"verdict":"REFUSED" if fail else "ACCEPTED"}
    need(e["result"]==expected,"RESULT_MISMATCH")
    return expected,n,l
def judge(path,t,checkpoint,node=None,lean=None):
    path=Path(path);prev="0"*64;rows=[parse(x) for x in (path/"chain.jsonl").read_text().splitlines()];result={};anchors=0
    if node or lean:
        need(node and lean,"BOTH_RECHECK_ENGINES_REQUIRED");node=Path(node).resolve();lean=Path(lean).resolve()
        need(sha(node.read_bytes())==t["node_sha256"] and sha(lean.read_bytes())==t["lean_sha256"],"RECHECK_ENGINE_PIN")
    for i,r in enumerate(rows,1):
        need(r["seq"]==i and r["prev"]==prev and r["hash"]==sha(canonical({k:v for k,v in r.items() if k!="hash"})),"STRATA_CHAIN")
        if r["kind"]=="anchor":
            pk=t["strata_public"];need(r["covers_seq"]==i-1 and r["head"]==prev and r["signer"]=="strata:"+sha(bytes.fromhex(pk))[:16],"ANCHOR_SCOPE");need(signed(pk,r["sig"],f"STRATA-ANCHOR-v1\n{r['signer']}\n{i-1}\n{prev}".encode()),"STRATA_SIGNATURE");anchors+=1
        else:
            need(r["kind"]=="append" and r["stream"]=="quote-referee","STRATA_STREAM");raw=(path/"payloads"/str(i)).read_bytes();need(len(raw)==r["payload_len"] and sha(raw)==r["payload_hash"],"STRATA_PAYLOAD")
            e=parse(raw);need(e["case"] not in result,"DUPLICATE_CASE");res,n,l=verify_event(e,t)
            if node:
                # Only exact local pinned code, controlled fixtures, and the reconstructed Lean table run.
                with tempfile.TemporaryDirectory() as d:
                    d=Path(d)
                    for name,value in (("candidate.ts",e["candidate"]),("driver.mjs",(ROOT/"driver.mjs").read_text()),("fixture.json",e["fixture"]),("contract.lean",(ROOT/"contract.lean").read_text())):(d/name).write_text(value)
                    p=subprocess.run([str(node),*n["argv"]],cwd=d,capture_output=True,text=True,timeout=30)
                    need(p.returncode==0 and (d/"observations.json").read_text()==e["observations"] and (d/"Candidate.lean").read_text()==e["lean_source"],"FRESH_TYPESCRIPT_DIVERGENCE")
                    q=subprocess.run([str(lean),*l["argv"]],cwd=d,capture_output=True,text=True,timeout=30)
                    need((q.returncode,q.stdout,q.stderr)==(l["exit"],l["stdout"],l["stderr"]),"FRESH_LEAN_DIVERGENCE")
                res=dict(res,fresh_execution="AGREES")
            result[e["case"]]=res
        prev=r["hash"]
    need(rows and rows[-1]["kind"]=="anchor" and anchors==len(result),"UNANCHORED")
    need(len(rows)==checkpoint["entries"] and prev==checkpoint["head"],"CHECKPOINT_MISMATCH")
    return {"integrity":"VALID","entries":len(rows),"anchors":anchors,"results":result}
if __name__=="__main__":
    import sys
    try:print(json.dumps(judge(sys.argv[1],parse(Path(sys.argv[2]).read_text()),parse(Path(sys.argv[3]).read_text()),*(sys.argv[4:6])),indent=2))
    except Exception as e:print(json.dumps({"integrity":"REFUSED","reason":str(e)}));sys.exit(1)
