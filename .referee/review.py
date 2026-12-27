"""Report-only CI: untrusted head content is read as Git data, never executed."""
import argparse,subprocess,sys,os,shutil,tempfile,uuid
from ci_verifier import *
from review_model import collect
a=argparse.ArgumentParser(description=__doc__)
a.add_argument("--repo",required=True);a.add_argument("--head",required=True);a.add_argument("--base",required=True);a.add_argument("--out",required=True)
args=a.parse_args()
out=Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),"OUTPUT_MUST_BE_EMPTY")
need(re.fullmatch(r"[0-9a-f]{40}",args.base),"BAD_BASE_COMMIT")
d=collect(Path(args.repo).resolve(),args.head);d["base"]=args.base
# Only two exact, curated source slice variants can be executed, from the TRUSTED base kit.
if classify(d)=="CHECK_ERROR":
    run_name="ci-"+uuid.uuid4().hex[:12]
    p=subprocess.run([str(ROOT/"venv/bin/python"),str(ROOT/"trial.py"),run_name],cwd=ROOT,capture_output=True,text=True,timeout=180)
    # Only known base code's diagnostics are in the work directory. No head source execution.
    if p.returncode==0:
        q=out/"quote-proof";shutil.copytree(ROOT/("run-"+run_name)/"public",q)
        es={str(f.relative_to(q)):sha(f.read_bytes()) for f in q.rglob("*") if f.is_file()}
        (q/"MANIFEST.json").write_bytes(canonical(es))
        v=judge_quotes(q/"store",parse((q/"trust.json").read_text()),parse((q/"checkpoint.json").read_text()))
        variant="original" if d["slice_sha256"]==d["original_sha256"] else "patch"
        selected={k:x for k,x in v["results"].items() if k.startswith(variant+"-")}
        d.update(proof_ok=True,violations=sum(x["violations"] for x in selected.values()),proof_manifest_sha256=sha((q/"MANIFEST.json").read_bytes()))
    else:selected=None; (out/"check-error.txt").write_text(p.stdout+p.stderr)
else:selected=None
status=classify(d)
# The separate signed Eri review receipt records the classification and exact input.
tc=next((ROOT/"venv/lib").glob("python*/site-packages/eri_lang/toolchain"));sys.path.insert(0,str(ROOT/"strata/src"));from strata import Store
with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
    tmp=Path(tmp);identity=tmp/"eri.json";env=dict(os.environ,OLA_IDENTITY=str(identity))
    subprocess.run([str(ROOT/"venv/bin/python"),"-c","import eriid; eriid.load_identity()"],cwd=tc,env=env,check=True)
    shutil.copyfile(ROOT/"review.eri",tmp/"review.eri");input_text=canonical(d).decode()+"\n";(tmp/"review-input.json").write_text(input_text)
    p=subprocess.run([str(ROOT/"venv/bin/eri"),"run","review.eri","--checked","--receipts"],cwd=tmp,env=env,capture_output=True,text=True,check=True)
    need(status in p.stdout.splitlines(),"ERI_STATUS_DIVERGENCE")
    chains=parse((tmp/"review.eri.receipts.json").read_text());side=parse((tmp/"review.eri.receipts.sig.json").read_text())
    s=Store.create(str(tmp/"store"),vfc_every=0,anchor_every=0,anchor_bytes=0,anchor_seconds=0)
    trust={"eri_public":parse(identity.read_text())["public"],"strata_public":parse((tmp/"store/identity.json").read_text())["public"],"program_sha256":sha((ROOT/"review.eri").read_bytes()),"protected_sha256":sha((ROOT/"protected.json").read_bytes())}
    s.append("ci-review",canonical({"input":input_text,"status":status,"chain":chains,"sidecar":side}).decode());s.anchor();s.close()
    dest=out/"store";dest.mkdir();shutil.copyfile(tmp/"store/chain.jsonl",dest/"chain.jsonl");shutil.copytree(tmp/"store/payloads",dest/"payloads")
    rows=[parse(x) for x in (dest/"chain.jsonl").read_text().splitlines()]
    (out/"trust.json").write_bytes(canonical(trust));(out/"checkpoint.json").write_bytes(canonical({"entries":2,"head":rows[-1]["hash"]}))
    (out/"report.json").write_text(json.dumps({"mode":"report-only","status":status,"input":d,"selected":selected},indent=2))
res=verify(out)
summary=f"## AI Code Referee — {status}\n\nAdvisory only; no merge/deploy. Head: `{args.head}`.\n\n"
if selected:
    for name,r in selected.items():summary+=f"- {name}: {r['violations']}/{r['observations']} violations; {r['verdict']}\n"
    summary+="\nBounded finite quote grid only; not an arbitrary-code proof.\n"
else:summary+="No candidate execution or proof. Manual review or repair is required.\n"
(out/"summary.md").write_text(summary)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:f.write(summary)
print(json.dumps(res,indent=2))
# Semantic findings do not fail the GitHub job; infrastructure/verification exceptions do.
