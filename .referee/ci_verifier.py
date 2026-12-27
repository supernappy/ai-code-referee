"""Verify the signed report and, where present, the linked dev.2 proof."""
from primitives import *
from review_model import classify,expected_hashes,ROOT
from judge import judge as judge_quotes
def verify(report_dir):
    p=Path(report_dir);t=parse((p/"trust.json").read_text());cp=parse((p/"checkpoint.json").read_text())
    policy=parse((ROOT/"protected.json").read_text())
    need(t["protected_sha256"]==sha((ROOT/"protected.json").read_bytes()),"POLICY_PIN")
    policy[".referee/protected.json"]=t["protected_sha256"]
    need(t["program_sha256"]==sha((ROOT/"review.eri").read_bytes()),"PROGRAM_PIN")
    rows=[parse(x) for x in (p/"store/chain.jsonl").read_text().splitlines()]
    need(len(rows)==2,"REVIEW_SHAPE");prev="0"*64
    for i,r in enumerate(rows,1):
        need(r["seq"]==i and r["prev"]==prev and r["hash"]==sha(canonical({k:v for k,v in r.items() if k!="hash"})),"STRATA_CHAIN");prev=r["hash"]
    need(cp=={"entries":2,"head":prev},"CHECKPOINT_MISMATCH")
    a,anchor=rows;pk=t["strata_public"]
    need(a["kind"]=="append" and a["stream"]=="ci-review" and anchor["kind"]=="anchor" and anchor["covers_seq"]==1 and anchor["head"]==a["hash"] and anchor["signer"]=="strata:"+sha(bytes.fromhex(pk))[:16],"ANCHOR_SCOPE")
    need(signed(pk,anchor["sig"],f"STRATA-ANCHOR-v1\n{anchor['signer']}\n1\n{a['hash']}".encode()),"STRATA_SIGNATURE")
    raw=(p/"store/payloads/1").read_bytes();need(len(raw)==a["payload_len"] and sha(raw)==a["payload_hash"],"STRATA_PAYLOAD");e=parse(raw)
    d=parse(e["input"]);need(d["original_sha256"]==expected_hashes()[0] and d["patch_sha256"]==expected_hashes()[1],"SOURCE_PIN")
    need(set(d["protected"])==set(policy) and d["protection_changes"]==sum(d["protected"][k]!=policy[k] for k in policy),"POLICY_DIFF")
    rs=e["chain"];side=e["sidecar"];prev="GENESIS"
    need(side["pubkey"]==t["eri_public"],"ERI_SIGNER")
    for i,r in enumerate(rs):
        need(r["i"]==i and r["prev"]==prev,"ERI_LINK")
        msg=f"{i}|{r['kind']}|{r['detail']}|{prev}"+("|"+r["data"] if "data" in r else "")
        need(sha(msg.encode())==r["hash"],"ERI_HASH");prev=r["hash"]
    need(side["head"]==prev and (signed(side["pubkey"],side["signature"],("receipt-chain-v1:"+prev).encode()) or signed(side["pubkey"],side["signature"],prev.encode())),"ERI_SIGNATURE")
    g=parse(rs[0]["detail"]);b=g["bindings"]
    need(g["eri"]=="2.9.3" and g["source_sha256"]==t["program_sha256"] and b["check"]["verdict"]=="pass" and b["check"]["source_sha256"]==t["program_sha256"] and g["grants"]==["files"] and g["budgets"]=={"files":1},"PROGRAM_BINDING")
    need([r["data"] for r in rs if r["kind"]=="power" and r["detail"].startswith("read_file review-input.json ") ]==[e["input"]],"INPUT_BINDING")
    status=classify(d);need(e["status"]==status,"STATUS_MISMATCH")
    output=(status+"\n").encode();need([r["detail"] for r in rs if r["kind"]=="output"]==[f"output commitment sha256={sha(output)} bytes={len(output)} lines=1"],"OUTPUT_BINDING")
    selected=None
    if d["proof_ok"]:
        q=p/"quote-proof";manifest=(q/"MANIFEST.json").read_bytes();need(sha(manifest)==d["proof_manifest_sha256"],"PROOF_MANIFEST")
        entries=parse(manifest);need(set(entries)=={str(x.relative_to(q)) for x in q.rglob("*") if x.is_file() and x.name!="MANIFEST.json"},"PROOF_FILES")
        for f,h in entries.items():need(sha((q/f).read_bytes())==h,"PROOF_FILE_HASH")
        v=judge_quotes(q/"store",parse((q/"trust.json").read_text()),parse((q/"checkpoint.json").read_text()))
        variant="original" if d["slice_sha256"]==d["original_sha256"] else "patch"
        selected={k:x for k,x in v["results"].items() if k.startswith(variant+"-")}
        need(len(selected)==2 and sum(x["violations"] for x in selected.values())==d["violations"],"PROOF_SELECTION")
    else:need(not (p/"quote-proof").exists() and d["proof_manifest_sha256"] is None,"UNEXPECTED_PROOF")
    need(parse((p/"report.json").read_text())=={"mode":"report-only","status":status,"input":d,"selected":selected},"PUBLIC_REPORT")
    return {"integrity":"VALID","status":status,"head":d["head"],"selected":selected}
if __name__=="__main__":
    import sys
    try:print(json.dumps(verify(sys.argv[1]),indent=2))
    except Exception as e:print(json.dumps({"integrity":"REFUSED","reason":str(e)}));sys.exit(1)
