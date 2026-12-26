import {readFileSync} from "node:fs";
import {audit} from "./audit.mjs";
const data=JSON.parse(readFileSync(new URL("./october.json",import.meta.url)));
const mode=process.argv[2]||'summary';
const rows=mode==='missing'?data.scenarios.filter(r=>r.id!=='tool-2'):data.scenarios;
const report=audit({...data,scenarios:rows});
console.log(mode==='missing'?'SIMULATION  /  remove tool-2 from the snapshot':'ARCHIVE  /  29 OCT 2026  /  no live inference');
console.log('Nebius Token Factory  /  '+data.model);
console.log('');
if(mode==='summary'){
 console.log('Checks        '+report.passed+' of 30 aligned');
 console.log('Model calls   '+report.calls);
 console.log('Tokens        '+report.tokens.toLocaleString('en-US'));
 console.log('Median        '+(report.median/1000).toFixed(2)+' seconds');
 console.log('P95           '+(report.p95/1000).toFixed(2)+' seconds');
}else{
 if(!['stops','tools','missing'].includes(mode))throw Error('Choose summary, stops, tools or missing.');
 const filter=mode==='stops'?['cancel','disconnected']:['tool'];
 console.log('Case              Run state      Calls   Check');
 for(const r of report.rows.filter(r=>filter.includes(r.key))){
  console.log(r.id.padEnd(18)+r.status.padEnd(15)+String(r.calls).padEnd(8)+(r.ok?'PASS':'HOLD'));
  for(const reason of r.problems)console.log('  '+reason);
 }
}
console.log('');
console.log(report.ok?'CONSISTENT  /  recorded checks agree':'HOLD  /  '+report.issues.join(', '));
if(!report.ok)process.exitCode=1;
