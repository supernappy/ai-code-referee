import {readFileSync,writeFileSync} from "node:fs";
import {setFixture,deliveryQuoteFor} from "./candidate.ts";
const {mode}=JSON.parse(readFileSync("fixture.json","utf8"));
if(!["default","override"].includes(mode))throw Error("mode");
const rows=[];
for(const f of [...Array.from({length:251},(_,distanceTenths)=>({distanceTenths,located:true,mode})),{distanceTenths:0,located:false,mode}]){
  setFixture(f);
  const quote=await deliveryQuoteFor({}, {synthetic:true});
  const vals=[quote.lowCents,quote.highCents,quote.feeCents];
  if(vals.some(x=>x!==null&&(!Number.isSafeInteger(x)||x<0)))throw Error("invalid cents");
  const r={d:f.distanceTenths,floor:mode==="override"?4000:0,located:f.located,status:({unknown:0,ok:1,out_of_area:2})[quote.status],hasAmounts:vals.every(x=>x!==null),noAmounts:vals.every(x=>x===null),low:vals[0]??0,high:vals[1]??0,fee:vals[2]??0};
  if(r.status===undefined)throw Error("unknown status");
  rows.push(r);
}
writeFileSync("observations.json",JSON.stringify(rows)+"\n");
const fields=r=>[r.d,r.floor,r.located,r.status,r.hasAmounts,r.noAmounts,r.low,r.high,r.fee].join(", ");
let source=readFileSync("contract.lean","utf8");
for(let i=0;i<rows.length;i+=12){
  const n=i/12;
  const table=rows.slice(i,i+12).map(r=>"  ⟨"+fields(r)+"⟩").join(",\n");
  source+="\ndef rows"+n+" : List Row := [\n"+table+"\n]\n#eval (rows"+n+".filter fun r => !(valid r)).length\ntheorem tested_contract"+n+" : rows"+n+".all valid = true := by decide\n#print axioms tested_contract"+n+"\n";
}
writeFileSync("Candidate.lean",source);
console.log("Observed "+rows.length+" actual TypeScript quote outcomes");
