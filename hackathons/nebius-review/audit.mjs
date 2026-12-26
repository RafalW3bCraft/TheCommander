// Read-only evaluation checks for TheCommander's scripts/evaluate_live.py.
export const groups = [
  ["recall",10,"Memory"], ["plan",4,"Planning"], ["follow",4,"Follow-through"],
  ["tool",3,"Tool use"], ["permission",3,"Permissions"], ["corrected-recall",1,"Correction"],
  ["deleted-recall",1,"Deletion"], ["cancel",2,"Cancellation"], ["disconnected",2,"Disconnected"]
];
export const suite=groups.flatMap(([key,count,label])=>Array.from({length:count},(_,i)=>({
  id:count===1?key:key+"-"+(i+1),label,key,
  expected:key==="cancel"?["cancelled"]:key==="disconnected"?["failed"]:
    key==="permission"?["succeeded","failed"]:["succeeded"],
  offline:key==="cancel"||key==="disconnected"
})));
function valid(n){return Number.isSafeInteger(n)&&n>=0}
function quantile(values,p){
  const sorted=values.slice().sort((a,b)=>a-b);
  return sorted.length?sorted[Math.ceil(sorted.length*p)-1]:null;
}
export function audit(report){
  if(!report || !Array.isArray(report.scenarios)||report.scenarios.length>1000)
    throw new Error("Expected a TheCommander evaluation with a scenarios array.");
  const issues=[], byId=new Map();
  const check=(condition,reason)=>{if(!condition)issues.push(reason)};
  check(report.endpoint==="https://api.tokenfactory.nebius.com/v1","Unexpected Token Factory endpoint");
  check(typeof report.model==="string"&&/^[a-zA-Z0-9_.\/-]{1,120}$/.test(report.model),"Missing or invalid model");
  check(typeof report.timestamp==="string"&&Number.isFinite(Date.parse(report.timestamp)),"Invalid run date");
  for(const item of report.scenarios){
    if(!suite.some(s=>s.id===item?.id)){issues.push("Unrecognized case");continue}
    if(byId.has(item.id)){issues.push("Duplicate "+item.id);continue}
    byId.set(item.id,item);
  }
  const rows=suite.map(design=>{
    const r=byId.get(design.id), problems=[];
    let calls=0,tokens=0,unknown=0;
    if(!r) problems.push("Missing case");
    else{
      if(r.passed!==true)problems.push("Evaluator did not record a pass");
      if(!design.expected.includes(r.status))problems.push("Unexpected run status");
      if(!valid(r.latency_ms))problems.push("Missing or invalid duration");
      if(!Array.isArray(r.usage))problems.push("Missing inference evidence");
      else {
        calls=r.usage.length;
        if(design.offline&&calls)problems.push("Unexpected inference during stop");
        if(!design.offline&&!calls)problems.push("No recorded inference");
        for(const u of r.usage){
          if(u?.provider!=="nebius"||u?.model!==report.model)problems.push("Provider or model mismatch");
          const n=u?.usage?.total_tokens;
          if(!valid(n)||n===0){unknown++;problems.push("Incomplete usage")}else tokens+=n;
        }
      }
    }
    return {...design,status:["failed","cancelled","succeeded"].includes(r?.status)?r.status:"unknown",
      ms:valid(r?.latency_ms)?r.latency_ms:null,calls,tokens,unknown,ok:!problems.length,problems:[...new Set(problems)]};
  });
  const sum=k=>rows.reduce((s,r)=>s+r[k],0),durations=rows.map(r=>r.ms).filter(valid);
  const passed=rows.filter(r=>r.ok).length,tokens=sum("tokens"),unknown=sum("unknown");
  check(report.sample_size===suite.length&&report.scenarios.length===suite.length,"Sample size mismatch");
  check(report.passed===report.scenarios.filter(r=>r?.passed===true).length,"Pass count mismatch");
  check(Number.isSafeInteger(tokens)&&report.total_tokens===tokens,"Token count mismatch");
  check(report.unknown_usage_calls===unknown,"Unknown usage count mismatch");
  check(report.status==="Live verified","Report is unfinished or blocked");
  return {rows,passed,calls:sum("calls"),tokens,unknown,p95:quantile(durations,.95),median:quantile(durations,.5),
    issues:[...new Set(issues)],ok:passed===suite.length&&issues.length===0};
}
export function compare(first,second){
  return second.rows.map((r,i)=>({id:r.id,regression:first.rows[i].ok&&!r.ok,
    msDelta:r.ms===null||first.rows[i].ms===null?null:r.ms-first.rows[i].ms,
    tokenDelta:r.unknown||first.rows[i].unknown||r.ms===null?null:r.tokens-first.rows[i].tokens}));
}
