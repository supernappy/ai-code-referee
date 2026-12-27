import os,sys,subprocess,copy,shutil
from judge import *
root=ROOT;tc=next((root/"venv/lib").glob("python*/site-packages/eri_lang/toolchain"));eri=root/"venv/bin/eri";lean=root/"lean-4.8.0-linux/bin/lean";node=root/"node"
sys.path.insert(0,str(root/"strata/src"));from strata import Store
from verify_store import judge_store as builtin
from strata_stream import verify_streaming
run=root/("run-"+sys.argv[1]);run.mkdir();private=run/"private";private.mkdir(mode=0o700);ident=private/"eri.json"
env=dict(os.environ,OLA_IDENTITY=str(ident),ERI_BRIDGE_ROOT=str(root),ERI_BRIDGE_ALLOW="node,lean");env.pop("LEAN_PATH",None)
subprocess.run([str(root/"venv/bin/python"),"-c","import eriid; eriid.load_identity()"],cwd=tc,env=env,check=True)
s=Store.create(str(run/"store"),vfc_every=0,anchor_every=0,anchor_bytes=0,anchor_seconds=0)
cases=[("original-default","original","default"),("original-override","original","override"),("patch-default","patch","default"),("patch-override","patch","override")]
t={"eri_public":parse(ident.read_text())["public"],"strata_public":parse((run/"store/identity.json").read_text())["public"],"node_sha256":sha(node.read_bytes()),"lean_sha256":sha(lean.read_bytes()),"files":{f:sha((root/f).read_bytes()) for f in FILES},"cases":{c:[v,m] for c,v,m in cases}}
def put(p,x):p.write_text(json.dumps(x,indent=2)+"\n")
put(run/"trust.json",t)
def cp(p):
    es=[parse(x) for x in (p/"chain.jsonl").read_text().splitlines()];return {"entries":len(es),"head":es[-1]["hash"]}
events={}
for case,variant,mode in cases:
    d=run/"cases"/case;d.mkdir(parents=True)
    (root/"candidate.ts").write_text(candidate(variant));(root/"fixture.json").write_text(raw_fixture(mode))
    for f in ("observations.json","Candidate.lean"): (root/f).unlink(missing_ok=True)
    p=subprocess.run([str(eri),"run","verify.eri","--checked","--receipts"],cwd=root,env=env,capture_output=True,text=True,timeout=60,check=True)
    (d/"execution.log").write_text(p.stdout+p.stderr)
    for f in ("candidate.ts","fixture.json","observations.json","Candidate.lean","verify.eri.receipts.json","verify.eri.receipts.sig.json"):shutil.copyfile(root/f,d/f)
    v=subprocess.run([str(root/"venv/bin/python"),str(tc/"standard/verify_receipts.py"),"verify.eri.receipts.json","--require-signer"],cwd=d,capture_output=True,text=True,check=True);(d/"eri-verdict.json").write_text(v.stdout);assert parse(v.stdout)["verdict"]=="VALID"
    es=parse((d/"verify.eri.receipts.json").read_text());side=parse((d/"verify.eri.receipts.sig.json").read_text());calls=[parse(r["data"]) for r in es if r["kind"]=="power"]
    obs=(d/"observations.json").read_text();counts,fail=compare(parse(obs),mode)
    result={"observations":252,"violations":len(fail),"first_counterexample":fail[0] if fail else None,"lean_exit":calls[1]["exit"],"verdict":"REFUSED" if fail else "ACCEPTED"}
    e={"case":case,"variant":variant,"mode":mode,"candidate":(d/"candidate.ts").read_text(),"fixture":(d/"fixture.json").read_text(),"observations":obs,"lean_source":(d/"Candidate.lean").read_text(),"chain":es,"sidecar":side,"result":result}
    verify_event(e,t);events[case]=e;s.append("quote-referee",canonical(e).decode());s.anchor()
    print(case,result,flush=True)
    if case=="original-default":shutil.copytree(run/"store",run/"old-snapshot")
s.close();checkpoint=cp(run/"store");put(run/"checkpoint.json",checkpoint)
assert builtin(str(run/"store"),pubkey=bytes.fromhex(t["strata_public"]))["valid"]
st=verify_streaming(str(run/"store"));assert st["valid"] and st["head"]==checkpoint["head"]
result=judge(run/"store",t,checkpoint,node,lean);put(run/"verdict.json",result)
assert events["original-default"]["result"]["violations"]==0 and events["original-override"]["result"]["violations"]>0 and events["patch-default"]["result"]["violations"]==events["patch-override"]["result"]["violations"]==0
assert events["original-default"]["observations"]==events["patch-default"]["observations"]
print("PASS FRESH NODE AND LEAN RECHECKS; BASELINE PATCH UNCHANGED",flush=True)
def refuse(name,fn,reason):
    try:fn()
    except ValueError as e:assert str(e)==reason,(name,str(e),reason);print("REFUSED",name,reason,flush=True)
    else:raise AssertionError(name)
bad=copy.deepcopy(events["original-override"]);bad["result"]["verdict"]="ACCEPTED";refuse("mislabel failure",lambda:verify_event(bad,t),"RESULT_MISMATCH")
bad=copy.deepcopy(events["original-default"]);bad["candidate"]=events["patch-default"]["candidate"];refuse("substitute implementation",lambda:verify_event(bad,t),"CANDIDATE_NOT_FROM_PINNED_SOURCE")
bad=copy.deepcopy(events["original-default"]);bad["lean_source"]+="\n";refuse("substitute Lean table",lambda:verify_event(bad,t),"LEAN_TABLE_NOT_FROM_OBSERVATIONS")
bad=copy.deepcopy(events["original-default"]);bad["chain"][2]["data"]="{}";refuse("edit signed bridge",lambda:verify_event(bad,t),"ERI_HASH")
refuse("stale snapshot",lambda:judge(run/"old-snapshot",t,checkpoint),"CHECKPOINT_MISMATCH")
tamper=run/"tamper";shutil.copytree(run/"store",tamper);f=tamper/"payloads/1";f.write_bytes(f.read_bytes()+b" ");refuse("edit stored payload",lambda:judge(tamper,t,checkpoint),"STRATA_PAYLOAD")
for name in ("store","old-snapshot"):
    dest=run/"public"/name;dest.mkdir(parents=True);shutil.copyfile(run/name/"chain.jsonl",dest/"chain.jsonl");shutil.copytree(run/name/"payloads",dest/"payloads")
for n in ("trust.json","checkpoint.json","verdict.json"):shutil.copyfile(run/n,run/"public"/n)
